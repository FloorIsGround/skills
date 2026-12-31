# Lessons log

Append dated entries at the end of a project or after a painful bug. Each entry gives the
symptom, the root cause and the rule. When a rule recurs, promote it into `SKILL.md`
(Procedure or Pitfalls) and shorten the entry here to a pointer.

## 2026-11 Beeings (bees with LLM mood bubbles, MC 1.21.11)

- **Per-entity ticks cost 15.5% of the server thread.** Cause: a mixin on every bee's tick did
  queries. Rule: use a player-centred scheduler with a budget (promoted, step 3).
- **An angry bee became happy when shown a flower.** Cause: the flavour layer ignored vanilla
  anger. Rule: write the authority table first; angry entities only produce angry flavour
  (promoted, step 2).
- **A late calm reply erased revenge anger.** Cause: no revalidation on async finish.
  Rule: promoted, step 4.
- **The client-only fallback was chatty on a vanilla server.** Cause: the pacing was ported to
  the server path only. Rule: promoted to Pitfalls.
- **The test suite took 10 minutes.** Cause: vsync and the inactivity FPS limit held frames.
  Rule: promoted, step 6.
- **A regression test passed without the fix.** Cause: the scenario never reached the
  buggy branch. Rule: fail first (promoted, step 6).
- **The load matrix stalled for 1h45m.** Cause: the server paused when empty. Rule: promoted to
  Pitfalls. Also in `minecraft-mod-load-testing`.
- **Fake players did nothing.** Cause: `spawnEntity` plus `onPlayerConnected` made a duplicate that
  got discarded. Rule: promoted to Pitfalls.
- **Renaming BeeChat to Beeings touched 63 files** and left the folder name stale. Rule:
  promoted, step 1.
- **Outline vs plate was decided in seconds** once real screenshots existed. Rule: promoted,
  step 7.
- **Modrinth's AI policy changed mid-project.** Rule: read the platform policy before making
  assets (release checklist).
- **`lapse --help` launched a GUI and a screen-recording buffer.** Rule: never probe unknown
  tools by running them (Pitfalls).
- **An agent "watcher" checked once and quit.** Rule: use deterministic shell watchdogs for
  long runs (see `minecraft-mod-load-testing`).
- **Small LLMs are nearly deterministic per prompt.** Rule: vary the wording of prompts
  through sampling and steer the output with prefill (`"[angry:"`), not temperature.
