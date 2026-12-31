---
name: acm-ieee-technical-writing
description: Assist research and writing for ACM and IEEE papers.
version: 0.1.0
author: FloorIsGround
metadata:
  hermes:
    tags: [Research, Writing, ACM, IEEE, Whitepapers]
---

# ACM-First Technical Research and Writing

This skill researches, plans, drafts, reviews, and prepares technical manuscripts, with ACM as the default venue family and IEEE as a supported alternative. It also treats technology white papers as a first-class deliverable; it does not invent evidence, citations, experimental results, or guarantee acceptance. It is portable and depends on standard research/file tools plus the target venue's current official instructions rather than a pinned local toolchain.

## When to Use

- "Help me research and write an ACM paper."
- "Turn this project into a technical paper."
- "Prepare this manuscript for an ACM or IEEE venue."
- "Write a white paper explaining a technology I developed."
- "Plan a literature review or survey paper."
- "Analyze, review, or reproduce the claims in this paper."
- "Check my paper for unsupported claims, citation gaps, or overstatement."
- "Convert these notes, experiments, or repositories into a defensible manuscript."

## Prerequisites

- Environment variables: none.
- Credentials: none unless named sources are private; obtain access before claiming they were reviewed.
- Required inputs: source material, intended audience, and known deadline or length constraints.
- For publication: obtain the exact venue's current Call for Papers and Instructions for Authors. Venue rules override this skill and publisher-wide defaults.
- For compiled output: use the venue-provided Word/LaTeX template and the project's documented build environment. Do not invent package-install commands or silently replace the official template.

## How to Run

1. Load this skill; when the deliverable is Word, also load a DOCX-editing skill/workflow before touching the template.
2. Gather every supplied directory, file, URL, and pasted note using file search/read, web extraction, and web search tools; use a browser tool when a source requires interaction.
3. Create the research ledger, claim ledger, outline, draft, references, and completion checklist as files; edit plain-text revisions directly. For `.docx`/`.dotx` files, follow an OOXML-safe editing workflow rather than treating them as plain text.
4. Invoke any venue-provided compiler, linter, Word macro, or third-party CLI through the shell where automation is possible; document manual Word validation steps when they require Microsoft Word.
5. For a substantial manuscript, delegate independent literature, technical, reproducibility, and adversarial reviews to subagents (when available), then verify every returned finding against the source yourself.

Canonical request:

```text
Use acm-ieee-technical-writing. Target: <ACM venue, IEEE venue, or white paper>.
Audience and purpose: <who and why>. Sources: <paths, URLs, notes>.
Constraints: <deadline, page limit, anonymity, required sections>.
Deliverables: <research notes, outline, draft, BibTeX, review, PDF>.
```

## Quick Reference

- Capabilities: file search/read/write/patch, web search/extract, browser navigation, shell execution, optional subagent delegation
- ACM LaTeX: https://authors.acm.org/proceedings/production-information/preparing-your-article-with-latex
- ACM Word: https://authors.acm.org/proceedings/production-information/preparing-your-article-with-microsoft-word
- ACM Word citations: https://authors.acm.org/proceedings/production-information/word-template-citations-and-references
- ACM Word submission template: https://authors.acm.org/binaries/content/assets/publications/taps/acm_submission_template.docx
- ACM templates: https://www.acm.org/publications/authors/submissions
- ACM reference format: https://www.acm.org/publications/authors/reference-formatting
- ACM CCS: https://dl.acm.org/ccs/ccs.cfm
- ACM TAPS: https://authors.acm.org/proceedings/production-information/taps-production-workflow
- ACM authorship policy: https://www.acm.org/publications/policies/new-acm-policy-on-authorship
- ACM authorship FAQ: https://www.acm.org/publications/policies/frequently-asked-questions
- IEEE conference structure: https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/structure-your-paper/
- IEEE templates: https://journals.ieeeauthorcenter.ieee.org/create-your-ieee-journal-article/authoring-tools-and-templates/tools-for-ieee-authors/ieee-article-templates/
- IEEE Template Selector: https://template-selector.ieee.org/

## Procedure

1. **Classify the deliverable before researching.**
   - Default to ACM only when the user has not selected a publisher or venue.
   - Distinguish empirical research paper, systems/design paper, review or survey, analysis, reproduction report, and technical white paper.
   - Record audience, purpose, target venue, review model, deadline, page/word limit, required sections, artifact expectations, and anonymity rules.
   - Do not force a white paper into a peer-reviewed-paper structure or present it as peer reviewed.

2. **Ingest all supplied material.**
   - Recursively inventory named directories with `search_files`; read relevant files with `read_file`.
   - Fetch every named URL with `web_extract`; use `browser_navigate` for dynamic or blocked pages.
   - Preserve pasted notes as source material without silently changing their meaning.
   - Create `research-notes/source-ledger.md` with: ID, title, author/owner, date, URL/path, source type, primary/secondary status, claims supported, and access date.
   - Mark inaccessible, partial, or secondary-only evidence explicitly. Never claim a source was checked when only a search snippet was seen.

3. **Frame the contribution and evidence burden.**
   - Write a one-sentence problem statement, one-sentence contribution, intended audience, and explicit non-claims.
   - Create `research-notes/claim-ledger.md` with: claim ID, exact wording, importance, evidence required, source/result, status, scope, and manuscript location.
   - Use statuses `SUPPORTED`, `REPORTED`, `INFERRED`, `PROPOSED`, `CONTRADICTED`, and `UNKNOWN`.
   - Treat novelty, superiority, efficiency, safety, scalability, and reproducibility as high-burden claims.

4. **Perform literature and prior-art research.**
   - Search several framings: topic, method, application, benchmark/dataset, competing approach, failure mode, and review/survey terminology.
   - Prefer papers, standards, official specifications, original repositories, datasets, and publisher pages over summaries.
   - Follow references and citing papers from the strongest anchors; deduplicate versions and retain stable DOI/arXiv/venue identifiers.
   - Read the full relevant passage before citing it. Record disagreement, negative evidence, and prior work that narrows the novelty claim.
   - Synthesize related work by approach, assumption, evidence, and gap; do not produce a citation-by-citation bibliography dump.

5. **Freeze the current venue rules.**
   - Save the venue's Call for Papers and author instructions in the ledger with access dates.
   - Record template source, review/final mode, page policy, bibliography treatment, anonymization, supplementary-material rules, artifact process, and required ethics statements.
   - If venue instructions conflict with a publisher-wide page, follow the venue and document the conflict.

6. **Apply ACM requirements by default.**
   - Use the current official `acmart` template without changing margins, columns, line spacing, or class definitions.
   - For the standard review version, official ACM guidance uses:

```latex
\documentclass[manuscript]{acmart}
\setcopyright{none}
```

   - For double-anonymous review, confirm venue rules; official ACM guidance gives `\documentclass[manuscript,anonymous,review]{acmart}` and requires removal of identifying author data, acknowledgments, and self-identifying discussion.
   - The majority of ACM conferences use `\documentclass[sigconf]{acmart}` for final production, but never switch until the venue or acceptance workflow requires it.
   - Use BibTeX with `\bibliographystyle{ACM-Reference-Format}` and `\bibliography{<file>}`. Numbered citations are the ACM default; SIGGRAPH and SIGPLAN use author-year, so verify the venue.
   - Select ACM CCS concepts from the official CCS tool. ACM requires CCS concepts and keywords for articles of three pages or more and makes them optional for one- or two-page articles.
   - Add meaningful `\Description{}` text for every figure/table requiring screen-reader description.
   - Put acknowledgments before references using the `acks` environment; place appendices after references.
   - After acceptance, follow the rights-form and TAPS workflow, remove review-only settings when directed, and inspect both generated PDF and HTML.
   - For LaTeX automation, preserve the official class and source tree, build with the compiler required by current ACM guidance or the venue, inspect the log for missing references/labels and overfull content, and visually inspect the resulting PDF before calling the manuscript complete.

   **ACM Word branch:**
   - Load the `docx` skill and start from ACM's official `acm_submission_template.docx`; do not generate a visually similar replacement document from scratch.
   - Keep the review manuscript single-column and use the template's semantic styles rather than manual font, spacing, heading, or caption formatting. Core ACM styles include `Title_document`, `Abstract`, `Head1`-`Head4`, `Para`, `ParaContinue`, `FigureCaption`, `TableCaption`, `CCSDescription`, and `Keyword`.
   - Preserve the template's OOXML styles, relationships, metadata, numbering, and embedded parts. When automating edits, use the `docx` skill's safe existing-document workflow; do not round-trip the final template through Markdown/Pandoc or a new-document generator because that can discard venue styles and macro relationships.
   - For review, include figures, citations, references, and substantive text. After acceptance, attach ACM's platform-appropriate primary article template in Microsoft Word, add alt text, cross-link figures/tables/citations/references with `Reference and Cross Linking` → `Cross-referencing` → `Float and Bibliography`, and run `ACM Templates` → `Manuscript Validation`.
   - Use citation option `1` for ACM's usual numbered style and option `2` only when the venue requires author-year, such as SIGGRAPH or SIGPLAN. Confirm successful links/hover text and correct every validation error before TAPS.
   - Insert CCS both visibly using the `CCSDescription` style and as CCS XML in the Word document metadata, as required by ACM's Word workflow.
   - Apply alt text to every figure and use Word's built-in table editor. Figure captions go below figures; table captions go above tables.
   - Render the edited `.docx` to PDF and inspect every page using the `docx` skill's verification workflow, but treat Microsoft Word's ACM macro validation and the final TAPS PDF/HTML review as authoritative production gates.

7. **Apply IEEE requirements when IEEE is selected.**
   - Download the exact publication and article-type template through the IEEE Template Selector; do not substitute a generic layout.
   - IEEE conference guidance calls for a specific, concise, descriptive title and advises avoiding unnecessary words such as "new" or "novel."
   - Keep the abstract to one self-contained paragraph of at most 250 words unless the venue says otherwise; include conclusions, implications, uniqueness, and 3-5 keywords, with no footnotes, references, equations, or undefined abbreviations.
   - End the introduction with the exact question or hypothesis and state the motivation and contribution.
   - Describe methods in enough detail for replication. Interpret results, acknowledge limitations, and avoid exaggerating their importance.
   - Cite only references that directly support the work. Add funding and human/animal research statements when applicable.
   - If the IEEE Template Selector returns a Word template, load the `docx` skill, edit that exact template in place, preserve its styles/section layout/relationships, render and inspect the result, and follow any publication-provided validation instructions. Do not copy ACM styles or macros into an IEEE document.

8. **Choose a structure matched to the document.**
   - Research/system paper: title, abstract, introduction, related work, method/system, experimental setup, results, discussion/limitations, conclusion, acknowledgments, references, appendices.
   - Review/survey: scope and research questions, search/selection method, taxonomy, comparative synthesis, quality limits, gaps, conclusion.
   - Analysis/reproduction: target claims and source version, protocol reconstruction, deviations, environment, results with uncertainty, claim verdicts, reproducibility gaps, limitations.
   - Technology white paper: title, executive summary, audience/problem, technology overview, architecture, operation, implementation status, evidence or demonstrations, alternatives/tradeoffs, security and limitations, deployment path, roadmap, references.
   - A white paper must distinguish implemented, measured, simulated, planned, and hypothetical capabilities. Do not use academic styling to imply independent validation.

9. **Design evidence before drafting prose.**
   - Define hypotheses, baselines, controls, ablations, datasets, splits, preprocessing, metrics, uncertainty, seed policy, stopping rules, and exclusion criteria.
   - Preserve software versions, hardware, configuration, commands, runtime scope, and deviations in `research-notes/reproducibility-manifest.md`.
   - Keep asymptotic analysis, operation counts, accelerator cycles, wall-clock latency, and end-to-end performance separate.
   - Report negative results and threats to validity when they change the interpretation.

10. **Draft in evidence-first order.**
    - Build the claim/evidence outline and key tables or figures first.
    - Draft methods/system and results before introduction, related work synthesis, conclusion, abstract, and title.
    - Give each substantive paragraph a claim, evidence, and explanation of why the evidence supports the claim.
    - Use precise scope words: measured, observed, reported, estimated, simulated, proposed, or expected.
    - Keep implementation description separate from empirical validation and future work.

11. **Maintain citation and provenance integrity.**
    - Map every externally checkable factual statement to a verified source or clearly label it as the authors' result or interpretation.
    - Confirm title, author list, venue, year, pages, DOI/URL, and quoted passage from the primary record before adding a reference.
    - Never generate plausible-looking citations, cite search snippets, or use a citation that only supports an adjacent claim.
    - For white papers, separate vendor claims from independently observed evidence and identify conflicts of interest.

12. **Follow current AI-authorship rules.**
    - Re-check the target venue's policy at each project start.
    - ACM's policy updated May 14, 2026 requires detailed Methods disclosure when AI materially participates in research activities or creates artifacts relevant to the conclusions.
    - ACM does not require disclosure when AI only assists manuscript writing, but human authors remain accountable for all content and AI tools cannot be authors.
    - Independently verify every AI-assisted citation, quotation, number, equation, and claim.

13. **Run independent review passes.**
    - Technical: correctness, terminology, equations, algorithms, and architecture.
    - Evidence: claim-ledger coverage, source quality, numerical consistency, and counterevidence.
    - Reproducibility: environment, data, seeds, parameters, baselines, artifacts, and instructions.
    - Adversarial: strongest alternative explanation, novelty challenge, scope inflation, missing comparator, stale source, and misleading visual.
    - Venue: page limit, anonymity, sections, references, accessibility, rights, ethics, and artifact requirements.
    - Prose: coherence, redundancy, undefined acronyms, unsupported adjectives, and AI-sounding filler.
    - Verify all delegated findings yourself before revising.

14. **Produce a reviewable artifact set.**
    - `research-notes/source-ledger.md`
    - `research-notes/claim-ledger.md`
    - `research-notes/reproducibility-manifest.md` when empirical or analytical
    - `outline.md`
    - `manuscript.tex` or the venue-provided Word document
    - `references.bib` when using LaTeX
    - `submission-checklist.md`
    - Preserve figures, tables, data, and code in documented subdirectories when supplied.

## Editable Seminar Drafts and Page-Count Verification

- Preserve an existing scaffold and create or finish a clearly separated editable draft directory; inspect for an existing expanded draft before generating a competing copy.
- When only a page minimum is supplied, state the counting assumption and conservatively target the minimum before references in the existing layout. Do not pad with covers, spacing overrides, oversized fonts, or forced section page breaks. Unknown rubric details remain author decisions, not verified compliance.
- Compile the actual LaTeX with latexmk and count PDF pages programmatically. Put a labeled main-text boundary before a separate bibliography page so reference exclusion is checkable; recognize both uppercase and title-case References headings in PDF extraction.
- For code-grounded papers, distinguish recovered snapshots, invoked orchestration paths, implementation, historical specifications, and proposed controls. Record source hashes and inspect payloads/parsers rather than upgrading prompt-only instructions to constrained decoding.
- Define failure-aware metric denominators from planned eligible jobs, not only surviving result rows. Separate positive-class micro precision/recall/F1 from accuracy dominated by negative decisions.
- Deliver the PDF, section-based source, bibliography, editing guide, evidence ledgers, and an honestly scoped checklist. Test a source archive by extracting it into a clean temporary directory and rebuilding.
- A complete working draft may still await empirical results, course-policy approval, or venue checks. Do not label these missing gates as passed, and do not count timed-out delegated reviews as independent approval.
- For a user-requested seminar cover based on a DOCX, render the supplied template first. Keep cover-only typography in a separate LaTeX include, restore manuscript geometry afterward, suppress cover headers/page numbers, and restart body numbering without duplicate hyperref page anchors. Exclude the cover from page-minimum checks.
- When adding a cover to author-edited sections, snapshot sources first and restrict repairs to compilation blockers. Verify preservation by comparing the covered PDF's body pages against a fresh isolated build of the same corrected manuscript without the cover; compare extracted text and rendered pixels. Report any syntax repair separately from prose editing.

## Collaborative Section Review

- When the author requests collaborative review, discuss one section at a time and agree on the purpose of changes before drafting. Short sections do not automatically need expansion, implementation detail, or stronger conceptual qualifications.
- For the deterministic-classification thesis, retain prompt construction as an abstract contract variable unless the author requests deeper treatment. Distinguish fixed-configuration repeatability from changed-configuration sensitivity and agreement with human coding.
- Keep proposed revisions separate from the active manuscript until the author approves integration. When exporting the existing section for review, preserve its wording and identify any formatting conversion or typo correction explicitly.
- Treat preliminary follow-up research as author-reported and unresolved until its artifacts and protocol are verified. Do not turn a suspected retrieval-related increase in false positives into established causation or evidence of inference nondeterminism.

## Pitfalls

- Formatting a paper before establishing its contribution and evidence.
- Treating publisher-wide guidance as stronger than the target venue's current rules.
- Confusing ACM's one-column review form with its final production layout.
- Leaking identity through acknowledgments, repository URLs, metadata, self-citations, or artifact links during anonymous review.
- Calling a literature search systematic without a recorded query, date, source, and inclusion/exclusion process.
- Using page-count pressure to omit reference metadata or necessary limitations.
- Converting correlation, simulation, module-level gains, or a single benchmark into a general causal or system-level claim.
- Trusting AI-generated citations, equations, summaries, or policy recollections without checking primary sources.
- Presenting a company-authored white paper as independent validation or a product roadmap as measured capability.
- Modifying publisher templates, using unapproved ACM packages, or adding custom commands that fail TAPS validation.
- Omitting figure descriptions, funding, ethics statements, conflicts, negative results, or known limitations.
- Polishing prose until uncertainty, provenance, or the boundary between evidence and proposal disappears.

## Verification

Use `read_file` on `submission-checklist.md`: the skill worked only when one consolidated gate records `PASS` for venue instructions and template, claim-to-evidence coverage, citation verification, format/build output, anonymity or `N/A`, ethics/disclosure, accessibility, artifact/reproduction status or `N/A`, and zero unresolved `TODO`, `TBD`, `CITATION NEEDED`, or `UNVERIFIED` markers.
