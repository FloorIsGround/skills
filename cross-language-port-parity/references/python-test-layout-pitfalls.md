# Python Module Naming & Test-Layout Pitfalls

Two general Python pitfalls discovered during a TS→Python port
(scripts + tests for the strip-list auto-updater).

## Hyphenated script filenames are not importable

`scripts/update-strip-lists.py` (hyphens, mirroring a `update-strip-lists.sh`
convention from the source repo) CANNOT be imported as
`import scripts.update_strip_lists` — hyphens are invalid in Python module
identifiers.

The failure mode is misleading: `import scripts` succeeds (the package
`__init__.py` exists), but the submodule import raises
`ModuleNotFoundError: No module named 'scripts.update_strip_lists'` even
though the file is right there. This cost real debugging time — the error
suggests a path/shadowing problem when the actual cause is the filename.

Fix: if tests must import the script, name it with underscores
(`update_strip_lists.py`). CLI invocation (`uv run scripts/update_strip_lists.py`)
works with either spelling, so the rename has no operational cost.
CLI-only scripts that are never imported can keep hyphenated names.

## Repo-root modules aren't importable from tests without help

In a src-layout project (`src/<pkg>/`, `tests/`), pytest does NOT put the repo
root on sys.path — the test module's basedir (`tests/`) is inserted instead.
So `import scripts.*` from a test fails at collection with
`ModuleNotFoundError` even when the file exists.

The reliable fix is a root `conftest.py`:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
```

The pytest `pythonpath` ini option (`[tool.pytest.ini_options] pythonpath = ["."]`)
was observed NOT taking effect on pytest 9.1 — the tests still failed
collection. If you use it, verify with a quick probe before relying on it;
the conftest approach is the known-good default.
