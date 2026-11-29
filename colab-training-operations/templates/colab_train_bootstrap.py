# %% [markdown]
# # Six-Cell Repo-First Colab Training Bootstrapper
# Copy into your training repository (works as a Jupytext percent-script or `colab exec -f` driver).
# Fill `RUN_MANIFEST` and connect your project's staging, training, and export code before using Colab.
# For a local CPU dry run, set `scratch_root` to a local directory and `min_vram_gib` to 0.

# %% Cell 1: Hardware, CUDA, Disk & Precision Probe (Fail Fast)
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path
from string import hexdigits

RUN_MANIFEST = {
    "run_id": "slm-exp-001",
    "repo_url": "",              # Credential-free Git URL or path to a local Git repository
    "git_commit": "",            # REQUIRED: full 40-char commit SHA
    "config_relpath": "configs/run.yaml",
    "min_vram_gib": 14.0,
    "min_disk_gib": 25.0,
    "require_bf16": False,       # Set True to abort if assigned T4 (sm_75)
    "max_session_minutes": 300,  # Hard internal wall-clock stop below Colab lease limit
    "export_margin_minutes": 15, # Reserved for final checkpoint upload + cold readback
    "checkpoint_interval_minutes": 15,
    "durable_backend": "hf_hub", # "hf_hub" | "gcs" | "drive"
    "durable_target": "",        # e.g. "<owner>/<checkpoint-repo>" or "gs://bucket/prefix"
    "scratch_root": "/content/run_scratch",
}

def probe_runtime() -> dict:
    info = {
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": platform.python_version(),
        "host_ram_gib": round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / (1024**3), 2),
    }
    scratch = Path(RUN_MANIFEST["scratch_root"])
    scratch.mkdir(parents=True, exist_ok=True)
    disk = shutil.disk_usage(scratch)
    info["disk_free_gib"] = round(disk.free / (1024**3), 2)
    try:
        import torch
        info["torch"] = torch.__version__
        info["torch_cuda"] = torch.version.cuda
        info["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            info["gpu_name"] = props.name
            info["vram_gib"] = round(props.total_memory / (1024**3), 2)
            info["compute_cap"] = f"sm_{props.major}{props.minor}"
            try:
                info["native_bf16"] = bool(torch.cuda.is_bf16_supported(including_emulation=False))
            except TypeError:
                info["native_bf16"] = bool(torch.cuda.is_bf16_supported())
        else:
            info["vram_gib"] = 0.0
            info["native_bf16"] = False
    except ImportError:
        info["torch"] = None
        info["vram_gib"] = 0.0
        info["native_bf16"] = False
    return info

ENV_PROBE = probe_runtime()
print(json.dumps(ENV_PROBE, indent=2))
assert ENV_PROBE["disk_free_gib"] >= RUN_MANIFEST["min_disk_gib"], f"Low disk: {ENV_PROBE['disk_free_gib']} GiB"
if RUN_MANIFEST["min_vram_gib"] > 0:
    assert ENV_PROBE["vram_gib"] >= RUN_MANIFEST["min_vram_gib"], f"Insufficient VRAM: {ENV_PROBE['vram_gib']} GiB"
if RUN_MANIFEST["require_bf16"]:
    assert ENV_PROBE["native_bf16"], f"Native BF16 required, got {ENV_PROBE.get('gpu_name')} ({ENV_PROBE.get('compute_cap')})"

# %% Cell 2: Fetch Immutable Source & Install Pinned Environment
SCRATCH = Path(RUN_MANIFEST["scratch_root"])
REPO_DIR = SCRATCH / "repo"

def run_cmd(cmd: list[str], cwd: Path | None = None) -> None:
    subprocess.run(cmd, cwd=cwd, check=True)

PYTHON_BIN = sys.executable
if RUN_MANIFEST["repo_url"]:
    commit = RUN_MANIFEST["git_commit"]
    if len(commit) != 40 or any(char not in hexdigits for char in commit):
        raise ValueError("Pin a full 40-character Git commit SHA")
    if not REPO_DIR.exists():
        run_cmd(["git", "clone", "--no-checkout", RUN_MANIFEST["repo_url"], str(REPO_DIR)])
    run_cmd(["git", "fetch", "--depth", "1", RUN_MANIFEST["repo_url"], commit], cwd=REPO_DIR)
    run_cmd(["git", "checkout", "--detach", commit], cwd=REPO_DIR)
    # Install into an isolated venv rather than mutating the system Colab kernel:
    # run_cmd(["uv", "sync", "--locked"], cwd=REPO_DIR)
    # PYTHON_BIN = str(REPO_DIR / ".venv/bin/python")
else:
    print("No repo_url set — dry-run / local mode.")

# %% Cell 3: Stage Approved Immutable Data to VM-Local /content Scratch
DATA_DIR = SCRATCH / "data"
CKPT_DIR = SCRATCH / "ckpts"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CKPT_DIR.mkdir(parents=True, exist_ok=True)

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

# Fetch pinned dataset shards / base checkpoint into DATA_DIR and assert expected SHA-256 manifest here.
print(f"Scratch staged at {SCRATCH}")

# %% Cell 4: Two-Step Smoke & Resume Parity Check (Disposable Run ID)
# Before starting a full session, run your repo's 2-step smoke + fresh-process resume parity:
#   run_cmd([PYTHON_BIN, "-m", "your_pkg.preflight", "--config", RUN_MANIFEST["config_relpath"],
#            "--smoke-steps", "2", "--verify-resume"], cwd=REPO_DIR)
print("Wire repo 2-step smoke + resume parity entry point in Cell 4.")

# %% Cell 5: Bounded Training Loop with Atomic Last-2-Verified Checkpointing
SESSION_START = time.monotonic()
HARD_STOP_SEC = (RUN_MANIFEST["max_session_minutes"] - RUN_MANIFEST["export_margin_minutes"]) * 60
print(f"Hard training stop budget: {HARD_STOP_SEC / 60:.1f} min (margin: {RUN_MANIFEST['export_margin_minutes']} min)")
# Invoke your repo's bounded trainer with:
#   --run-id RUN_MANIFEST["run_id"]
#   --ckpt-dir CKPT_DIR
#   --durable-backend RUN_MANIFEST["durable_backend"]
#   --durable-target RUN_MANIFEST["durable_target"]
#   --max-wall-seconds HARD_STOP_SEC
#   --ckpt-interval-minutes RUN_MANIFEST["checkpoint_interval_minutes"]
#   --resume-auto  (loads latest verified *.complete.json, checks SKU/dtype diff, keeps exact B_global)

# %% Cell 6: Final Export, Cold Readback Verification & Closeout Summary
# Add your export, independent readback, and reload checks here before writing a run receipt.
BOOTSTRAP_PREVIEW = {
    "status": "bootstrap_preview",
    "run_id": RUN_MANIFEST["run_id"],
    "env_probe": ENV_PROBE,
    "elapsed_minutes": round((time.monotonic() - SESSION_START) / 60.0, 2),
    "durable_target": RUN_MANIFEST["durable_target"],
    "release_note": "Verify durable checkpoint readback, then stop/release runtime via `colab stop -s <name>` + `colab sessions`.",
}
(SCRATCH / "bootstrap_preview.json").write_text(json.dumps(BOOTSTRAP_PREVIEW, indent=2) + "\n")
print(json.dumps(BOOTSTRAP_PREVIEW, indent=2))
