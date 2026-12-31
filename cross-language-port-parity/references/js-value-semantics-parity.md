# JS value-semantics parity traps (TS→Python)

Condensed from porting `src/query-agent/services/registry.ts` (service/tool
registry with a tiny JSON-schema arg validator) to Python, keeping error
messages and handler output byte-identical, mypy --strict + ruff
(line-length 100) clean.

## typeof names in error messages
TS throws messages embedding JS `typeof` output, e.g.
`Invalid type for argument "count": expected number, got string` — the
`typeof` names must be reproduced byte-for-byte. Map Python types to JS names:

- `str` → `"string"`
- `bool` → `"boolean"` — check BEFORE `int` (bool is an int subclass!)
- `int` / `float` → `"number"`
- `None` and everything else → `"object"` (JS `typeof null === "object"`)

Implement once as `_js_typeof(value: object) -> str` and reuse it in both the
validator (for error messages) and ported tests (the TS tests use the `typeof`
operator directly).

## JS Number() renders integral values without a decimal point
`String(42.0) === "42"` in JS. When coercing numeric strings (matched by the
TS regex `^-?\d+(\.\d+)?$`) for a `number` field, produce Python `int` for
integral strings and `float` otherwise:

```python
def _coerce_number(value: str) -> int | float:
    num = float(value)
    return int(num) if num.is_integer() else num
```

Without this, handler output `limit=42 (number)` becomes `limit=42.0 (number)`
— a parity break caught only by the ported tests.

## JS truthiness of empty containers
`if (!params.properties) return args;` — `{}` is TRUTHY in JS; only
`undefined`/`null` early-return. With `properties: {}` the TS still runs the
validation loop (and drops args not declared in `properties`). Python `not {}`
is True → use `properties is None`, never `not properties`.

## `prop.default !== undefined` ≠ "value is not None"
TS applies a defined `default: null` (only `undefined` means "no default"). In
Python check key presence: `"default" in prop`. `prop.get("default") is not
None` would silently skip a null default.

## `??` (nullish coalescing) ≠ Python `or`
`args.input ?? "(no input)"` keeps `""` and `0`; `args.get("input") or
"(no input)"` would replace them. Port `??` with an explicit
`value is not None` check.

## Missing vs null in JSON args
TS `args[key] === undefined || args[key] === null` both mean "missing" for the
required-check and default-application paths: Python `args.get(key) is None`
covers both.

## TS handler arity vs mypy
TS `async () => \`done: ${name}\`` is assignable to a 1-arg
`(args) => Promise<string>` (parameter contravariance); mypy rejects a 0-arg
`async def` for `Callable[[dict[str, object]], Awaitable[str]]`. Declare the
unused parameter and `del args` with a comment mirroring the TS no-args
handler.

## Throw-vs-return for unknown tools vs validation failures
- Unknown tool: TS throws generic `Error` → Python `ValueError`
  (`pytest.raises(ValueError, match="Unknown tool")`).
- Validation failure: TS catches `err: unknown` from the validator and returns
  `Tool error: ${msg}` → Python `except Exception as err: return
  f"Tool error: {err}"`.

## ruff does not split over-long f-strings
`ruff format` will NOT wrap a long f-string even inside parens —
`raise ValueError(f'Invalid type for argument "{key}": expected {prop_type},
got {actual_type}')` stays >100 chars. Extract a message-builder helper
(`_type_error_message(key, expected, actual) -> str`) instead of fighting the
formatter.

## Module-level state across tests
TS module-scope `Map` → Python module-level dict. The registry is shared by
every test in the suite (and across test files in one pytest run) — mirror the
TS suite's own strategy: unique per-test names (`test_reg_*`), no reset
fixtures. With `asyncio_mode = "auto"`, async tests run directly and
`with pytest.raises(...): await ...` works inside them.
