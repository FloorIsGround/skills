# Colab Workstation Control & Provisioning Triage

Reference for `colab-training-operations`. Covers the three supported workstation-to-Colab surfaces and safe closeout.

## 1. Local Tools

- On Linux or macOS, install the Colab CLI with `uv tool install google-colab-cli`. Check the installed command options with `colab <command> --help`.
- Use `rclone` for file transfer when a Drive or cloud backend is already configured.
- For VS Code notebook control, install the official `Google.colab` extension and Jupyter.
- Hugging Face CLI: use pinned `huggingface_hub` inside the project/notebook venv (or `uv tool install huggingface_hub` for workstation `hf`).

## 2. Control Path Matrix

| Surface | Setup & Execution | Limits & Verified Closeout |
| --- | --- | --- |
| **Google Colab CLI** | Sign in interactively with `colab --auth oauth2 usage`. Verify access with `colab usage` and `colab sessions`. Provision a named session with `colab new -s <name> --gpu L4`, then execute a driver with `colab exec -s <name> -f <local_driver.py>`. Transfer files with `colab upload` or `colab download`. | Stage the repo, dependencies, and data in the driver. Enforce a wall-clock deadline inside the trainer. With the default `colab run` cleanup behavior, finish durable export before the script exits. For named sessions, call `colab stop -s <name>` and verify that session is gone with `colab sessions`. |
| **Browser UI** | Open reviewed notebook from GitHub/Drive. Check **Connect -> View resources** in [Colab Pro notebook](https://colab.research.google.com/notebooks/pro.ipynb) for balance without launching a GPU. Select **Runtime -> Change runtime type**, connect, verify probe cell, run six cells. Handle Drive OAuth consent interactively in browser. | Saved outputs travel with the notebook (clear sensitive outputs before sharing). **Runtime -> Disconnect and delete runtime**, then confirm under **Manage sessions**. |
| **VS Code (`Google.colab`)** | Install `Google.colab` + Jupyter extension. Open local `.ipynb`, sign in, choose **Select Kernel -> Colab -> New Colab Server** to pick hardware. Local file edits run against remote kernel. | No automatic repo/data sync; stage via notebook cells or explicit upload. `userdata.get()` and browser-only `files.upload()`/`download()` have documented extension limitations — avoid them in portable drivers. Release via **Colab: Remove Server** and verify in browser/CLI. |

## 3. Provisioning & Disconnect Triage

- **Distinguish failure classes before retrying:**
  1. *Entitlement / quota rejection* (e.g., H100/G4 unavailable on current plan) -> do not retry blindly; downshift only to an eligible GPU passing memory, precision, parity, and tokens/CU floors.
  2. *Temporary capacity exhaustion* -> record timestamp, wait or try approved alternate tier.
  3. *CLI timeout with ambiguous state* -> run `colab sessions` (and cross-check browser **Manage sessions**) **before** creating another session so you do not orphan a billing runtime.
- **Keep credentials out of outputs:** Never echo OAuth codes, HF tokens, GCS signed/resumable session URLs, or verbose CLI debug dumps into chat, logs, or saved notebook cells.

## Sources

- [Google Colab CLI Repository](https://github.com/googlecolab/google-colab-cli)
- [Google Colab CLI Session Management](https://github.com/googlecolab/google-colab-cli/blob/main/docs/01_session_management.md)
- [VS Code Colab Extension Guide & Known Issues](https://github.com/googlecolab/colab-vscode/wiki/Known-Issues-and-Workarounds)
- [Colab Subscription Resource Panel](https://colab.research.google.com/notebooks/pro.ipynb)
