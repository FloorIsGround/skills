# GPU firmware-unlock safety reviews

## Keep telemetry and hardware policy separate

Distinguish thermal throttling, power-budget limiting, idle downclocking and instruction-issue segmentation. Normal nvidia-smi slowdown counters cannot prove a GPU lacks an instruction-rate restriction. Do not interpret a firmware speed-select unlock as ordinary overclocking or increased VRAM.

## Identify the exact card before assessing applicability

Use read-only nvidia-smi/lspci queries, omit UUIDs and serial numbers, and record PCI vendor/device, silicon family and driver. Product suffixes matter: RTX 4070 Ti is AD104 `10de:2782`; RTX 4070 Ti SUPER is AD103 `10de:2705`. GA104 and AD104 are not interchangeable.

Read both the device-admission logic and architecture-specific asset/firmware dispatch at pinned commits. An upstream README can lag an unmerged PR or a fork, and an allowlisted ID may still be untested. Shared Booter firmware across dies is a lead for a port, not proof of safe compatibility. Never recommend adding an unsupported ID alone to bypass validation.

## Review without touching hardware

Download source as inert text. Do not run make, package builds, tests, imports, UEFI executables, kernel probes, release binaries, GPU register writes or firmware tools during a pre-install static review. Build/test targets can execute arbitrary code and package installation can modify every initramfs even when unlock activation is separately opt-in.

Verify source provenance against immutable commit/tree/blob IDs where possible. For generated payload consistency, parse Python source with ast.parse and extract only literal constants with ast.literal_eval, then reconstruct bytes using reviewer-written logic. Never import the generator. Matching hashes prove consistency, not that raw GPU instructions or firmware are safe.

## Trace privilege, lifecycle and recovery

Inspect kernel entry/admission, DMA masks and lifetimes, bus-master enable, firmware authentication/exploit path, MMIO writes, ROM reads versus flash writes, PCI resets, framebuffer removal, driver handoff, suspend/resume and failure cleanup. A failure path that intentionally retains DMA buffers because firmware may still use them means power-off recovery, not force-unload-and-retry.

Separate volatile GPU state from persistent host installation. No VBIOS flash does not mean no boot persistence or no security risk: DKMS, initramfs hooks and kernel parameters can reapply an exploit on every boot. Broad GPU register permissions can have security implications even if the visible goal is performance. Do not promise irreversible damage is impossible.

Before a later explicitly approved experiment, preserve a verified stock boot image and entry, use a one-shot boot route and exact PCI target, establish remote recovery and a maintenance window, and validate reset/resume separately. Leave firmware and driver changes parent-owned.

## Scope safety and speed claims

Report inspected paths and commit, and distinguish static inspection, externally reported hardware evidence and locally exercised behavior. No obvious telemetry in inspected source is not a malware certification or a release-binary-equivalence check. Pinned HTTPS hashes improve reproducibility but do not independently authenticate a project-selected binary source or prove exploit correctness.

Separate Tensor instruction issue rate, GEMM throughput, model prefill, decoding and training step speed. Record datatype, accumulation precision, kernel policy, power/clock settings, inputs and correctness checks. A near-2x issue-rate result on one SKU cannot predict end-to-end gains on another. Memory-bound decode, CPU offload and VRAM capacity can remain unchanged. Keep hardware-unlock experiments separate from model/adaptor changes so attribution remains possible.
