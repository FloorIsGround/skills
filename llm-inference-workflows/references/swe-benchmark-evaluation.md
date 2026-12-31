# SWE Benchmark Evaluation (DeepSWE) with Pier

## Overview

Evaluate a model on the **DeepSWE** benchmark (117+ long-horizon SWE tasks from `github.com/datacurve-ai/deep-swe`) using **Pier** (orchestrator) + **mini-swe-agent** (agent harness). Supports custom OpenAI-compatible providers via litellm.

## Toolchain

| Component | Install | Verify |
|-----------|---------|--------|
| **Pier** | `uv tool install git+https://github.com/datacurve-ai/pier` | `pier --help` |
| **mini-swe-agent** | `uv tool install mini-swe-agent` | `mini --help` |
| **deep-swe tasks** | `git clone https://github.com/datacurve-ai/deep-swe ~/deep-swe` | Check `~/deep-swe/tasks/` (117+ dirs) |

## Model Config

Write a YAML config file in **mini-swe-agent format** (NOT Pier's `JobConfig` schema), e.g. `provider-model.yaml`:

```yaml
model:
  model_name: "openai/MODEL-NAME"         # provider/ prefix IS required (litellm needs provider)
  model_class: "litellm"                  # Chat Completions, NOT Responses API (see trap below)
  model_kwargs:
    custom_llm_provider: "openai"         # redundant when prefix is set, harmless
    api_base: "https://PROVIDER-BASE-URL/v1"  # OpenAI-compatible API
    temperature: 0.0                      # standard for eval (reproducible)
    drop_params: true                     # mini-swe-agent default; safe
```

### Config Rules of Thumb

- **`model_name: "provider/model"`** — the `provider/` prefix IS required (litellm needs it to route). Pier strips the provider prefix internally — results show just `model`.
- **`custom_llm_provider: "openai"`** is redundant when `openai/` prefix is present, but harmless — litellm handles both identically.
- **Temperature 0** is standard for SWE evaluation (deterministic, reproducible).
- **`drop_params: true`** silently drops unsupported params rather than raising errors.

### Reasoning/Thinking Mode

mini-swe-agent does **NOT** auto-detect or enable reasoning/thinking mode. It has no automatic `reasoning_effort` handling, extended thinking detection, or model-specific system prompt adaptation. If your provider/model supports a reasoning parameter, add `reasoning_effort: "medium"` (or `"high"` / `"low"`) manually under `model_kwargs`.

## CRITICAL: Config Passing & Responses API Trap

**Pier's `-c` / `--config` flag loads a `JobConfig` schema — it does NOT pass through mini-swe-agent config.** Pydantic silently drops unknown fields. Use `--ak config_file=<abs-path>` instead.

**Responses API trap:** Pier's `MiniSweAgent` adapter hardcodes `model_class="litellm_response"` for any model with an `openai/` prefix, which hits `/v1/responses`. Most OpenAI-compatible providers only support Chat Completions (`/v1/chat/completions`).

- **Fix #1 (preferred):** embed `model_class: "litellm"` in the YAML config (shown above).
- **Fix #2:** alternatively, pass `--ak model_class=litellm` on every `pier run`.

| Class name | API endpoint | Use case |
|---|---|---|
| `litellm` (mini-swe-agent default) | Chat Completions `/v1/chat/completions` | Standard OpenAI-compatible providers |
| `litellm_response` (Pier override for `openai/` models) | Responses API `/v1/responses` | OpenAI native (GPT-5+, o-series) only |

Verify in `trial.log`: look for `-c /tmp/mswea-config/custom.yaml` and `-c model.model_class=litellm` on the mini-swe-agent command line.

## API Keys (Host Env Vars Required)

Pier reads API keys from **host environment variables** and passes them into the container:

```bash
export OPENAI_API_KEY="sk-..."             # Actual API key
export OPENAI_API_BASE="https://PROVIDER-BASE-URL/v1"  # API base URL
```

`api_key` in the YAML `model_kwargs` is NOT read by Pier for container env setup. Both the host env vars (for Pier's container setup) and the YAML file (for mini-swe-agent's litellm config inside the container) are required.

## Running

```bash
cd ~/deep-swe
export OPENAI_API_KEY="sk-..."
export OPENAI_API_BASE="https://PROVIDER-BASE-URL/v1"

# Single task
pier run -p tasks/TASK-NAME \
  -a mini-swe-agent \
  -m openai/MODEL-NAME \
  --ak config_file=/full/path/to/provider-model.yaml \
  --ak model_class=litellm

# Validation subset (first 5 tasks)
pier run -p tasks \
  -a mini-swe-agent \
  -m openai/MODEL-NAME \
  --ak config_file=/full/path/to/provider-model.yaml \
  -l 5

# Specific tasks via glob
pier run -p tasks \
  -a mini-swe-agent \
  -m openai/MODEL-NAME \
  --ak config_file=/full/path/to/provider-model.yaml \
  --include-task-name "abs-*"
```

### CLI Flag Notes

| Flag | Actual Pier CLI Behavior |
|------|--------------------------|
| `--limit` | Use `--n-tasks` / `-l` |
| `--offset` | **Does not exist** — use `--include-task-name` / `--exclude-task-name` with glob patterns |
| `--n-concurrent` | Works, default 4 |
| `--env local` | **Does not exist** — default is `docker`; available: `docker`, `modal`, `daytona` |
| `--ak config_file=<path>` | Required way to pass a custom mini-swe-agent YAML config |
| `--ak model_class=litellm` | Overrides Pier's `litellm_response` default for `openai/` models |
| `--include-task-name GLOB` / `--exclude-task-name GLOB` | Glob filtering (`ts-*`, `bandit-*`) |
| `--sample-seed SEED` | Deterministic random ordering |

### Running Multiple Trials of the Same Task

Pier has no `--n-trials` flag. To run variance analysis on the same task, launch parallel background `pier run` commands — each creates its own timestamped directory under `jobs/` with no collision. Monitor with `docker ps` or `ls -lt jobs/`. Typical duration: ~12–15 min agent + ~1–2 min verifier.

## Cost Tracking — How Pier Gets Accurate Costs

Pier tracks costs through **two parallel mechanisms**:

| Source | Field | Accuracy |
|--------|-------|----------|
| **Provider's API response** (`usage.cost`) | `trial/result.json` → `agent_result.cost_usd` | Accurate when provider returns `usage.cost` |
| **litellm's bundled cost map** | `trajectory.json` → `messages[].extra.cost` | `$0.00` if model is not in litellm's map |

Pier reads the provider-reported cost via `_cost_from_usage()` in `mini_swe_agent.py`:

```python
def _cost_from_usage(usage):
    cost = usage.get("cost")
    if isinstance(cost, int | float) and cost > 0:
        return float(cost)
```

So `trial/result.json` → `agent_result.cost_usd` is accurate even for custom OpenAI-compatible providers that return `usage.cost`.

### Custom Model Cost Map (optional — for litellm display)

To populate litellm's `model_stats.instance_cost` and `extra.cost`, export custom pricing:

```bash
export LITELLM_CUSTOM_MODEL_MAP='{"openai/MODEL-NAME": {
  "input_cost_per_token": 0.00000055,
  "output_cost_per_token": 0.00000225,
  "cache_read_input_token_cost": 0.00000010,
  "cache_creation_input_token_cost": 0.00000055,
  "mode": "chat",
  "max_tokens": 262144
}}'
```

Check whether a model already has registered pricing in litellm's backup map:

```bash
python3 -c "
import json, pathlib, litellm
p = pathlib.Path(litellm.__file__).parent / 'model_prices_and_context_window_backup.json'
data = json.loads(p.read_text())
print('Model in cost map:', 'openai/MODEL-NAME' in data)
"
```

## Verification & Results

**Pier splits `provider/name` internally**: the `openai/` prefix is stripped from display.

| Storage | What's shown |
|---------|--------------|
| CLI output (`pier run`) | `MODEL-NAME` (name only) |
| `pier view` web UI | provider=`openai`, model=`MODEL-NAME` (separate fields) |
| Saved `result.json` | `model_info.name` + `model_info.provider` (separate) |

```bash
# Confirm custom config and model_class inside the container
cat jobs/<timestamp>/<trial>/trial.log
# Expect: -c /tmp/mswea-config/custom.yaml and -c model.model_class=litellm

cat jobs/<timestamp>/<trial>/agent/mini-swe-agent.txt | head -10
cat jobs/<timestamp>/<trial>/exception.txt

# View overall results
cat jobs/<timestamp>/result.json
pier job list
pier view <job-id>
```

### Reading Verifier Results (`reward.json`)

After the agent submits a patch, Pier runs the task verifier:

```bash
ls jobs/<timestamp>/<trial>/verifier/
# reward.json            — pass/fail + partial scores
# run.log                — raw test runner output (e.g. Go test JSON; search `--- FAIL`)
# ctrf.json              — combined CTRF test report
# reports/base-ctrf.json — original test results (before patch)
# reports/new-ctrf.json  — test results with agent's patch applied
# test-stdout.txt        — cleaner text output of test runs
```

Example `reward.json`:

```json
{
  "reward": 0,          // Binary: 1 = all tests pass, 0 = any fail (pass@1 metric)
  "f2p_total": 20,      // Total functional-to-pass tests
  "f2p_passed": 10,     // Functional tests that passed with the patch
  "p2p_total": 3,       // Total pass-to-pass tests (existing tests)
  "p2p_passed": 3,      // Existing tests that still pass
  "f2p": 0.5,           // Functional pass rate (f2p_passed / f2p_total)
  "p2p": 1.0,           // Existing test pass rate
  "partial": 0.565      // Weighted composite score (diagnostic only)
}
```

## Known Pitfalls

1. **`--env local` does not exist** — only `docker` (default), `modal`, `daytona`.
2. **`--ak config_file=...` is the only way** to pass a custom mini-swe-agent config; `-c` is Pier's own `JobConfig` schema.
3. **Responses API trap** — Pier forces `litellm_response` for all `openai/` models. Fix with `model_class: "litellm"` in YAML or `--ak model_class=litellm`.
4. **Host env vars required** — export `OPENAI_API_KEY` and `OPENAI_API_BASE` before `pier run`; YAML `api_key` is not read for container env setup.
5. **Cost tracking IS accurate** when the provider returns `usage.cost` (read via `_cost_from_usage()` into `trial/result.json` → `agent_result.cost_usd`), even when litellm's `extra.cost` reports `$0.00`.
6. **UTC timestamp trap in `result.json`** — `started_at` may be local time (no timezone suffix) while `updated_at` uses UTC (`Z` suffix), making short runs appear hours longer. Always read `trial/result.json` (consistently UTC) for accurate duration.
7. **Temperature 0** is standard for reproducibility.
8. **No automatic reasoning mode** — set `reasoning_effort` manually in `model_kwargs`.
9. **Docker disk space** — task images can be large. Monitor with `df -h`.
10. **`tmux` recommended** — long runs can take hours; use `tmux new -s deepswe` to survive disconnects.
11. **READMEs may be stale** — always confirm flags with `pier run --help`.
12. **No display name/alias** mechanism exists in Pier — displayed names come from the raw `name` portion in config.
