# Reusable bounded static-review workflow

This is a task-local workflow record, not a change to another profile or a newly installed global skill.

- Freeze source labels, project/file IDs, paths, API digests and local SHA-256 before interpreting reputation. A source digest match is integrity evidence, not a malware verdict.
- Enumerate every archive occurrence, not only unique nested dependency hashes. Identify ZIP data by magic as well as suffix: `.jarx` and resource `.tbl` files can contain further executable classes.
- Never extract target-controlled paths. Read bounded members in memory, reject traversal/symlink/encryption, and save needed inert bytes under their content hash. Constrain depth, per-entry and cumulative decoded bytes, per-archive and total entry counts.
- Pin a reputable detector's source commit, inspect code/build declarations, and verify downloaded source Git blobs. Compile only the inspected classes needed for static scanning instead of running an unreviewed build wrapper.
- Separate scanner harness errors from negative detections. Explicitly parse every class before calling detectors whose own exceptions can become false; record each failed member. A newer multi-release class can require a newer ASM dependency even while all target code remains unexecuted.
- Cover all classes without upstream `anyMatch` short-circuiting. Use a deterministic flattened corpus with an occurrence/path/member-hash mapping, and verify every class against that map.
- Exercise positive, negative and malformed inert byte-array fixtures without defining or executing the generated classes. A passing fixture verifies the path, not general detector sensitivity.
- Run parsing/analyzers in nonprivileged disposable containers, network disabled, read-only root and artifact/tool mounts, dropped capabilities and bounded CPU/memory/PIDs. Mount only results writable. Do not invoke scanner remove/upload actions.
- Review custom patches completely with `javap -c -p -v`, including annotations, initializers, synthetic methods and metadata. Follow fixed-field/type guards, side effects and failure handling instead of treating reflection as proof of malice.
- Keep generic behavioral flags, true historical malware signatures, source-hash matches, vulnerable libraries and normal updater capabilities separate. Explain the source/sink context of process/network/native access.
- Treat future updater downloads as new bytes outside the frozen result. A recognizable loader is not by itself malware, but a negative bundled-artifact scan does not certify its future remote payloads.
- Preserve actual scan outputs, source/tool hashes, exact counts, limits and initial failures resolved by a full rescan. State no-known-match with limits; never convert it into a guarantee of safety.
