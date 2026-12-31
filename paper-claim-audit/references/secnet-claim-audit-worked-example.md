# SECNet Claim Audit — Worked Example

**Paper:** arXiv:2412.20803v2 (ICML 2026) — "Scalable Event Cloud Network for Event-based Classification"  
**Audit source:** HTML full text from arxiv.org/html/2412.20803v2  
**v2 date:** 03 Jun 2026  

## How Claims Were Audited

Each claim was resolved to its exact table/figure location, extracted verbatim, then independently re-computed. Notes about scope/terminology were appended where the plain text of the claim could be misleading out of context.

---

### Claim 1: Spatial-FA "up to 20×" MAC reduction

| Check | Result |
|---|---|
| Source | Table 13 (Appendix J): SFA MMACs columns |
| Module-level ratio | SECNet SFA = 39.5–79 MMACs; ECNet (MLP) = 783–1566 MMACs → max ratio 802/39.5 = **20.3×** |
| Whole-model ratio | Total ECNet/SECNet GMAC ratios span **4.10×–8.21×** across the six datasets (DHP19: 0.904/0.160 = 5.65×) |
| Verdict | ✓ Supported at module level with scope note |
| **Pitfall learned** | "Up to N×" claims must be scoped: module-level vs system-level. Report both. |

### Claim 2: 10 datasets

| Check | Result |
|---|---|
| Source | Table 1, Appendix D |
| Object classification | N-MNIST, N-Caltech101, CIFAR10-DVS, N-CARS, ASL-DVS (5) |
| Action recognition | DVS128 Gesture, Daily DVS, UCF101-DVS, THU^E-ACT-50 (4) |
| Human pose estimation | DHP19 (1) |
| Verdict | ✓ 5+4+1 = 10 exactly |

### Claim 3: Averages 90.5% / 96.7%

| Check | Result |
|---|---|
| Source | Table 2 (object classif), Table 3 plus Table 5 (action recog) |
| Object avg computation | (0.997 + 0.947 + 0.757 + 0.824 + 0.9993) / 5 = **0.90486 → 90.486%** |
| Table 3 action mean | (0.989 + 0.9965 + 0.916) / 3 = **0.96717 → 96.717%** |
| Four-action mean | Add THU^E-ACT-50 = 0.9725 from Table 5: total / 4 = **0.9685 → 96.85%** |
| Verdict | ⚠️ Table-local 96.7% arithmetic is correct, but a supplied claim saying “across four action datasets” is not: the four-dataset mean is 96.85%. |

### Claim 4: UCF 91.6%, "+16% over prior SOTA"

| Check | Result |
|---|---|
| Source | Table 3, §4.4 text |
| SECNet UCF | 0.916 (91.6%) ✓ |
| Named comparator | VMST-Net = 0.787 (78.7%) |
| Stronger competitor in table | EventMamba = 0.903 (90.3%) |
| vs VMST-Net: absolute diff | +12.9 pp |
| vs VMST-Net: relative diff | (91.6−78.7)/78.7 = **+16.4%** |
| vs EventMamba: absolute diff | +1.3 pp |
| vs EventMamba: relative diff | +1.44% |
| Verdict | ✓ Supported relative to named VMST-Net baseline. Scope note: a stronger competitor (EventMamba) exists in same table with only +1.3 pp margin. |
| **Pitfall learned** | Always identify the actual best competitor in the table, not just the named baseline. Report both margins. |

### Claim 5: Ablation — all components indispensable

| Check | Result |
|---|---|
| Source | Table 8, §4.6.1 |
| Variants tested | w/o α, w/o EF-KNN, w/o SFA, w/o TFA, Input P, w/o P |
| Full model rank | #1 on all 4 metrics (DHP19 2D, DHP19 3D, N-CARS Acc, UCF Acc) |
| Biggest drop | w/o SFA (DHP19: 6.11→6.68, N-CARS: 0.947→0.929, UCF: 0.916→0.892) |
| Verdict | ✓ Full > every ablation, consistent with "indispensable" claim |

### Claim 6: Scalability 60.60 (SECNet) vs 54.39 (PointNet++) at 10240 events

| Check | Result |
|---|---|
| Source | Table 9 (N-Caltech101, 300ms sliding window) |
| 10240 events | SECNet = **60.60**, PointNet++ = **54.39**, TTPOINT = 45.61, SECNet+LSTM = 52.42 |
| Full trend | SECNet grows monotonically 46.29→50.36→52.24→56.57→60.04→60.60 |
| PointNet++ plateaus | 37.63→43.54→47.02→49.04→53.15→54.39 (slowing above 4096) |
| Verdict | ✓ Exact values match. SECNet scales with events; competitors plateau. |

---

## Summary

| # | Claim | Verdict | Nuance |
|---|-------|---------|--------|
| 1 | Spatial-FA up to 20× MAC reduction | ✓ | Module-level 20.3×; whole-model 4.10×–8.21× |
| 2 | 10 datasets | ✓ | 5+4+1 exactly |
| 3 | 90.5%/96.7% averages | ⚠️ | 90.486% across five object datasets; 96.717% across Table 3's three action datasets; 96.85% across all four |
| 4 | UCF 91.6%, +16% over SOTA | ✓ | Relative to VMST-Net; real margin vs EventMamba is +1.3 pp |
| 5 | All ablation components indispensable | ✓ | Full > all ablations on all metrics |
| 6 | 60.60 vs 54.39 at 10240 events | ✓ | Exact values, correct interpretation |
