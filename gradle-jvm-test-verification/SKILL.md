---
name: gradle-jvm-test-verification
description: Verify Gradle/JVM test runs executed before claiming green.
version: 1.0.0
author: FloorIsGround
license: MIT
metadata:
  hermes:
    tags: [gradle, java, testing, verification, build]

---

# Gradle / JVM Test-Run Verification

## When to Use

Any task whose deliverable is "passing tests" in a Gradle (JVM) repo — implementing a
milestone, fixing a bug, adding a module. Also use when a Gradle test task fails at the
very end with a `NoSuchFileException` on a binary results file despite all tests passing.

## Core rule

`BUILD SUCCESSFUL` is **not** proof the tests ran. Gradle can report success without
executing the test task. Always verify execution, then verify results.

## The three traps

### 1. `UP-TO-DATE` — the test task did not run
```
> Task :core-jvm:test UP-TO-DATE
BUILD SUCCESSFUL in 16s
```
Gradle skipped the task: inputs unchanged since the last successful run, previous outputs
still valid. Green exit, zero execution. Any "tests pass" claim from this run is unverified.

### 2. `FROM-CACHE` — build cache restored results, no execution
```
> Task :core-jvm:cleanTest :core-jvm:test
> Task :core-jvm:test FROM-CACHE
BUILD SUCCESSFUL in 14s
```
Even after `cleanTest` (which only deletes outputs), a build cache can restore cached test
outputs instead of executing. Easy to miss: the `FROM-CACHE` suffix on the test task line.

**Fix for both** — disable the cache and force execution:
```bash
./gradlew --no-daemon --no-build-cache :module:cleanTest :module:test --console=plain
```
The log must show `> Task :module:test` with no suffix.

### 3. `NoSuchFileException: .../test-results/test/binary/in-progress-results-generic.bin`
All tests PASS but the task FAILS at the end. Cause: two Gradle daemons sharing one project
build dir — a long-lived idle daemon plus your single-use `--no-daemon` invocation — race on
`build/test-results/test/binary/`. The lesson is the retry pattern, not a code change: wait
a few seconds and rerun (usually succeeds). If it recurs, `./gradlew --stop` to clear stale
daemons, then rerun. Check for concurrent daemons with `ps aux | grep -i gradle` if unsure.

## Exit-code masking through pipes

```bash
./gradlew :module:test --console=plain 2>&1 | grep -cE "PASSED"
```
The shell's exit code is the pipe's last stage (`grep`), not Gradle's — a `BUILD FAILED`
run can report `exit_code: 0`. Capture the real status explicitly:
```bash
./gradlew ... > /tmp/test-run.log 2>&1; echo "exit=$?"
```
or `set -o pipefail` before the pipe.

## Verification recipe

```bash
cd <repo> && ./gradlew --no-daemon --no-build-cache :<module>:cleanTest :<module>:test \
    --console=plain > /tmp/test-run.log 2>&1
echo "exit=$?"                              # must be 0
grep -cE "PASSED" /tmp/test-run.log         # passed-test count
grep -E "FAILED|SKIPPED" /tmp/test-run.log  # must be empty
grep -E "Task :<module>:test" /tmp/test-run.log  # must NOT be UP-TO-DATE / FROM-CACHE
```

Exact per-class counts come from the JUnit XML (written regardless of console logging):
```python
import glob, xml.etree.ElementTree as ET
t=f=s=0
for p in glob.glob('<module>/build/test-results/test/TEST-*.xml'):
    r=ET.parse(p).getroot()
    t+=int(r.get('tests')); f+=int(r.get('failures'))+int(r.get('errors')); s+=int(r.get('skipped'))
    print(f"{r.get('name')}: tests={r.get('tests')} failures={r.get('failures')} errors={r.get('errors')} skipped={r.get('skipped')}")
print(f'TOTAL: tests={t} failures={f} skipped={s}')
```

## Pitfalls

- Do not report "tests pass" from a run whose test task shows `UP-TO-DATE` or `FROM-CACHE`.
- Do not trust the exit code of a piped gradle command — the pipe's last stage owns it.
- The daemon-race `NoSuchFileException` looks like a code failure; verify all tests actually
  passed in the log before debugging anything.
- When only part of a run matters (e.g. "module must stay green"), grep the log for
  `FAILED`/`SKIPPED` lines AND confirm the module's test task executed.

## Example multi-module conventions

See `references/jvm-conventions-example.md` for a concrete multi-module JVM
project layout (API/core/platform split, deterministic test style, and parity-oracle pattern).
