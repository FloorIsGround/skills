# OpenAI Privacy Filter: custom-label dataset and fine-tuning workflow

Use this reference when adapting `openai/privacy-filter` (`opf`) to organization-specific span labels.

## Upstream dataset contract

For fine-tuning, prefer one JSON object per line in the `label` form:

```json
{"text":"Acme hosts portal.acme.internal.","label":[{"category":"company_reference","start":0,"end":4},{"category":"company_reference","start":11,"end":31}],"info":{"id":"train-001"}}
```

Offsets are zero-based Python Unicode code-point offsets with exclusive `end`. Preserve the exact serialized text; do not normalize NFC/NFD unless every span boundary is translated and revalidated. Reject empty text, unknown categories, invalid bounds, zero-length spans, and overlaps. The upstream preprocessing greedily drops overlapping entities, so annotation tooling should prevent or explicitly resolve them.

Custom label space:

```json
{
  "category_version": "company_privacy_v1",
  "span_class_names": ["O", "company_reference"]
}
```

`O` must be first. Keep spelling identical across label space and all splits.

## Checkpoint behavior

Normal `opf` inference resolves a checkpoint in this order:

1. Explicit `--checkpoint`
2. `OPF_CHECKPOINT`
3. a configurable local model cache, downloading `openai/privacy-filter` from Hugging Face if absent

The example fine-tuning harness is different: it requires `--checkpoint` and checks that the directory already exists before invoking `opf`, so it cannot trigger the automatic download. If inference already downloaded the model, pass:

```bash
--checkpoint "/path/to/existing/checkpoint"
```

## Demo harness versus real training

OpenAI's custom-label demo defaults (`40` epochs, batch `1`, learning rate `2e-4`) are deliberately aggressive because the toy split has one example. Upstream `opf train` defaults are much more conservative (`1` epoch, batch `4`, learning rate `1e-5`, weight decay `0.01`). For a real initial experiment, prefer an explicit persistent run:

```bash
./examples/scripts/finetuning/finetune_custom_label_demo.sh \
  --checkpoint "/path/to/existing/checkpoint" \
  --device cuda \
  --epochs 5 \
  --batch-size 1 \
  --learning-rate 2e-5 \
  --label-space-json /path/to/label_space.json \
  --workdir "$PWD/runs/company-v1" \
  --output-checkpoint-dir "$PWD/checkpoints/company-v1" \
  --min-post-typed-f1 0 \
  --min-untyped-delta -1
```

Use relaxed gates only for the first diagnostic run; set policy-specific acceptance thresholds after inspecting held-out metrics. Never use `--reuse-artifacts` when data or training settings changed because it skips baseline, training, and post-evaluation.

Current upstream training loads the model as FP32, passes all model parameters to AdamW, and exposes no LoRA/mixed-precision option in this harness. GPU inference success does not prove training will fit. Start at batch size 1; an OOM may require a larger GPU or CPU because optimizer/model state sets a floor that batch reduction cannot remove.

## Reading the report

- **Precision:** among predicted spans/tokens, fraction correct.
- **Recall:** among expected spans/tokens, fraction detected.
- **F1:** harmonic mean of precision and recall.
- **Token metrics:** partial boundary matches can receive credit.
- **Span metrics:** require coherent complete entities and are generally more operational for redaction.

Perfect precision plus low recall means the model is conservative, not necessarily confused. Cross-label confusion would create false positives for the wrong category and lower that category's precision. Always inspect support counts: with only three test spans, recall can only move through 0%, 33%, 67%, and 100%.

The demo's `--min-post-typed-f1` gate checks only the first non-`O` custom label, even though the table prints all categories. A successful exit therefore does not prove every custom label passed. Review each category or extend the harness with per-label gates.

## Ontology design for redaction

Match label granularity to downstream behavior. If company names, aliases, domains, URLs, and IPs all receive identical redaction, a single `company_reference` category is usually more data-efficient than `company_name`, `company_domain`, and `company_ip`. Separate labels only when downstream replacement, auditing, thresholds, or policy differs by subtype.

Never nest a company-name span inside its domain span. For `portal.acme.internal`, label the full hostname once; do not also label the substring `acme`. Multiple separate, non-overlapping references in one record may share the unified category.

For known organization identifiers, use a hybrid privacy pipeline:

1. Deterministic exact matching for canonical aliases, domain suffixes, parsed URL hosts, and IP/CIDR membership.
2. Fine-tuned Privacy Filter for contextual, ambiguous, fuzzy, and unusual variants.

This provides stronger recall than asking a small model to guarantee known exact values alone.

## Dataset roles and leakage control

- **Train:** broad and instructive; positives, negatives, mixed records, long-tail formats, and synthetic augmentation.
- **Validation:** stable and representative; use for epochs, learning rate, dataset revisions, and checkpoint selection.
- **Test:** locked final measurement; once failures are used to guide changes, promote it to development/validation and create a fresh test set.

Split by groups rather than random rows. Keep the same source document, customer/company, root domain, IP subnet/session, incident, and synthetic template family in one split. For a company-specific model, the canonical identity may appear in every split, but contexts, document templates, formatting, and surrounding language must differ.

Include in every evaluation split:

- Positive records for every category
- Negative-only records (`"label": []`) to measure false positives
- Mixed sensitive and benign lookalikes
- Multi-entity records
- Hard boundary and punctuation cases

Augment train only. Validation/test should be independently authored or production-like and manually reviewed.

## Debugging a zero-score category

Check in this order:

1. Confirm the category has nonzero support in train, validation, and test.
2. Confirm exact label spelling and valid offsets.
3. Search for target references that appear unlabeled elsewhere; unannotated spans teach `O` and create contradictory supervision.
4. Freeze boundary policy for legal suffixes, possessives, ports, URL paths, email/domain overlap, and punctuation.
5. Inspect predictions to distinguish no detection, partial boundaries, and wrong-category output.
6. Add diverse positive contexts and hard negatives rather than repeating one template.
7. Simplify the ontology when all subtypes receive the same action.
8. Only then adjust epochs or learning rate; more epochs do not repair contradictory or narrow data.

## Verification checklist

- [ ] Base checkpoint path exists before running the demo script.
- [ ] Train/validation/test are disjoint by source and template family.
- [ ] Every label has meaningful support in all evaluation splits.
- [ ] Negative-only and hard-negative records are present.
- [ ] No overlapping spans; every `text[start:end]` is manually spot-checked.
- [ ] Output directory and workdir are persistent, not accidental `/tmp` artifacts.
- [ ] Per-category span precision, recall, F1, and support counts are reviewed.
- [ ] Exact known identifiers also have deterministic protection where required.
