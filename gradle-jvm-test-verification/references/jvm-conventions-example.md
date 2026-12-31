# Multi-module JVM conventions (core-jvm example)

Repo: `<repo>` (Gradle 9.7, Java 21 toolchain, multi-module).
Illustrative milestone project layout (entity shadow → navigation shadow → pathfinder → native port). Do not
modify files outside the module/package a milestone brief assigns; avoid touching
an external integration harness repository unless explicitly in scope.

## Module layout

- `api/` — `com.example.world.api`: records + interfaces (`EntityRecord`, `Aabb`,
  `ShadowWorld`), zero framework deps, stable contract.
- `core-jvm/` — `com.example.world.core` (+ subpackages `nav/`, `path/`): pure JVM
  reference implementations, JUnit 5.10.2 (Jupiter). Tests live under
  `core-jvm/src/test/java/com/example/world/core/...` in the SAME package as main code
  (package-private access works for test helpers).
- `platform-fabric/`, `integration-tests/` — platform/framework side; `core-jvm` work never imports them.

## Style (mirror these in new code)

- `public final class` for implementations, `record` for value types, javadoc referencing
  spec sections (e.g. `spec §13`), `<p>` paragraph breaks in class javadoc.
- Determinism rule (AGENTS.md rule 5): randomized scenarios use `SplitMix64` (in
  `com.example.world.core`) seeded from a recorded seed — never `Math.random()`. Seed per
  entity/cell from coordinates, e.g. `h = h*31 + coord` chains.
- Parity pattern: an independent brute-force "oracle" reference (e.g. `recomputeAll(probe,
  sx, sz)` returning `NavCell[256]`) is fed the same operations as the shadow; every query
  must produce identical results. Test names like `initialLoadParityWithRecomputeAll`,
  `invalidationParityAfterCellChanges`, `fullSectionInvalidationParity`.
- Negative coordinates are first-class: `SectionMath` uses `Math.floorDiv`; section keys
  pack via `((long) sx << 32) ^ (sz & 0xFFFFFFFFL)`; test negative sections explicitly.
- Existing helpers to reuse: `SectionMath` (`SECTION_SIZE = 16`, `sectionOfBlock`,
  `sectionOfPos`), `SplitMix64` (`nextInt(bound)`, `nextDouble()`).

## Navigation shadow (spec §13)

`com.example.world.core.nav`: `NavCell` record (walkable, floorHeight, hazardFlags,
fluidFlags, navigationFlags), `NavWorldProbe` interface (`cellAt` + one-shot `isDirty`),
`NavigationShadow` (per-section `NavCell[256]` keyed by packed long, `cell()` lazily
recalcs dirty cells, `invalidate()`, `revision()`; package-private static `recomputeAll`
oracle). Dirty signal comes from BOTH explicit `invalidate()` and the probe's `isDirty`
poll; a probe clears its dirty flag when a cell is served via `cellAt`.

## Verification

See the parent skill body for the recipe. For this layout:
```bash
cd <repo>
./gradlew --no-daemon --no-build-cache :core-jvm:cleanTest :core-jvm:test --console=plain
```
`testLogging { events("passed","skipped","failed") }` is already configured, so
`--console=plain` prints one `TestClass > testName() PASSED` line per test. All three
verification traps (`UP-TO-DATE`, `FROM-CACHE`, daemon-race `NoSuchFileException`) can occur
in the same session — use the recipe in the parent skill before claiming green. Confirm all
pre-existing and newly added tests pass via the JUnit XML reports.
