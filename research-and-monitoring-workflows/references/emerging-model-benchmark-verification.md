# Emerging-Model Benchmark Verification

Use this protocol when a newly launched or rumored model has sparse, fast-changing benchmark coverage.

## Goal

Answer whether a model has been evaluated for a **specific capability domain** without mistaking adjacent benchmarks, launch claims, or copied screenshots for evidence.

## Protocol

1. **Confirm identity and release state**
   - Prefer the developer's model page, API docs, model card, or official repository.
   - Record the exact model/checkpoint ID; distinguish stealth aliases, previews, and production endpoints.

2. **Inventory published scores by domain**
   - Separate results into categories such as agentic, coding, reasoning, multimodal, safety, and the requested specialist domain.
   - Treat a general coding, SWE, terminal-use, or browsing score as evidence only for that named category—not as a proxy for cybersecurity, biology, finance, or another specialist domain.

3. **Use an evidence ladder**
   - **Verified:** official result with benchmark name, score, model ID, and enough harness/setup detail to interpret it.
   - **Reported:** official score but incomplete setup or reproducibility information.
   - **Provisional:** screenshot, repost, tracker entry, anonymous arena result, or secondary article lacking an original source.
   - **Absent:** no row on the benchmark owner's live leaderboard and no primary-source report found.

4. **Check dedicated benchmark owners directly**
   - Search engines can lag launch-day updates. Open the live leaderboard or repository for each relevant benchmark and inspect the current model rows.
   - For cybersecurity, useful surfaces include Cybench, BountyBench, CyberSecEval publications/model cards, CyberGym, InterCode/NYU CTF evaluations, and CTF-style capability reports.
   - Check more than one benchmark family because cyber performance spans knowledge, tool use, vulnerability discovery, exploitation, patching, and end-to-end CTF completion.

5. **Search exact-name variants**
   - Query the exact product name, API model ID, hyphenated form, developer name, suspected stealth alias, and combinations with benchmark names.
   - Also search terms such as `CTF`, `vulnerability`, `exploit`, `patch`, and `cybersecurity`.

6. **State the negative finding carefully**
   - Say: “I found no credible public result as of [timestamp]” rather than claiming no evaluation exists anywhere.
   - Name the specific sources checked and explain that launch-day indexes and private evaluations may lag.

## Reporting Template

- **Bottom line:** Whether credible domain-specific results are public.
- **What exists:** Verified/reported/provisional scores, grouped by their actual domains.
- **What does not qualify:** Adjacent benchmarks that should not be used as proxies.
- **Dedicated checks:** Benchmark owner pages inspected and whether the model appears.
- **Uncertainty:** Timestamp and limits of public-source discovery.
- **Watch next:** The most likely benchmark owners or system cards to publish first.

## Pitfalls

- Do not call a software-engineering benchmark a cybersecurity benchmark merely because it uses repositories, terminals, or bug fixing.
- Do not promote an anonymous arena battle or copied social-media chart into a benchmark result.
- Do not infer specialist competence from an overall intelligence ranking.
- Do not use search-result snippets alone when a live leaderboard is accessible.
- Do not turn “not indexed yet” into a timeless negative claim; timestamp the conclusion.
