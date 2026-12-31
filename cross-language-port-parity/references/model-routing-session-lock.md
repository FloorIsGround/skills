# Per-User Sticky Routing vs Shared-Conversation Sessions (model routing)

Worked example (2026-08, TS→Python Discord bot port): a model-routing layer that
assigns each user a session-sticky provider from a free pool had a design flaw
that only shows when MULTIPLE USERS share one conversation.

## The flaw

`resolve_model_for_user(user_id, channel_id)` cached the sticky assignment
under `(user_id, channel_id)`. For a **thread** — where the conversation key is
`thread:{threadId}` and ALL participants share one history — this meant:

- Alice initiates thread → NIM/kimi-k3 (random free-pool pick)
- Bob replies → Google/gemma (DIFFERENT provider, his own pick)
- Carol replies → trusted-provider/glm (trusted, full privacy — her own pick)

The SAME conversation history (containing everyone's messages) was then shipped
to whichever provider the current asker happened to be assigned. Privacy mode
rides along with the asker, so a thread could leak bystander content to an
untrusted provider, or flip between strict/full mid-conversation.

This existed in the TS reference too — it's a design flaw, not a port bug.

## The fix shape

Make the sticky key the **conversation/session key**, not the user:

1. Resolver gains an optional `session_key` param:
   `resolve_model_for_user(user_id, channel_id, *, session_key=None)`.
   - `session_key` provided → sticky key = session key (shared across
     participants: whoever initiates the thread locks the model).
   - omitted → legacy `(user_id, channel_id)` key (backward compat; DMs and
     per-user guild channels already serialize to per-user keys anyway,
     e.g. `dm:{channel}:{user}`).
2. Handler passes the serialized conversation key:
   `resolve_model_for_user(uid, cid, session_key=serialize_conversation_key(key))`.
3. Explicit per-user mappings STILL WIN (owner → trusted model regardless of
   thread) — the lock only applies to free-pool assignments. Check explicit
   mapping BEFORE the sticky lookup (the resolver already does).
4. Provider cooldown/rate-limit still re-picks (existing behavior preserved).

## Tests to add

- Same `session_key`, different users → SAME provider/model (the lock).
- Explicitly-mapped user in a locked thread → keeps their own model.
- Locked provider in cooldown → next participant re-picks, no crash.
- Backward compat: no `session_key` → per-user sticky still works.

## Generalization

This applies to ANY multi-tenant LLM router where one "session" can have
multiple human participants (Discord threads, shared chat rooms, group DM
equivalents). The invariant to hold: **one conversation → one provider/model
for its whole lifetime**, chosen by whoever starts it. If your sticky key is
per-asker, a shared session will thrash providers and leak context across
privacy boundaries.

Design checklist for a session-sticky router:
- [ ] Sticky key = conversation/session identity, not (user, channel)
- [ ] Explicit per-user overrides still win over the session lock
- [ ] Provider failure/cooldown re-picks WITHOUT breaking the session lock
- [ ] Privacy mode is a property of the ASSIGNMENT (trusted vs not), so a
      locked session never flips strict/full mid-conversation
- [ ] Verify with a multi-user simulation (initiator + 2 joiners → same model)