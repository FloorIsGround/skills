#!/usr/bin/env python3
"""
Back-compute homoscedastic baselines from claimed relative improvements.

Given a table where methods report RMSE (or similar) and a claimed Δ% improvement
"over homoscedastic counterpart", this script reconstructs the implied baseline:
    implied_baseline = reported_value / (1 + Δ%/100)

Then checks self-consistency: all methods sharing the same baseline should give
similar implied values. Large deviations flag a different baseline was used.

Usage:
    python backcompute-baselines.py

Edit the TABLE_DATA dict below for your paper's values.
"""

import math

# ── Replace with your extracted table data ──
TABLE_DATA = {
    "Energy": {
        "EM":           (1.89, -32.07),
        "MacKay":       (1.97, -29.70),
        "ℓ2-IRLS":      (1.89, -31.89),
        "ℓ1-IRLS":      (2.48, -25.46),
        "Grad (Primal)":(2.28, -18.52),
        "Grad (Dual)":  (2.28, -18.42),
    },
    "Carbon": {
        "EM":           (0.015, -69.91),
        "MacKay":       (0.016, -67.93),
        "ℓ2-IRLS":      (0.014, -70.34),
        "ℓ1-IRLS":      (0.020, -71.53),
        "Grad (Primal)":(0.013, -72.62),
        "Grad (Dual)":  (0.013, -72.63),
    },
    "Protein": {
        "EM":           (525.8, -44.95),
        "MacKay":       (520.6, -45.12),
        "ℓ2-IRLS":      (524.0, -44.91),
        "ℓ1-IRLS":      (601.6, -60.88),
        "Grad (Primal)":(565.1, -40.81),
        "Grad (Dual)":  (565.5, -40.75),
    },
}

print("=" * 85)
print("BACK-COMPUTED HOMOSCEDASTIC BASELINES FROM CLAIMED REDUCTIONS")
print("=" * 85)

for dataset, methods in TABLE_DATA.items():
    print(f"\n── {dataset} ─{'─'*60}")
    baselines = {}

    for method, (hetero, delta_pct) in methods.items():
        implied = hetero / (1 + delta_pct / 100)
        baselines[method] = implied
        print(f"  {method:20s}  hetero={hetero:>8.3f}  Δ={delta_pct:>+7.2f}%  →  implied homo={implied:.4f}")

    # Self-consistency: compare each method to the EM baseline (usually the reference)
    ref_method = next(iter(methods))  # first method (typically EM)
    ref_val = baselines[ref_method]
    print(f"\n  Self-consistency vs {ref_method} ({ref_val:.4f}):")
    cluster_vals = []
    for method, implied in baselines.items():
        deviation = (implied - ref_val) / ref_val * 100
        cluster_vals.append(implied)
        flag = ""
        if abs(deviation) > 10:
            flag = " ⚠️  DEVIATES >10%"
        print(f"    {method:20s}  {implied:.4f}  ({deviation:+.2f}%){flag}")

    mean_val = sum(cluster_vals) / len(cluster_vals)
    if len(cluster_vals) > 1:
        std_val = math.sqrt(
            sum((v - mean_val) ** 2 for v in cluster_vals) / (len(cluster_vals) - 1)
        )
    else:
        std_val = 0.0
    print(f"\n  Cluster mean ± std: {mean_val:.4f} ± {std_val:.4f}")

print("\n\nWhat to look for:")
print("  - Most methods should cluster within ~5% of each other.")
print("  - A method deviating >10% likely uses a different homoscedastic baseline.")
print("  - ℓ1-IRLS often deviates because its optimization procedure differs.")
