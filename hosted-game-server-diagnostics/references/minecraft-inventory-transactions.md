# Minecraft inventory transaction audits

## Preserve the evidence boundary

- Keep ticket-specific originals, download receipts, hashes, decompiled output, disassembly, videos, probes and findings separate. Do not edit the originals or publish private/proprietary artifacts. File presence is not proof of a currently loaded build or the build used when an older ticket was reported.
- Trace ownership from deployed item/recipe definitions, not the item's display name. One plugin may define item appearance/IDs, another perform click-to-combine conversions, and another consume the completed item for effects. If the initially suspected JAR has no relevant event handler, inspect the narrowly related integration before blaming it.
- Paper exposes Bukkit/Spigot-compatible classes under `org.bukkit.*`. These package names do not identify the server as Bukkit. Consult Paper's own API/source and verify the actual server build separately.

## Audit the transaction, not just the arithmetic

1. Trace item recognition, recipe orientation, quantity checks, output construction, cancellation priority, cursor mutation, clicked-slot mutation, world drops, scheduled callbacks, close/quit handling and rollback.
2. Distinguish a cloned output cache from a stale input snapshot. Correct cloning can coexist with a transaction that creates the output immediately but defers consumption.
3. Look for a complete transaction boundary. A next-tick task that blindly writes a captured cursor remainder after granting an output can duplicate returned cursor items, reuse inputs across queued clicks, or overwrite unrelated later cursor contents.
4. Check prior cancellation explicitly. `ignoreCancelled=false` without an `isCancelled()` gate processes events other plugins already denied; label this as an interaction concern until a native protection bypass is demonstrated.
5. Verify exact cursor/slot orientation. A generic recipe matcher does not necessarily support reversing the inputs, and the exposed cursor item may be a container or reusable tool rather than the ingredient.
6. Separate native close settlement from a modeled assumption. Public Paper patches can corroborate carried-item settlement, but a different upstream release is not proof of the deployed packet loop or persistence behavior.

## Tight offline probe without booting a server

When local code execution is authorized, extract only the implicated original listener and small supporting classes into an allowlisted class directory. Do not put the entire plugin JAR on the runtime classpath or initialize plugin lifecycle classes. Compile explicit API/manager mocks and controlled scheduler/close models in a separate directory. Assert runtime code-source locations and hash the extracted classes before/after execution.

Use original recipe-manager bytecode with maps faithfully derived from the downloaded YAML where practical. Record which dependencies are mocked, especially item metadata, identity lookups, inventory views, scheduler behavior, native packet validation and save/relog persistence. A synthetic event schedule is a witness of behavior under that schedule, not a native game reproduction.

Verify decompiler conclusions independently with disassembly. If launcher binaries are absent but the JDK modules exist, discover the runtime version and try:

```bash
java --module jdk.jdeps/com.sun.tools.javap.Main -classpath originals/plugin.jar -c -p -v package.Listener
java --module jdk.compiler/com.sun.tools.javac.Main --source <matching-version> --target <matching-version> -classpath checks/original-classes -d checks/classes <owned-sources>
```

Some installations expose compiler modules but lack the release symbol archive, so `--release` can fail even for the runtime version; inspect compiler help before switching to matching source/target settings. Do not install a new JDK reflexively.

Good: hash-pinned original class execution against explicitly documented mocks, comparing normal ordering with close-before-task, queued clicks, intervening cursor changes, cancellation and offline status.

Bad: reconstructing plausible production output, claiming a modeled close is actual Paper, interpreting tests that assert defects as a repaired plugin passing, executing plugin bootstrap merely to inspect bytecode, or applying a production patch without authorization.

## Interpret and remediate proportionately

- Treat latency/jitter as a possible influence on event timing, not an established cause or a required high-ping condition. A server-side split transaction does not require packet reordering or simultaneous threads. Report native schedule reachability as unverified until exercised.
- Preserve both invariants: no output without committed ingredient cost, and no stale task overwriting unrelated state. Merely cancelling a delayed debit after close can leave a free output; increasing delays or forcing client resynchronization does not settle the transaction.
- Recommend committing consumption/output together or deferring and revalidating the whole operation, handling overlapping work and close/quit/cancellation as full settlement or rollback. Verify on an authorized isolated matching Paper/plugin stack before claiming live exploitability, persistence or repair.
