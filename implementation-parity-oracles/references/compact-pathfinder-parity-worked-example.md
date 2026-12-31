# Worked Example: Compact-Array A* Milestone

Session record for a compact-array A* pathfinder milestone (repo `<sim-repo>`,
Gradle 9.7 / Java 21 / multi-module; work confined to `<core-jvm-module>`,
package `com.example.core.path`).

## Deliverables created

- `NavGrid.java` — interface: `width()`, `height()`, `walkable(nodeIndex)`,
  `neighbors(nodeIndex)` (4-connected up/down/left/right; out-of-bounds and
  unwalkable excluded; `nodeIndex = z*width + x`). Neighbor order (up, down,
  left, right) is part of the parity contract.
- `DataOrientedPathfinder.java` — compact-array A*: `double[] gCost, fCost`,
  `int[] parent`, `byte[] closed` (0 unvisited / 1 open / 2 closed),
  `int[] heap` + `openCount`. `findPath(NavGrid grid, int start, int goal)`
  returns `int[]` start..goal or empty. Deterministic `(fCost, nodeIndex)`
  ordering; decrease-key via linear heap scan + sift-up; Manhattan heuristic;
  buffers cached per grid identity, reset with `Arrays.fill`.
- `SimpleAStarPathfinder.java` — object-based oracle: `Node[]` (one per cell),
  `PriorityQueue` with `Comparator.comparingDouble(f).thenComparingInt(index)`,
  decrease-key via `remove+offer`.
- `PathfinderTest.java` — 7 JUnit 5 (jupiter 5.10.2) tests, all in module
  `com.example.core.path`.

## Test names and role

| Method | Role |
|---|---|
| `parityOnRandomGrids` | 200 seeded grids ≤32×32, ~70% walkable, random endpoints; `assertArrayEquals` both pathfinders |
| `sameSeedProducesIdenticalPath` | determinism: same seed ⇒ identical grid and path |
| `pathsAreValid` | endpoints, walkability, 4-adjacency, no repeats |
| `pathsAreOptimal` | vs tiny array-based Dijkstra (≤8×8 grids); unreachable ⇒ empty |
| `unreachableReturnsEmpty` | explicit 5×5 wall grid (solid row z=2) |
| `nonWalkableEndpointReturnsEmpty` | endpoint on the wall ⇒ empty |
| `startEqualsGoalReturnsSingleNode` | 3×3 open grid, start==goal ⇒ `[start]` |

## The bug that bit (reconstruction sentinel)

First run: `parityOnRandomGrids` FAILED with
`ArrayIndexOutOfBoundsException: Index -1 out of bounds for length 6` at
`SimpleAStarPathfinder.reconstruct` — the only test that exercised the
reference on real paths. All other tests passed because they either used only
the data-oriented class or hit early-return branches.

Root cause and fix: see SKILL.md "PITFALL: parent-chain reconstruction
sentinel". Fix was switching the reference's `int parent` to a `Node parent`
(null-terminated) and walking `n = n.parent`.

## Concurrent-WIP interference

While iterating, a sibling agent landed `DataOrientedShadowWorld.java` +
`DataOrientedShadowWorldTest.java` (untracked) and later a `nav/` module in the
same repo. Their broken intermediate state produced 6 transient
`DataOrientedShadowWorldTest` failures (duplicate-insert errors). Attribution:
`git status --short` showed the files as untracked; mtimes showed they appeared
mid-session; `build/test-results/test/TEST-*.xml` showed which suite failed.
Per scope rules those files were NOT touched; the sibling fixed them; final
forced re-run (`--rerun-tasks`) was fully green.

## Final verified result

`./gradlew --no-daemon :<core-jvm-module>:test --rerun-tasks --console=plain` →
**32 tests, 0 failed — BUILD SUCCESSFUL in 22s**. PathfinderTest 7/7;
pre-existing suites (SimpleShadowWorld 6, DeterministicScenario 3,
SectionMath 4, DataOrientedShadowWorld 6, NavigationShadow 6) all green.
