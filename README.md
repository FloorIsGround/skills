# FloorIsGround Agent Skills

Custom agent skills authored by [FloorIsGround](https://github.com/FloorIsGround) for software engineering, multi-agent orchestration, ML training and evaluation, security and protocol auditing, Linux operations, research verification, and Minecraft mod development.

## Installation

Install all or selected skills with the Skills CLI:

```bash
npx skills add FloorIsGround/skills
```

Or copy any `<skill-name>/` directory containing `SKILL.md` into your agent harness's skills directory (for example `~/.agents/skills/`, `~/.claude/skills/`, or `~/.hermes/skills/`).

---

## Skills Catalog (42)

### Agent Workflows & Orchestration
- [`ai-coding-agent-workflows`](ai-coding-agent-workflows/SKILL.md) — Delegating, verifying, and integrating coding-agent work, including stateful feature verification and parallel refactor lanes.
- [`fan-out-delegation`](fan-out-delegation/SKILL.md) — Deciding between serial execution, bounded delegation, parallel implementation/review lanes, and concurrency budgeting.
- [`council`](council/SKILL.md) — Bounded multi-model review protocol with frozen checkpoints, findings ledgers, and recheck budgets (adapted from `t3dotgg/tstack`, MIT).
- [`practical-shipping`](practical-shipping/SKILL.md) — Shipping the smallest complete vertical slice backed by proportionate, direct verification evidence.
- [`merge-reconciler`](merge-reconciler/SKILL.md) — Neutral third-party git merge-conflict arbitration with explicit hunk classification and hotspot escalation.
- [`mcp-integration-workflows`](mcp-integration-workflows/SKILL.md) — Connecting, hardening, testing, and safely releasing MCP servers, including multi-user policy boundaries and OpenAI secure MCP tunnels.

### Software Engineering, Porting & Code Audits
- [`codebase-discovery-workflows`](codebase-discovery-workflows/SKILL.md) — Read-only subsystem topography, portability/action-survivability audits, and programmatic import hygiene.
- [`design-package-adversarial-review`](design-package-adversarial-review/SKILL.md) — Mechanical adversarial auditing of design docs, UI status-string contracts, CI false-green gates, and benchmark/replay promotion gates.
- [`cross-language-port-parity`](cross-language-port-parity/SKILL.md) — Golden-oracle cross-language porting (TS/JS ↔ Python), subtle runtime/URL divergences, and scaffold hygiene.
- [`implementation-parity-oracles`](implementation-parity-oracles/SKILL.md) — Proving fast, compact, or data-oriented implementations match reference oracles (numerical traps, bit-exact JSON, allocator-verified perf).
- [`deterministic-simulation-design`](deterministic-simulation-design/SKILL.md) — Data-oriented parallel simulation architecture, stateless keyed RNG, barrier taxonomy, and cross-runtime hash equality gates.
- [`canvas-timeseries-dashboard-debugging`](canvas-timeseries-dashboard-debugging/SKILL.md) — Empirically verified uPlot, canvas, and live-telemetry time-series dashboard debugging and render-path performance auditing.
- [`javascript-dependency-operations`](javascript-dependency-operations/SKILL.md) — Lockfile-preserving JS/TS dependency management and cross-process install locking.

### Security, Assurance & Protocol Forensics
- [`python-agent-tool-boundary-hardening`](python-agent-tool-boundary-hardening/SKILL.md) — Security engineering for Python LLM tool runtimes (DNS-pinned SSRF, SNI, streamed byte caps, delimiter spoofing, PID-1 reaping).
- [`security-and-source-acceptance-reviews`](security-and-source-acceptance-reviews/SKILL.md) — Read-only source acceptance, safe release-archive and JAR static security reviews, offline Rust pre-install audits, desktop OAuth privacy, and GPU firmware review.
- [`critical-infrastructure-ai-assurance`](critical-infrastructure-ai-assurance/SKILL.md) — Separating provider, model, and application safety cases with A–D evidence grades and zero-data-retention tradeoffs.
- [`pcap-protocol-analysis`](pcap-protocol-analysis/SKILL.md) — Packet and telecom protocol forensics with `tshark`, `pyshark`, and pure-binary `dpkt` for SCTP/Diameter/VLAN captures.
- [`telecom-interconnect-assurance`](telecom-interconnect-assurance/SKILL.md) — Confidentiality-safe IR.21/RAEX, IR.85, GRX/IPX, TADIG, and routing-metadata anomaly analysis.
- [`apt-upgrade-cve-audit`](apt-upgrade-cve-audit/SKILL.md) — Auditing pending Debian/Ubuntu security upgrades against Launchpad changelogs and loaded-module exposure.

### ML, Training, Compression & Evaluation
- [`llm-pretraining`](llm-pretraining/SKILL.md) — Pretraining and non-standard SLM/LLM architecture design, continuation, and precision recipes.
- [`llm-training-workflows`](llm-training-workflows/SKILL.md) — Post-training, distillation, RLVR/GRPO, trace curation, and weight-space edits.
- [`distributed-training`](distributed-training/SKILL.md) — Validating distributed training steps, sharding, step parity, and profiling throughput.
- [`rl-environment-training`](rl-environment-training/SKILL.md) — Training RL policies in simulators and tool-use trajectory environments.
- [`colab-training-operations`](colab-training-operations/SKILL.md) — Repeatable ML and SLM training, sizing, and checkpoint/resume operations on Google Colab.
- [`vastai-cloud-operations`](vastai-cloud-operations/SKILL.md) — Battle-tested Vast.ai GPU operations, CLI quirks, teardown watchdogs, and cost estimation.
- [`paid-compute-experiment-operations`](paid-compute-experiment-operations/SKILL.md) — Preflight adversarial gates, gated sensitivity runs, and lease watchdogs for paid GPU compute.
- [`training-experiment-methodology`](training-experiment-methodology/SKILL.md) — Running and auditing controlled ML experiments, frozen evidence, and intervention validation.
- [`ai-benchmark-design`](ai-benchmark-design/SKILL.md) — Designing reproducible, calibrated benchmarks for atypical models, agents, and microworlds.
- [`dataset-ingestion-and-conversion`](dataset-ingestion-and-conversion/SKILL.md) — Dataset identity verification, conversion contracts, tokenized preflight, and hub release checks.
- [`hf-model-vetting-and-deployment`](hf-model-vetting-and-deployment/SKILL.md) — Security-first Hugging Face checkpoint vetting, zero-download HTTP `Range` safetensors diffing, and MoE VRAM sizing.
- [`q1-binary-compression`](q1-binary-compression/SKILL.md) — Empirical `Q1_g128` 1-bit binary weight compression forensics, quantization pitfalls, and serving architecture notes.

### Research, Technical Writing & Verification
- [`research-and-monitoring-workflows`](research-and-monitoring-workflows/SKILL.md) — Evidence-ladder literature verification, arXiv HTML table extraction, HF model-card recon, and pricing/API auditing.
- [`paper-claim-audit`](paper-claim-audit/SKILL.md) — Six-phase protocol for auditing empirical and mathematical claims in research papers, including baseline back-computation.
- [`acm-ieee-technical-writing`](acm-ieee-technical-writing/SKILL.md) — ACM and IEEE manuscript engineering across LaTeX and Word/OOXML with claim/reproducibility ledgers.
- [`model-release-recipe-analysis`](model-release-recipe-analysis/SKILL.md) — Primary-source reconstruction of model release recipes with explicit evidence labeling.
- [`release-announcement-verification`](release-announcement-verification/SKILL.md) — Forensic verification of edited or pulled launch posts via HN Algolia and Wayback CDX timelines.

### Linux Systems & Storage Operations
- [`linux-service-operations`](linux-service-operations/SKILL.md) — Linux, systemd, Docker, Proxmox, reverse-proxy, and fleet security operations.
- [`linux-desktop-setup`](linux-desktop-setup/SKILL.md) — Hard-won Linux desktop troubleshooting (Flatpak/NVIDIA, Cinnamon recovery, USB input stalls, game clipping, OpenRGB).
- [`storage-audit`](storage-audit/SKILL.md) — Disk/inode accounting, hardlink deduplication, SQLite WAL migrations, Proxmox thin-pool math, and Windows NTFS space audits.

### Minecraft Mod Development
- [`minecraft-fabric-mod-dev`](minecraft-fabric-mod-dev/SKILL.md) — Fabric mod development architecture, spatial-grid tick scheduling, fast Client GameTests, and release checklists.
- [`minecraft-multiloader-mod-dev`](minecraft-multiloader-mod-dev/SKILL.md) — In-game-verified Stonecutter + Fabric/NeoForge/Forge multi-loader porting across modern Minecraft versions.
- [`minecraft-mod-load-testing`](minecraft-mod-load-testing/SKILL.md) — Headless dedicated-server MSPT/JFR load testing against vanilla baselines.

---

## License

MIT License — see [`LICENSE`](LICENSE). Adapted skills preserve upstream license notices in their respective `references/` directories.
