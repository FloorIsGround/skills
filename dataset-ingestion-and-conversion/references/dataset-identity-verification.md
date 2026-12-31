# Verifying a dataset copy against its canonical release

## Why this exists

A repository name, an uploader's surname, and an author's association with a paper are all consistent
with a copy being canonical without establishing it. Verification is cheap, and it catches both
"this is a different dataset" and "this is the same dataset under a different label encoding".

## Recipe

1. Find the canonical release from the paper's own project page or the ACL/arXiv record. Prefer the
   project page over any mirror: it states the file names and column meanings.
2. Resolve the official record and file inventory before fetching. Check access restrictions, exact release/revision, names, sizes, hashes and licence; choose the smallest useful logs and dictionary rather than the whole corpus. Fetch the selected canonical archive only from its official file metadata and read its README. Treat actual member headers as schema evidence; acquisition application source is not a substitute for the recorded archive.
3. Read the candidate copy's files and compare, in this order:
   - **row counts** per split. A split-name difference is normal (canonical `dev` vs copy
     `validation`); match on role, not on filename.
   - **text equality in order** for the fields that carry the example (premise, hypothesis). Compare
     whitespace-normalised, and compare in order: identical order makes a row index usable as a
     surrogate identity when the copy has no id column.
   - **exact equality for the numeric target**, to a tight tolerance such as 1e-9.
   - **the categorical column**, assessed separately. Build the full mapping
     `canonical label -> candidate label` and count each pair.
4. Interpret the categorical mapping:
   - a **bijection** means the same data under a relabelling, so the copy is verified and the converter
     must apply the mapping explicitly;
   - anything else means the labels disagree non-systematically, which is a data difference, not a
     convention, and the copy is not verified.
5. Record the verdict with its evidence in the provenance manifest, including the mapping itself.

Downloading for verification is not ingestion. Verify to a scratch directory; nothing enters the
corpus until licensing is reviewed.

## Bounded archive and derived-input identity

1. For a Hub source, resolve the full immutable repository revision through official metadata, list the exact containing directory, and record the selected relative path, byte size and LFS SHA256. Use the official record's returned file links for archive hosts; never guess a download URL after an access restriction.
2. Decide explicitly between a complete bounded download and server-supported range inspection. Compare whole-archive SHA256 only after receiving all advertised bytes; partial/range bytes can establish member/schema evidence, not a whole-archive checksum.
3. Before extraction, inspect ZIP names, duplicates, traversal/absolute paths, symlinks, encryption, entry count and expanded-size budget. Verify CRCs with bounded streaming and extract only an allowlist of needed data/metadata; do not execute bundled acquisition/analysis code or extract unrelated image payloads.
4. Record archive/member byte sizes, SHA256, CRC, literal headers and representative rows. Compute row/field counts, exact timestamp ranges/monotonicity/gaps, finite-value and quaternion-norm statistics in code, and preserve the source dictionary/licence/citation at the same immutable release.
5. Keep lexical byte identity distinct from semantic parsed equality. Preserve originals read-only and keep normalized data and injected variants separate. For exact CSV fixtures in Git, use `-text`; when raw CRLF must pass whitespace checks, an attribute such as `fixtures/*.csv -text whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol` recognizes the intentional carriage return without changing data. Confirm committed blob hashes with `git show HEAD:path/to/fixture.csv | sha256sum`.
6. Admit a derived file only after hashing its actual bytes and finding one reviewed receipt matching current SHA, source variant, canonical same-variant parent SHA, derivation policy/version and status. Reject unregistered, ambiguous or mismatched receipts before creating outputs; test wrong canonical variant, unrelated content hashes, and derived parent/hash/policy mismatches.
7. Give deterministic injected fixtures their own content hashes and separate edit-fact sidecars identifying source row, edited field, operation/magnitude, deterministic index/seed and original parent hash. Labels reach the evaluator only, never the importer or replay. Retain the source numeric coefficients; any normalization used for diagnostic math must be disclosed independently.

## NLI label conventions (the worked case)

The same three integers mean different things in different releases of the same dataset:

| convention | 0 | 1 | 2 |
|---|---|---|---|
| original SNLI / canonical u-SNLI CSV | contradiction | neutral | entailment |
| HuggingFace `stanfordnlp/snli` | entailment | neutral | contradiction |

The HuggingFace mapping is stated in the dataset's own feature spec
(`ClassLabel(names=["entailment", "neutral", "contradiction"])`) - read it, do not infer it.

The two differ by swapping the outer classes, so **neutral is identical in both** and a pass-through
mislabels exactly two of three classes. That is why the mistake survives review: the integers remain
valid, and a spot check that happens to land on a neutral row looks correct.

Under those label definitions the mapping is `{0->2, 1->1, 2->0}`. Verify it on matched rows in each split before applying it.

## Identity from content

Content-hash the identity fields rather than trusting an id column:

- pair identity: hash of (premise, hypothesis)
- group-of-hypotheses identity: hash of the premise alone

Whitespace-normalise before hashing, so incidental spacing does not change an identity. A content hash
is stable across datasets, converters and runs, and independent of row order - which is what lets two
datasets share a group and therefore a split assignment.

A platform id is not an identity. An MTurk worker id, for example, identifies the annotator or the
assignment, not the example, and its own README may say it is not useful downstream.

## Provenance record shape

Record per dataset, before ingestion:

```
source_dataset, huggingface_id / canonical_source, repository
revision                      exact commit sha of the reviewed copy
license                       as declared
upstream_license              what the data derives from, where applicable
upstream_sources              the declared source datasets
size                          per split, with the reviewed counts
conversion_version            e.g. snli-v1
status                        REVIEWED / REVIEWED_WITH_BLOCKER / HELD / BLOCKED
identity_verification         recipe used, artifact path, verdict, evidence, relabelling
blockers                      what must be resolved first, or empty
```

Also record the resolution of the target semantics and what the target must NOT be described as, so a
later session does not relabel it in a metric.

## Cross-dataset overlap

When one dataset is a subset or relabelling of another:

- both records may be kept, because categorical and probabilistic supervision are different tasks;
- they must share one group id and therefore one split assignment;
- mixture sampling must select whole groups, or a shared example straddles rungs;
- effective diversity must report records beside unique group counts, because the second dataset adds
  supervision variety, not an equivalent amount of independent data.

Write the guard as a test: a record from each dataset for the same underlying example must receive the
same group id and must land in the same split.
