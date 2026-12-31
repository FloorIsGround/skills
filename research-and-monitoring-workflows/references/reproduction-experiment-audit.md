# Reproduction Experiment Audit Methodology

## When to Use

When you need to audit a paper's claims for reproducibility — classify each claim as paper-auditable vs. experiment-requiring, design a scaled experiment that tests the mechanism rather than fabricating full-paper accuracy, and produce costed hardware/runtime estimates for the proposed experiments.

## Discovery Protocol

### 1. Extract All Stated Claims

From the full paper text (abstract, introduction, conclusions, observation paragraphs in experiments sections), enumerate every quantitative claim:

- **Abstract claims**: Usually 2-4 broad claims (e.g., "outperforms strong baselines", "achieves more effective context utilization")
- **Obs. N.M paragraphs**: In many ML papers, each experimental observation is labeled (e.g., "Obs. 1.1", "Obs. 2.2"). These are the canonical claims.
- **Figures and tables**: Check every figure caption and table header for quantitative comparisons.

For each claim, record:
- **Canonical phrasing** (exact quote from paper)
- **Source location** (section, table/figure number, Obs. ID)
- **Reported numbers** (the exact values claimed)
- **Supporting evidence** (which table/figure shows the data)

### 2. Classify Claims into Two Buckets

| Class | Definition | Examples |
|-------|-----------|---------|
| **Paper-auditable** | Can be verified from the paper text alone — arithmetic, statistics, internal consistency | C1: "74.6% average accuracy" → sum the sub-scores and divide; C6: "p < 0.01" → compute t from mean/std/n |
| **Experiment-required** | Requires running the model — either inference on a checkpoint or full training | C4: "8 visual tokens ≈ 64 text tokens" → need to run model at B=8; C5: "three-objective ablation" → need to train ablated variants |

**Auditable claims get verified first.** This establishes a baseline of "what the paper itself proves" before spending GPU time.

### 3. Paper-Auditable Check: Arithmetic Verification

For each aggregate number in a table:

**3a. Average accuracy**
```python
cross_dataset_avg = (ds1 + ds2 + ds3 + ds4) / 4
# Compare against reported average
```

**3b. Relative drops**
```python
drop = (full_budget - tight_budget) / full_budget * 100
# Compare against reported % in parentheses
```

**3c. Rounding tolerance**
When exact numbers disagree (e.g., computed 53.4% vs reported 53.3%), determine if the discrepancy is within bounds:
```python
# Given reported std s1, s2, the true drop range is:
best_case = ((m1 + s1) - (m2 - s2)) / (m1 + s1)
worst_case = ((m1 - s1) - (m2 + s2)) / (m1 - s1)
check = worst_case <= reported <= best_case
```

This handles rounding-induced discrepancies when cross-checking derived metrics.

### 4. Paper-Auditable Check: Statistical Significance Reconstruction

When the paper reports p-values with summary statistics (mean, std, n):

**4a. Compute t-statistic**
```python
# Two-sample independent t-test (Welch's approximation)
import math
n1, n2 = 3, 3  # Typically 3 runs
m1, m2 = 74.6, 67.8
s1, s2 = 0.4, 0.9
pooled_se = math.sqrt(s1**2/n1 + s2**2/n2)
t = (m1 - m2) / pooled_se
# df via Welch-Satterthwaite
nu = (s1**2/n1 + s2**2/n2)**2 / ((s1**2/n1)**2/(n1-1) + (s2**2/n2)**2/(n2-1))
```

**4b. Check if t exceeds critical value**
For df=4, two-tailed α=0.01: critical t = 4.604.
For df=4, two-tailed α=0.05: critical t = 2.776.

**4c. Compute effect size (Cohen's d)**
```python
# Pooled standard deviation
pooled_sd = math.sqrt((s1**2 + s2**2) / 2)  # equal n
d = (m1 - m2) / pooled_sd
# d > 0.8 = large effect
```

**4d. Sanity check**
If d > 5 (extremely large effect), the p-value is almost certainly real regardless of normality assumptions. If d < 0.5 (small effect) with n=3, the t-test is unreliable — flag this as a methodological weakness.

### 5. Experiment Design: Scaled Reproductions

For experiment-required claims, design a **scaled experiment that tests the mechanism** rather than reproducing full-paper accuracy:

**5a. Identify the active ingredient**
What is the paper claiming causes the effect? (e.g., "layout-guided allocation of memory budgets" vs "the visual modality alone")

**5b. Design the minimal experiment that tests this**
- Use the smallest model in the paper's family
- Use a subset of the training data (e.g., 1K instead of 90K) for training experiments
- Use a subset of evaluation samples (e.g., 128 instead of full dev set)
- Test only 1-2 budgets instead of all 4
- Shorten context lengths (e.g., 5K instead of 30K)

**5c. Success criteria: relative ordering not absolute match**
For training variants, success is that ablated variants degrade in the **same order** as the paper, not that they achieve the same absolute accuracy:
```
Full > w/o TaugM > w/o Tstd > No RL   ← success if this ranking holds
```

### 6. Statistical Testing Design

**6a. Null and alternative hypotheses**
- **H0**: Treatment ≤ Baseline (or no difference)
- **H1**: Treatment > Baseline

**6b. Power analysis**
```python
# Required sample size for two-sample t-test
# Let α = 0.05, β = 0.80 (power 80%), minimum detectable effect Δ = 5pp
# σ ≈ 5% (typical for QA tasks)
import math
n_per_group = 2 * (1.96 + 0.84)**2 * (σ/Δ)**2  # ≈ 63 per group
```
Use n ≥ 128 per condition to be safe (matches paper convention).

**6c. Test protocol**
- **Primary test**: Independent two-sample t-test (Welch's approximation)
- **Fallback** (if normality violated): Mann-Whitney U
- **Report**: mean₁ ± s₁, mean₂ ± s₂, Δ, p-value, Cohen's d, 95% CI for Δ
- **Seeds**: Run each condition with 3 random seeds, report mean ± std

### 7. GPU Cost Estimation

**7a. Inference (no training)**

| Model size | GPU | Samples | Cost |
|-----------|-----|---------|------|
| 7B VLM (image + text) | 1× T4 ($0.40/h) | 384 (128×3 seeds) | ~$1.60 (4h) |
| 7B VLM (image + text) | 1× L4 ($0.80/h) | 384 | ~$1.60 (2h) |
| 7B text-only LLM | 1× T4 ($0.40/h) | 384 | ~$0.80 (2h) |

**7b. Toy RL training (scaled)**

| Scenario | GPU | Time/run | Runs | Cost |
|----------|-----|---------|------|------|
| 7B, 1K samples, 5K ctx, 100 steps | 1× A10G ($1.00/h) | ~6h | 4 | $24 |
| 7B, 1K samples, 5K ctx, 100 steps | 1× L40S ($1.80/h) | ~3h | 4 | $22 |
| 7B, 1K samples, 5K ctx, 100 steps | 1× A100-40G ($2.50/h) | ~2h | 4 | $20 |
| 7B, 1K samples, 5K ctx, 200 steps | 1× A100-40G ($2.50/h) | ~4h | 4 | $40 |

**7c. Full reproduction (paper baseline)**

| Scenario | GPU | Time | Cost |
|----------|-----|------|------|
| 7B, 90K samples, 30K ctx, 1000 steps | 32× H800 ($12/h) | ~7 days | $67,000+ |

**Rule of thumb:** Scale training by (data_ratio × step_ratio × GPU_ratio). Toy experiments cost ~0.03% of full reproduction.

### 8. Labels and Integrity Safeguards

**Always label experiment results with their scope:**
- `⚠️ PARTIAL` — tested on one dataset/context length only
- `⚠️ TOY/TEST — Relative Ordering Only` — scaled training, absolute values not comparable
- `✅ CONSISTENT WITH PAPER` — paper-auditable and confirmed

**Never:**
1. Substitute fabricated output for actual model results
2. Report p-values without also reporting effect sizes and confidence intervals
3. Only report favorable budgets/datasets — pre-register which ones you'll test
4. Claim full reproduction when running a scaled-down experiment

**Always:**
1. Pre-register the analysis plan (α, test type, direction) before seeing results
2. Report all conditions tested, not just the ones that worked
3. Note environmental differences (your GPU hours vs paper GPU hours, shorter context, smaller training set)
