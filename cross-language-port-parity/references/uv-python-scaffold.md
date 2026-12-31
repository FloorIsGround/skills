# New Python Service Scaffold (uv, quality-gated)

Standard bootstrap for a new Python project/service: uv + ruff +
mypy --strict + pytest behind one `scripts/check.sh` gate. Proven on
a TS→Python port (Aug 2026).

## Steps

```bash
uv init <name>-py --package --python 3.12 --name <name> --vcs none
uv add <runtime deps>            # e.g. discord.py yarl python-dotenv
uv add --dev ruff mypy pytest pytest-asyncio
git init -b main
```

`--vcs none` because you git init yourself so the local identity is set
explicitly (`<Author Name> <<author-email>>`).

## pyproject.toml config blocks

```toml
[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]
ignore = []

[tool.mypy]
python_version = "3.12"
strict = true
pretty = true
warn_unreachable = true
exclude = ["src/<pkg>/data/"]   # JSON-only package data

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-q"
```

## scripts/check.sh (the gate)

```bash
#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
uv run ruff check .
uv run ruff format --check .
uv run mypy src          # scope: src, not tests
uv run pytest
echo "== ALL CHECKS PASSED =="
```

chmod +x, and reference it from the README as the one command to run
(`uv run scripts/check.sh`).

## Package data (JSON lists, static assets)

- Keep as a subpackage: `src/<pkg>/data/__init__.py` exposing
  `DATA_DIR = Path(__file__).resolve().parent` plus named file constants.
- PITFALL: when `__init__.py` already sits INSIDE the data dir, the data dir
  IS `Path(__file__).resolve().parent` — appending `/ "data"` again yields a
  double path (`data/data/...`). This bit the scaffold smoke tests.
- Checkout-based deployment (systemd runs the repo) needs no wheel package-data
  config; revisit only if `pip install` of the package becomes the deploy model.

## Notes

- Keep `[project.scripts]` entry points out of pyproject until the entry point
  exists (add in the phase that creates `main.py`).
- `.env.example` + `.gitignore` (`.env`, secrets, `__pycache__`, `.venv`,
  tool caches) from day one.
- Smoke test the scaffold itself: package imports, version string, every
  data file loads and validates — the Phase-0 gate before any real code lands.
