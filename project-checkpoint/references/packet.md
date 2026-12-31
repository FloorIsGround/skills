# Checkpoint packet

Supply JSON to `apply --packet <path>`. Read existing notes first and calculate their full-text SHA-256 with Python via `terminal`. For a new absent note, `expected_sha256` is null. The helper rejects stale reads and preserves personal edits even when their text is outside the managed current block.

```json
{
  "updates": [{
    "project_id": "stable-umbrella-slug",
    "title": "Umbrella project",
    "aliases": ["Prior name"],
    "category": "Active",
    "provisional": true,
    "purpose": "One short sentence.",
    "works": ["Meaningful verified/report-qualified outcome."],
    "waiting": ["Blocker, waiting item or explicit uncertainty."],
    "next_action": "One concrete next step.",
    "tests": {
      "passed": "Dated report or fresh test evidence.",
      "failed": "Specific failure or none established.",
      "not_run": "Important acceptance work not performed."
    },
    "refs": ["`/absolute/local/artifact`", "https://example.com/reference", "`session-id`"],
    "evidence": [{
      "date": "2026-10-12T15:38:00Z",
      "kind": "historical report",
      "ref": "Hermes session-id message 123",
      "message_id": 123,
      "summary": "Concise claim, with uncertainty retained."
    }],
    "expected_sha256": null
  }]
}
```

Allowed evidence kinds: `historical report`, `filesystem verification`, `runtime verification`, `user intent`. In weekly mode, each historical report must refer to an exact `message_id` present in the reviewed window. Other evidence must cite an actually inspected artifact or runtime result. Checkpoint mode can use externally supplied dated audit references without message IDs.

An unknown existing user note requires reading it before adding projects. Only then set `checked_existing_notes: true` on genuinely new umbrellas; it is not permission to overwrite an occupied note path. Category decisions must trace to intent; keep them provisional if not established.

Weekly packets additionally carry:

```json
"review": {
  "summary": "Brief progress, changed blockers, next actions and coverage limitations; no raw session text.",
  "assessed_message_ids": [123, 124]
}
```

That array must contain every unique visible message ID in the window, including messages assessed as irrelevant. Do not assert coverage of unread or truncated content. Split `show` calls by session to inspect all messages; if coverage is incomplete, stop without applying or advancing progress. Use `updates: []` when evidence supports no project change. The review note records that outcome without rewriting projects. Reusing the same window after a successful apply is a no-op.
