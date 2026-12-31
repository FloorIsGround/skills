---
name: vastai-cloud-operations
description: Manage Vast.ai GPU instances with cost-aware cleanup.
version: 0.1.0
author: FloorIsGround
metadata:
  hermes:
    tags: [VastAI, CloudGPU, CostControl, Research]
---

# Vast.ai Cloud Operations

Use this skill to authenticate, compare offers, rent capable GPUs, manage workloads through the Vast.ai CLI or REST API, retrieve results, and destroy resources promptly. It does not authorize unbounded spending or persistent cloud storage; prefer the CLI, use the raw API only when automation needs it, and use the included stdlib-only estimator for total-cost comparisons.

## When to Use

- “Rent the cheapest capable GPU on Vast.ai.”
- “Spin up a Vast.ai instance for this public research run.”
- “Compare Vast offers including transfer and storage.”
- “Manage, stop, restart, or destroy my Vast instance.”
- “Automate Vast.ai through its REST API.”
- “Download the results and clean up all cloud data.”

## Prerequisites

- A Vast.ai account with prepaid credit.
- Python 3 and the Vast.ai CLI: run `uv tool install vastai` in a shell so its dependencies remain isolated. Do not install it into your agent runtime virtual environment.
- A dedicated scoped API key from the Vast.ai console Keys page. Grant instance management only when possible; do not grant billing or API-key management.
- `VAST_API_KEY` stored as a secret in the active environment or secret store, never committed or pasted into source files.
- An SSH public key registered with Vast.ai. Create one through `vastai create ssh-key`. With Vast.ai CLI 1.4.0, passing a filename may store the literal path as `public_key`; for an existing key, read it with `read_file`, then pass the actual OpenSSH public-key text to `vastai create ssh-key "<ssh-ed25519 ...>"`. Verify `vastai show ssh-keys --raw` starts with `ssh-` rather than `/home/`.
- A stated workload requirement: GPU VRAM, GPU count, CUDA capability, system RAM, disk size, expected runtime, and expected upload/download volume.

## How to Run

Load this skill, then invoke Vast.ai commands and `scripts/estimate_cost.py` through the `terminal` tool. Use `web_extract` on the official references when current behavior or fields may have changed, and use `read_file` or `search_files` to verify local inputs and downloaded results.

Before any paid rental, present the capable shortlist, estimated all-in cost, and intended teardown point. Create the instance only after explicit approval unless the user has already supplied a concrete budget and autonomous-rental authorization for the current task.

## Quick Reference

- `uv tool install vastai`
- `vastai --help`
- `vastai set api-key "$VAST_API_KEY"`
- `vastai show user`
- `vastai search offers '<query>' --storage DISK_GIB --raw`
- `vastai create instance OFFER_ID --image IMAGE --disk DISK_GB --onstart-cmd "COMMAND" --ssh --direct`
- `vastai show instance INSTANCE_ID`
- `vastai ssh-url INSTANCE_ID`
- `vastai copy local:./data/ INSTANCE_ID:/workspace/data/`
- `vastai copy INSTANCE_ID:/workspace/results/ local:./results/`
- `vastai stop instance INSTANCE_ID`
- `vastai destroy instance INSTANCE_ID -y`
- `GET https://console.vast.ai/api/v1/instances/` (list instances)
- `POST https://console.vast.ai/api/v0/bundles/`
- `PUT https://console.vast.ai/api/v0/asks/OFFER_ID/`
- `GET https://console.vast.ai/api/v0/instances/INSTANCE_ID/`
- `DELETE https://console.vast.ai/api/v0/instances/INSTANCE_ID/`
- CLI lifecycle: <https://docs.vast.ai/cli/hello-world>
- Offer fields: <https://docs.vast.ai/cli/reference/search-offers>
- API lifecycle: <https://docs.vast.ai/api-reference/hello-world>
- Pricing: <https://docs.vast.ai/guides/instances/pricing>
- Billing: <https://docs.vast.ai/guides/reference/billing>
- API keys: <https://docs.vast.ai/guides/reference/api-keys>

## Procedure

1. **Authenticate with least privilege.**

   Invoke through `terminal`:

   ```bash
   vastai set api-key "$VAST_API_KEY"
   vastai show user
   ```

   Confirm the expected account and available `credit` without displaying the key. Use a separate revocable key for automated agent runs; rotate or delete it when access is no longer needed.

2. **Define the capability floor and transfer plan.**

   Record the minimum acceptable `gpu_ram`, `num_gpus`, `compute_cap`, `cpu_ram`, `disk_space`, and `duration`. Estimate input, model, checkpoint, and result sizes before renting. Prefer public datasets downloaded directly by the instance only when the host’s download rate is cheaper than uploading from local storage and the source is trusted.

3. **Search only currently rentable offers.**

   Start with verified, reliable machines and direct SSH. Example for a single 24 GB GPU:

   ```bash
   vastai search offers 'rentable=true verified=true reliability>0.98 num_gpus=1 gpu_ram>=24 direct_port_count>=1 disk_space>=100' --storage 100 -o 'dph' --raw
   ```

   For checkpointable work, compare interruptible pricing separately:

   ```bash
   vastai search offers 'rentable=true verified=true reliability>0.98 num_gpus=1 gpu_ram>=24 disk_space>=100' --storage 100 --interruptible -o 'dph' --raw
   ```

   Do not select on headline hourly price alone. Capture each candidate’s `dph_base`, `storage_total_cost`, `dph_total`, `discounted_dph_total`, `storage_cost`, `inet_down_cost`, `inet_up_cost`, `inet_down`, `inet_up`, reliability, VRAM, and disk/network performance. Relax verified/reliability constraints only when the savings justify the operational risk and the workload contains no private data.

4. **Estimate all-in cost for every capable finalist.**

   Vast.ai CLI 1.4.0 reports compute as `dph_base`, hourly storage for the requested allocation as `storage_total_cost`, their sum as `dph_total`, `storage_cost` in $/GB/month, and internet rates in $/GB. Pass `dph_base` as `--gpu-hourly` to avoid counting storage twice. Invoke the bundled estimator through `terminal`:

   ```bash
   python scripts/estimate_cost.py --gpu-hourly 0.40 --runtime-hours 6 --storage-gb 100 --storage-monthly-per-gb 0.15 --instance-hours 7 --download-gb 80 --download-per-gb 0.02 --upload-gb 5 --upload-per-gb 0.02
   ```

   Set `instance-hours` to include image loading, setup, compute, result retrieval, and cleanup margin. Compare the total, expected completion time, and interruption risk. Choose the cheapest offer that still satisfies the capability floor and deadline.

5. **Confirm scope before spending.**

   Report offer ID, GPU model/count/VRAM, image, disk allocation, expected runtime, GPU cost, storage cost, both transfer costs, all-in estimate, and teardown condition. Treat instance creation as a paid side effect.

6. **Create and record the instance.**

   Invoke through `terminal`, replacing every placeholder:

   ```bash
   vastai create instance OFFER_ID --image pytorch/pytorch:2.4.0-cuda12.4-cudnn9-runtime --disk 100 --onstart-cmd "nvidia-smi" --ssh --direct
   ```

   Immediately record the returned `new_contract` as `INSTANCE_ID`, the offer assumptions, creation time, and teardown condition in the task notes. Storage billing starts at creation; GPU billing starts when running.

7. **Poll with a timeout and terminal-state checks.**

   ```bash
   vastai show instance INSTANCE_ID
   ```

   Check every 10–30 seconds until `running`. Abort and destroy on `exited`, `unknown`, or `offline`; never leave an unbounded poll loop accruing storage charges. Typical image boot time is 1–5 minutes.

8. **Connect and stage only necessary data.**

   ```bash
   vastai ssh-url INSTANCE_ID
   vastai copy local:./data/ INSTANCE_ID:/workspace/data/
   ```

   Do not upload credentials, private datasets, unrelated repositories, or irreplaceable data. Use disposable workspace paths. Pin public model/dataset revisions where supported so reruns are reproducible.

9. **Run and monitor the workload.**

   Invoke the workload through `terminal` over the returned SSH endpoint. Write outputs under `/workspace/results/`, checkpoint interruptible jobs to a location that can be copied out frequently, and compare actual elapsed time against the budget. If the workload cannot finish within the approved budget, stop and report rather than silently extending spend.

10. **Retrieve and verify results before doing any secondary work.**

   ```bash
   vastai copy INSTANCE_ID:/workspace/results/ local:./results/
   ```

   Use `search_files` to confirm expected local artifacts and `read_file` for readable reports. For binary artifacts, invoke the project’s validation or checksum command through `terminal`. Never destroy the only valid copy.

   **Teardown is a parent-owned, non-deferrable checkpoint.** The first actions after a paid workload exits are: retrieve outputs, verify the local copy, destroy the instance, and confirm it is gone. When responses are already durable in a local journal, destroy and verify the owned rental before expensive local scoring/report generation. A wrapper killed by default SIGTERM need not execute Python `finally`: retain the independent watchdog and explicitly recover teardown in the parent. Distinguish the inference child's exit/committed final-identity marker from the wrapper's exit; after wrapper interruption, regenerate reports from the unchanged local journal and independently verify them without resending inference or pretending the wrapper exited normally. Do not postpone those actions while writing reports, posters, logbooks, or other secondary deliverables. When the agent has a finite tool-call budget, reserve enough calls for this checkpoint and run the workload in the background with completion notification so completion cannot pass silently.

   **Launch-budget gate:** do not start paid compute near the session/tool-iteration ceiling. Before rental, reserve explicit calls for readiness, staging verification, at least one progress/error check, result retrieval, checksum/readback, destroy, and active-list confirmation. Prefer launching the bounded GPU run before lengthy logbook/poster authoring. Where practical, add a remote wall-clock timeout and a self-cleaning result upload path; scheduler/process notification is not a substitute for destroying a billable instance.

11. **Destroy promptly; do not merely stop.**

   ```bash
   vastai destroy instance INSTANCE_ID -y
   vastai show instances-v1 --raw
   ```

   Issue the destroy command as a **standalone shell command**. Do not combine it with pipes to `python -c`, shell-interpreter commands, or unrelated verification commands: an approval-gated harness may correctly require approval for the compound command even when the Vast destroy subcommand itself would run under smart approvals. Verify zero active instances in a separate command call.

   For unattended paid work, approval bypass alone is not a sufficient fail-safe: an agent can hang before issuing teardown. At instance creation, register a deterministic external lease/watchdog (prefer a user-level systemd timer or script-only scheduler) that stops the instance at its hard runtime limit and destroys it after a short recovery grace period. Keep the watchdog independent of the LLM session and label/record the instance ID plus expiry. If the agent harness itself must execute destructive Vast commands without prompts, prefer a scoped allowlist entry for `vastai` over globally disabling command approvals; the latter disables approval for every command. Keep the Vast API key restricted to instance lifecycle permissions.

   `vastai stop instance` halts compute charges but storage charges continue. Use stop only for a deliberate short pause or as the watchdog's short recovery grace period, with a scheduled destruction time. Destroy after outputs are local; do not retain cloud disks “just in case.”

12. **Audit cleanup and actual charges.**

   Verify the instance no longer appears as active, review the Vast.ai Charges view for GPU, reserved disk, upload, and download usage, and compare actual charges with the estimate. Revoke temporary keys and remove temporary local key configuration when access ends.

13. **Use the REST API only when CLI orchestration is insufficient.**

   Send `Authorization: Bearer $VAST_API_KEY`. Search with `POST /api/v0/bundles/`, create with `PUT /api/v0/asks/OFFER_ID/`, poll with `GET /api/v0/instances/INSTANCE_ID/`, and destroy with `DELETE /api/v0/instances/INSTANCE_ID/`. Creation returns `new_contract`; the returned `instance_api_key` is restricted to starting, stopping, or destroying that instance. Prefer the CLI for routine work because it handles integration details.

## Inference storage sizing

- Measure the exact pinned runtime image with `docker image inspect --format '{{.Size}}'` and the deployment model files before selecting a disk allocation. Distinguish uncompressed logical image size, registry download size, shared physical layers and writable workspace; do not assume provider quota accounting treats all four alike. If official docs do not specify whether base layers count toward the allocation, label that unresolved rather than claiming a verified fit.
- Exclude Hugging Face `.cache` partial downloads and duplicated model copies from the minimal deployment artifact, but budget download/install temporary space, compiler caches and bounded logs separately. A model directory's `du` total can be much larger than its actual weights. Do not delete caches without authorization.
- Treat a slim single-model image as an unmeasured optimization until built and exercised. Large development serving images may exceed a casually chosen 50 GB disk before adding any weights. Long-context KV cache is normally GPU/system RAM, not persistent disk unless explicit offloading is enabled.

## Serverless cost and scale-to-zero checks

- Refresh the official serverless pricing, managing-scale and endpoint-parameter docs before advising. Serverless uses marketplace rates and per-second billing, but both Ready and Loading workers incur GPU compute; Creating and Inactive workers still incur storage and transfer charges. Do not describe serverless as charging only during inference.
- Distinguish zero active workers with retained inactive disks from zero total workers. Budget retained disk lifetime, image/model downloads, loading and idle grace alongside inference. Local cached-engine readiness does not establish fresh cloud provisioning latency; the Vast quickstart's initial-deployment guidance is not a measurement for a custom checkpoint.
- Set an explicit worker ceiling and all scaling floors before creating a paid endpoint. The docs can mix `min_workers`, `cold_workers`, `cold_mult` and `min_cold_load`; inspect installed CLI/API schemas rather than copying a partial recipe. Some defaults maintain multiple workers. Ordinary offer-search results are price candidates, not proof the custom serverless template can recruit and run them.
- Treat `vastai run benchmarks` as a paid orchestration command, not a free inventory query: it rents real GPUs. Get explicit budget authorization first. Use read-only `search offers` for preliminary comparisons, include the intended CUDA/CPU/RAM/disk constraints, and label those filters so headline website floors are not confused with eligible offers.

## Pitfalls

CLI 1.4-specific SSH, account-credit, and offer-field details are condensed in `references/vast-cli-1.4-quirks.md`; re-check them against live help when the installed version changes.

- Install the CLI as an isolated tool with `uv tool install vastai`. Vast.ai CLI 1.4.0 pins `cryptography==49.0.0`, while an agent runtime may pin an older `cryptography` release (e.g., `46.x`); installing Vast.ai into the agent virtual environment can break dependency compatibility.
- Vast.ai CLI 1.4.0 may store a literal filename when `create ssh-key` is given a `.pub` path, yielding `public_key: "/home/...pub"` and `Permission denied (publickey)`. Register the actual OpenSSH key text and verify with `show ssh-keys --raw` **before creating an instance**. An instance created while only the malformed path entry exists may not inherit a corrected key; `attach ssh` can report success without restoring login. After one attach + fresh-endpoint test (and at most one reboot), destroy/recreate the disposable instance rather than burning paid time on repeated identical SSH attempts.
- `vastai copy`/rsync can print `Permission denied (publickey)` or `rsync error` yet still return exit code 0. Never trust the exit code alone: inspect output and verify the destination file. When copy integration is unreliable, use the direct SSH mapping from `show instance --raw` (`public_ipaddr` plus `ports['22/tcp'][*].HostPort`) with `scp -i KEY -o IdentitiesOnly=yes -P PORT`; verify remotely before launching.
- `ssh-url` may expose a proxy endpoint while the raw instance record also contains a direct mapped port. If the proxy closes or rejects authentication, try the direct `public_ipaddr:HostPort` with the matching private key and `IdentitiesOnly=yes`; do not repeat the same failed endpoint unchanged.
- In `vastai show user --raw`, usable prepaid funds are reported as `credit`; `balance` may remain zero. Do not reject an account as unfunded by checking `balance` alone.
- Vast.ai CLI 1.4.0 offer JSON may leave legacy `dph` null. Use `dph_base` for compute, `storage_total_cost` for allocated hourly storage, and `dph_total`/`discounted_dph_total` for the combined hourly figure before bandwidth.
- GPU price is not total price. Include GPU runtime, disk lifetime, both transfer directions, and setup/cleanup overhead.
- `storage_cost` from offer search is $/GB/month; the estimator uses a 30-day/720-hour month. Billing is ultimately per second, so estimates can differ slightly.
- `inet_down_cost` and `inet_up_cost` are $/GB offer fields. Charges accrue per byte and may not appear in the headline hourly figure.
- “Upload” and “download” are from the instance/host perspective; verify direction before estimating a large transfer.
- Loading instances do not incur active rental according to Vast billing documentation, but allocated storage begins charging at creation.
- Stopped instances retain disks and continue storage billing. Destruction is the normal end state.
- Hosts set prices, so offers and rates can change. Re-query immediately before creation.
- Interruptible instances can pause unexpectedly. Use them only for restartable, checkpointed workloads.
- A highly reliable or verified host may cost more but finish sooner; failed runs, repeated downloads, and lost checkpoints can erase nominal savings.
- `--onstart-cmd` is limited to 16 KB. Use an image or staged script for larger setup logic.
- `actual_status` values `exited`, `unknown`, and `offline` will not become `running` without intervention.
- Vast.ai CLI 1.4.0 uses `GET /api/v1/instances/` for the paginated instance list; the legacy v0 list endpoint returns HTTP 410. Individual instance operations such as `GET` or `DELETE /api/v0/instances/INSTANCE_ID/` remain on v0.
- The raw REST API is an advanced surface. Avoid recreating CLI behavior unless automation requires it.
- Never expose `VAST_API_KEY` in logs, command output, source control, screenshots, or task artifacts. `vastai create instance ... --raw` can return an `instance_api_key` alongside `new_contract`: parse the JSON inside the command boundary and print only the instance ID, never relay the raw create response.

## Verification

Invoke through `terminal`:

```bash
vastai show user && vastai search offers 'rentable=true verified=true num_gpus=1' --limit 1 --raw
```

Success means authentication works and at least one current offer can be queried without creating a paid resource.
