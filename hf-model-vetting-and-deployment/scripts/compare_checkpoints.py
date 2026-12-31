#!/usr/bin/env python3
"""Compare two Hugging Face model repos for checkpoint lineage — zero weight downloads.

Answers "is B the same model as A, a delta of A, or a different model?" by comparing:
  1. repo metadata + (optionally) commit history
  2. config.json / tokenizer_config.json via FULL JSON deep-diff (field-by-field
     lists miss new keys — e.g. DeepSeek V4's dspark_*, compress_ratios length,
     expert_dtype were only caught by a full diff)
  3. model.safetensors.index.json manifests (weight_map equality, total_size,
     tensor namespaces, shard counts)
  4. actual weight bytes via HTTP Range sampling on resolve/ URLs:
       a. shard prefix hashes (cheap first pass)
       b. per-tensor samples parsed from safetensors headers (data_offsets)
       c. row-level scan of a 2D tensor (e.g. embedding rows) to scope changes

CRITICAL LESSON: identical manifests (weight_map + total_size + file sizes) do NOT
prove identical bytes. DeepSeek-V4-Flash-0731 shared an identical manifest with
-V4-Flash-DSpark yet had different embed.weight / head.weight / norm.weight bytes.

Usage:
  compare_checkpoints.py REPO_A REPO_B
  compare_checkpoints.py REPO_A REPO_B --commits
  compare_checkpoints.py REPO_A REPO_B --tensors head.weight norm.weight
  compare_checkpoints.py REPO_A REPO_B --rows embed.weight 0 100 128000

Stdlib only (urllib), Python 3.8+. Range requests work on HF resolve/ endpoints.
"""
import argparse
import hashlib
import json
import struct
import sys
import urllib.request
from collections import Counter

UA = {"User-Agent": "hermes-agent"}
DTYPE_SIZE = {"F32": 4, "F16": 2, "BF16": 2, "I64": 8, "I32": 4, "I16": 2, "I8": 1,
              "U8": 1, "BOOL": 1, "F8_E4M3": 1, "F8_E5M2": 1}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read() if binary else json.load(r)


def get_range(repo, path, start, end):
    url = f"https://huggingface.co/{repo}/resolve/main/{path}"
    req = urllib.request.Request(url, headers={**UA, "Range": f"bytes={start}-{end}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def deep_diff(a, b, path="", out=None):
    if out is None:
        out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                out.append((f"{path}/{k}", "<absent>", b[k]))
            elif k not in b:
                out.append((f"{path}/{k}", a[k], "<absent>"))
            else:
                deep_diff(a[k], b[k], f"{path}/{k}", out)
    elif isinstance(a, list) and isinstance(b, list):
        if a != b:
            out.append((path, a, b))
    elif a != b:
        out.append((path, a, b))
    return out


def safetensors_header(repo, path, nbytes=1 << 20):
    data = get_range(repo, path, 0, nbytes - 1)
    hlen = struct.unpack("<Q", data[:8])[0]
    if hlen > nbytes - 8:
        raise ValueError(f"header is {hlen} bytes but only fetched {nbytes}; raise window")
    return hlen, json.loads(data[8:8 + hlen])


def main():
    ap = argparse.ArgumentParser(description="HF checkpoint lineage comparator (no downloads)")
    ap.add_argument("repo_a")
    ap.add_argument("repo_b")
    ap.add_argument("--commits", action="store_true", help="print commit history for both repos")
    ap.add_argument("--shard-sample", type=int, default=65536,
                    help="bytes sampled from start of each shard (default 65536)")
    ap.add_argument("--tensors", nargs="+", help="drill: sample these tensors in both repos")
    ap.add_argument("--rows", nargs="+",
                    help="drill: 2D tensor name + row indices, e.g. embed.weight 0 100 128000")
    args = ap.parse_args()
    A, B = args.repo_a, args.repo_b
    print(f"### {A}  vs  {B}")

    # 1) metadata
    for r in (A, B):
        d = get(f"https://huggingface.co/api/models/{r}")
        print(f"{r}: created={d.get('createdAt')} lastModified={d.get('lastModified')} "
              f"sha={d.get('sha')} likes={d.get('likes')} dl={d.get('downloads')}")

    if args.commits:
        for r in (A, B):
            print(f"\n-- commits {r} --")
            try:
                for c in get(f"https://huggingface.co/api/models/{r}/commits/main?limit=100"):
                    print(f"  {c.get('date','')[:19]}  {c.get('id','')[:12]}  {(c.get('title') or '')[:90]}")
            except Exception as e:
                print(f"  error: {e}")

    # 2) config full deep-diff
    diffs = deep_diff(get(f"https://huggingface.co/{A}/raw/main/config.json"),
                      get(f"https://huggingface.co/{B}/raw/main/config.json"))
    print(f"\nconfig.json diffs: {len(diffs)}")
    for p, va, vb in diffs[:30]:
        print(f"  {p}: A={json.dumps(va)[:90]}  B={json.dumps(vb)[:90]}")

    # 3) weight manifests
    try:
        iA = get(f"https://huggingface.co/{A}/raw/main/model.safetensors.index.json")
        iB = get(f"https://huggingface.co/{B}/raw/main/model.safetensors.index.json")
    except Exception as e:
        print(f"index fetch failed: {e}")
        return
    wmA, wmB = iA["weight_map"], iB["weight_map"]
    print(f"\nweight_map identical: {wmA == wmB}  | #tensors: {len(wmA)} vs {len(wmB)}")
    print(f"total_size: {iA['metadata']['total_size']} vs {iB['metadata']['total_size']}")
    for name, wm in (("A", wmA), ("B", wmB)):
        ns = Counter(k.split(".")[0] for k in wm)
        print(f"  {name} namespaces: {dict(ns)}  shards: {len(set(wm.values()))}")
    onlyA, onlyB = set(wmA) - set(wmB), set(wmB) - set(wmA)
    print(f"tensors only in A: {len(onlyA)} | only in B: {len(onlyB)}")
    for k in sorted(onlyA)[:10]:
        print("   +", k)
    for k in sorted(onlyB)[:10]:
        print("   -", k)

    # 4) shard prefix sampling (same filename convention only; different shard
    #    counts mean filenames encode the total, e.g. ...-of-00048 vs ...-of-00046)
    shA, shB = set(wmA.values()), set(wmB.values())
    common = sorted(shA & shB)
    print(f"\nshard byte-sampling ({args.shard_sample} B prefix; {len(common)} common filenames):")
    if not common:
        print("  no common shard filenames (different shard layouts) — use --tensors instead")
    for f in common:
        hA = sha(get_range(A, f, 0, args.shard_sample - 1))
        hB = sha(get_range(B, f, 0, args.shard_sample - 1))
        print(f"  {f}: {'SAME' if hA == hB else 'DIFF'}")

    # 5) per-tensor drill
    if args.tensors:
        print("\nper-tensor samples (first 256 bytes):")
        for t in args.tensors:
            row = [t, None, None]
            for r, wm in ((A, wmA), (B, wmB)):
                if t not in wm:
                    print(f"  {t}: missing in {r}")
                    row = None
                    break
                try:
                    _, hdr = safetensors_header(r, wm[t])
                    off = hdr[t]["data_offsets"][0]
                    b = get_range(r, wm[t], 8 + off, 8 + off + 255)
                    row[1 if r == A else 2] = sha(b)
                except Exception as e:
                    print(f"  {t} in {r}: error {e}")
                    row = None
            if row:
                print(f"  {t}: A={row[1][:14]}  B={row[2][:14]}  same={row[1] == row[2]}")

    # 6) row-level scan of a 2D tensor (e.g. embedding rows) to scope the change
    if args.rows:
        tname, *rids = args.rows[0], args.rows[1:]
        try:
            rids = [int(x) for x in rids]
        except ValueError:
            print("--rows expects: TENSOR_NAME row0 row1 ..."); return
        print(f"\nrow-level scan of {tname} (rows {rids}):")
        for r, wm in ((A, wmA), (B, wmB)):
            if tname not in wm:
                print(f"  {tname}: missing in {r}"); return
            hlen, hdr = safetensors_header(r, wm[tname])
            meta = hdr[tname]
            if len(meta["shape"]) != 2:
                print(f"  {tname} in {r}: not 2D ({meta['shape']})"); return
            stride = meta["shape"][1] * DTYPE_SIZE.get(meta["dtype"], 2)
            base = 8 + meta["data_offsets"][0]
            for rid in rids:
                if rid >= meta["shape"][0]:
                    print(f"  row {rid} out of range (shape {meta['shape']})"); continue
                b = get_range(r, wm[tname], base + rid * stride, base + (rid + 1) * stride - 1)
                tag = r
                print(f"  row {rid:6} {r}: {sha(b)[:14]}")


if __name__ == "__main__":
    try:
        main()
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code}: {e.reason} (gated repo or missing file?)")
        sys.exit(1)
