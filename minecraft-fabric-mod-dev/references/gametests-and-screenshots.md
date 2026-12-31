# Client GameTests and screenshot tests (Fabric API 0.141, MC 1.21.11)

## Setup

```groovy
fabricApi {
    configureTests {
        createSourceSet = true          // src/gametest/java
        modId = '<modid>-client-test'
        enableGameTests = false
        enableClientGameTests = true
    }
}
loom.runs.named('clientGameTest') {
    property 'fabric.client.gametest.disableNetworkSynchronizer'   // stalls joining a world otherwise
}
```

Run it with `./gradlew runClientGameTest`. The tests implement `FabricClientGameTest`.

## Make it fast (10 min to 45 s)

The framework renders a frame each tick. With vsync on and an idle, locked or unfocused
screen, the driver can hold each frame for up to a second, so the suite crawls at about
1 tick/s. Put this first in `runTest`:

```java
context.runOnClient(client -> {
    client.options.getEnableVsync().setValue(false);
    client.options.getMaxFps().setValue(260);
    client.options.getInactivityFpsLimit().setValue(InactivityFpsLimit.MINIMIZED);
});
```

## Rules

- **Make it deterministic.** Freeze the time, clear the weather, kill leftover entities
  (`kill @e[type=minecraft:bee]`) and clear effects (`effect clear @a`) before each scenario.
  Leftovers from one test show up in the next one's screenshot.
- **Swap the expensive dependency** (model, network) for a stub through a public static setter
  (`BeeingsClient.setBrain(...)`), and assert the stub was called.
- **Fail first.** Disable the fix, watch the test fail with the actual wrong value (for example
  `#ffdb73` instead of an angry colour), then re-enable it. A test that cannot fail is not a test.
- **Wait for fresh state, not wall time.** Before a screenshot, resend the effect and wait until
  its start tick is later than the moment you sent it. Bubbles that expired made one screenshot
  come out empty.
- **Screenshots**: call `context.takeScreenshot(name)` and copy the result to
  `build/verification/<modid>-<case>.png`. Capture each candidate style at noon and midnight,
  with and without the HUD, and with a name tag in view. Look at them; don't only assert they exist.
- Unit-test the pure logic (policy and planner) in plain JUnit. Property-style loops over every
  enum and nudge catch guardrail holes cheaply.
