# Private Workbook Refresh Preflight

Reference for `dataset-ingestion-and-conversion`. Use when a researcher supplies an updated spreadsheet for an existing classification/coding pipeline.

1. **Inventory locally before changing config:** List sheet names, row counts, headers, nonempty transcript counts, reconciled-label counts, source row-ID ranges, and the **intersection of coded rows with nonempty transcripts** (coded-but-blank rows cannot enter the index). Never dump participant text into logs or chat.
2. **Preserve baseline immutably:** Hash the original workbook, copy it under a distinct filename inside a gitignored `data/` directory, and verify hashes. Preserve both prior and new baselines.
3. **Diff shared sheets by content, not name:** Compare shared sheets by ordered transcript and label columns to identify which sheets changed, gained reconciled labels, or remain wholly uncoded (prediction-only targets).
4. **Isolate configs & outputs:** Use a separate config with explicit sheet templates and full period tokens (e.g., `{semester}`), keeping output directories/prefixes separate. Verify generated sheet names against the actual workbook before running.
5. **Fail-closed codebook audit:** Run a read-only audit over proposed index sheets counting recognized labels, unknown label instances, unknown-only rows, and unusable rows among nonempty transcripts. **Fail closed on unknown labels** until a versioned mapping/exclusion policy is approved. Keep index, labeled evaluation, and uncoded prediction sheets strictly disjoint by meeting/session.
6. **Separate cloud-transfer approval:** A local copy or source-only notebook bundle never authorizes uploading participant transcripts or predictions. Confirm explicit data-use permission and verify code bundles exclude `.env`, raw data, outputs, and notebooks with saved outputs.
