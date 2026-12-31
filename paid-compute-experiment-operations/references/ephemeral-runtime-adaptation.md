# Adapting Projects to Ephemeral Runtimes

Provider-neutral preflight for adapting a local ML project to an ephemeral notebook runtime (Google Colab) or temporary remote GPU VM. For Colab-specific CLI, GPU/CU sizing, and Drive/HF/GCS mechanics, see `colab-training-operations`.

## 1. Repository & Source Bundle Hygiene
- Inspect the actual branch, CLI entry points, model/service dependencies, data paths, output writes, and tests before building a notebook or remote launcher.
- If a recovered Git checkout has dirty changes or a broken linked worktree, preserve it untouched and create a clean checkout (`git clone --no-local -b <branch> <src> <dst>`); record the exact 40-char commit SHA.
- Build an allowlisted source bundle (package metadata/lockfile, source, configs) with a per-file SHA-256 manifest. Strictly exclude `.env`, credentials, raw private datasets, notebook outputs, and old artifacts.
- Verify the extracted bundle installs cleanly and passes a local CPU smoke test before touching remote compute.

## 2. Data Privacy & Storage Boundary
- Obtain explicit authorization before transferring private transcripts, user data, or sensitive prompts/outputs to Google Drive, Hugging Face Hub, GCS, or any hosted inference endpoint. Review config/codebook sharing rights too — "source-only" is not automatically public-safe.
- Copy approved inputs from mounted or remote storage onto VM-local scratch disk (`/content` or `/workspace`) before training or batch inference, and replicate checksummed outputs back periodically.

## 3. Service Reachability, Launch Dry-Run & Isolation
- **Pre-lease command & kernel dry-run:** Before acquiring a paid lease, run the exact launch command builder locally with a no-op payload, numeric-seconds deadlines (avoiding non-portable duration flags like `7h15m`), and typed failure codes (`launch | timeout | identity | payload`). On the allocated image, execute the actual optional CUDA/low-bit kernel and one forward/backward or decode step in the pinned interpreter before declaring readiness.
- Verify that every required model, tokenizer, embedding server, or verifier actually runs inside the allocated VM or through an authorized endpoint. Installing a Python client library does not start a server, and `localhost` inside a remote VM is that VM, not the workstation.
- Freeze the primary model from the study contract before running: a smaller convenience model is an explicitly labeled engineering baseline, never a substitute completion.
- Freeze source-row/session partitions before indexing or retrieval-augmented evaluation so evaluation rows cannot leak through a shared index.
- **Shared local/LAN GPU ownership:** Assign one scheduler, acquire a bounded device lease, check live headroom, record owned PID/process-group and normalized executable/script path (cross-platform slash handling), and verify only owned workers exit and collected outputs hash-match before closing.
- Write atomic per-unit or optimizer-boundary checkpoints throughout long jobs; whole-run writes at the end lose all work on preemption or disconnect.
