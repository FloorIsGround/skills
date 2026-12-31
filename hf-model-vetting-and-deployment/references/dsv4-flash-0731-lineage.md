# Worked example: DeepSeek-V4-Flash-0731 lineage forensics (2026-08-05)

Real session that produced the `scripts/compare_checkpoints.py` workflow. Goal:
determine whether `deepseek-ai/DeepSeek-V4-Flash-0731` was a new architecture,
a rename, or a weight delta of existing checkpoints — using ONLY the HF API and
HTTP Range requests, no weight downloads.

## Candidate discovery

```bash
curl -sL 'https://huggingface.co/api/models?author=deepseek-ai&sort=lastModified&direction=-1&limit=100'
curl -sL 'https://huggingface.co/api/models?search=deepseek-v4&sort=lastModified&direction=-1&limit=50'
```

Family found (all MIT, all `deepseek_v4` model_type):
| repo | created | lastModified | HEAD sha (full) |
|---|---|---|---|
| deepseek-ai/DeepSeek-V4-Flash-0731 | 2026-07-31 | 2026-08-01 | 7872f01b1d1fe23eabc4c98b48bffcef5a386062 |
| deepseek-ai/DeepSeek-V4-Flash (Preview) | 2026-04-22 | 2026-06-22 | 60d8d70770c6776ff598c94bb586a859a38244f1 |
| deepseek-ai/DeepSeek-V4-Flash-Base | 2026-04-22 | 2026-04-27 | 8855555deef230a27a21a8d6f294b7b7497759b6 |
| deepseek-ai/DeepSeek-V4-Flash-DSpark | 2026-06-27 | 2026-07-04 | 62af8fffb2f7030cac4de2f0169f5b8d1101b646 |
| deepseek-ai/DeepSeek-V4-Pro (sibling arch) | 2026-04-22 | 2026-06-22 | — (7168 hidden / 61 layers / 384 experts) |

Commit history via `GET /api/models/{id}/commits/main` identifies the weight
release commit vs doc-only commits: 0731 = initial `a5afaad1bafd` (07-31T07:30)
→ upload-large-folder `7da4bfdd329d` (weights!) → "Release DeepSeek-V4-Flash-0731"
`9e165c30e270` (07-31T12:02) → HEAD `7872f01b1d1f` ("add sglang cookbook", 08-01).

## Findings (abridged)

- **0731 config.json == DSpark config.json byte-identical (0 diffs).** vs Flash it
  adds only `dspark_block_size:5`, `dspark_markov_rank:256`,
  `dspark_noise_token_id:128799`, `dspark_target_layer_ids:[40,41,42]`, and
  `compress_ratios` 44→46 entries. A **field-by-field** comparison table MISSED
  these (it only compared known keys); a **full JSON deep-diff** caught them.
- **Unchanged everywhere:** hidden 4096, 43 layers, 256 routed / 6 active / 1
  shared experts, vocab 129280, context 1,048,576 (yarn factor 16), FP8 e4m3
  dynamic + FP4 experts (`expert_dtype: fp4`; Flash-Base is `fp8` and 294.7 GB
  vs 159.6 GB release). tokenizer.json byte-identical (sha256 match).
- **No Jinja chat template in any variant** (`chat_template: null`). Chat
  encoding lives in Python (`encoding/encoding_dsv4.py`); that file DID change
  in 0731 (adds `reasoning_effort` low/high/max). Always check for
  `encoding/`-style folders when `tokenizer_config.json` has no template.
- **Manifests:** 0731 weight_map == DSpark weight_map (72,317 tensors,
  166,878,536,440 B, 48 shards). vs Flash: 46→48 shards, +3,140/−10 tensors,
  all 43 layer blocks (67,606 tensors) structurally identical; MTP block
  restructured (`mtp.0` e_proj→main_proj, new `mtp.1` 256-expert block,
  `mtp.2` with `markov_head`/`confidence_head`).
- **Bytes (the part manifest comparison can't prove):** shard-prefix hashing
  showed 0731 vs DSpark identical in 46/48 shards; DIFF in shard 1
  (`embed.weight` only) and shard 45 (`hc_head_*`, `head.weight`, `norm.weight`).
  Per-tensor samples pinned the real delta to 4 tensors: `embed.weight`,
  `head.weight` (LM head), `norm.weight` (final RMSNorm), `hc_head_scale`.
  Embedding row-scan showed rows 0,1,2,100,1000,50000,127999,128000,129279
  changed while rows 128700,128799 were identical → partial (post-training)
  update, not re-randomization. DSpark vs Flash: shards 1–45 byte-identical →
  DSpark = Flash + appended MTP speculator.

## API / technique gotchas discovered

1. `GET /api/models/{id}?expand[]=siblings` returns siblings but **size/blobId
   can be null for LFS files** — use `GET /api/models/{id}/tree/main?recursive=true`
   for reliable per-file sizes.
2. **Manifest equality ≠ byte identity.** Identical weight_map + total_size +
   per-shard sizes still hid a 4-tensor weight delta. Always byte-sample.
3. **Shard filenames encode the total count** (`model-00001-of-00048` vs
   `...-of-00046`): comparing files across repos with different shard counts
   needs name normalization, or compare tensors via weight_map instead.
4. **64 KB prefix sampling only covers the header for high-tensor shards** —
   a large safetensors header alone can make two files "DIFF" on prefix hash
   while all tensor data is identical (or vice versa). Parse the header
   (`8-byte LE length` + JSON) and sample data regions via `data_offsets`.
5. A shard may hold a single tensor (shard 1 was just `embed.weight`), so a
   shard-level "DIFF" doesn't mean architecture change.
6. Range requests (`Range: bytes=start-end`) on `resolve/main/` URLs are cheap
   and reliable — the workhorse for large-model byte forensics.
7. Official model card is primary lineage evidence: 0731 README states it
   "has the same model structure as DeepSeek-V4-Flash-DSpark, i.e. it comes with
   a speculative decoding module attached" — confirm card claims with the
   byte-level check rather than trusting them.
