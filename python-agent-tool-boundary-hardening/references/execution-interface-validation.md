# Execution interface validation

Use when replacing model-facing execution tools, introducing automatic attachment
paths, or adding temporary filesystem persistence. These are design and acceptance
checks, not a claim that any particular runner already implements the behavior.

## 1. Capture the real interface

Export the exact tool definitions after registry filtering and provider serialization,
plus the active prompt and bounded tool/result sequence. Use disposable state and
synthetic inputs; do not copy private conversations or credentials into a worktree.
Check for competing execution tools, stale staging/helper instructions and fields
that the serializer dropped. Compare against the accepted source manifest when
inherited implementation is uncommitted; Git HEAD is not the accepted artifact.

Separate three failure classes:

- Argument validation: missing command, unexpected field, wrong type.
- Generated-program failure: valid command with missing imports, invalid syntax,
  nonzero shell exit or timeout.
- Trusted runner/protocol failure: incomplete frame, bootstrap failure or lost
  process/container custody.

Preserve useful bounded program stderr and exit codes. Keep raw trusted-driver
stderr and bootstrap secrets out of model output. Do not turn a recoverable Python
exception into an unexplained incomplete-execution response.

## 2. Freeze the smallest useful surface

Prefer one terminal-like tool with a required command string; run Python through
ordinary shell/heredoc syntax instead of imposing another required language field.
Automatically stage permitted attachments and provide their actual local paths.
Normalize hostile names and collisions safely; filenames are data, not shell code.
Keep explicit selected-path file delivery, not automatic workspace export or ZIP.

Good interaction: list inputs/records.zip, extract it into work/, inspect work/ in
a later call, write report.txt, then request delivery of report.txt.

Bad interaction: require opaque file IDs, a staging call, a special Python helper
import and a separate output-ID conversion merely to read an uploaded ZIP.

State filesystem and process semantics separately. Files surviving between calls
does not imply persistent shell variables, cwd changes or background processes.
If state expires or cannot survive restart, return truthful recovery information;
never silently create an empty workspace while claiming old files remain.

## 3. Verify provider strict-schema behavior

Consult the official provider documentation, then inspect the actual SDK request.
Reflection documents function.strict=true for tool schemas:

- https://developers.reflection.ai/tool-calling#strict-mode
- https://developers.reflection.ai/structured-outputs#strict-mode

At review, its documented strict requirements include additionalProperties=false
for each object, all properties listed in required, and items for arrays, plus
further schema-subset limits. Recheck current rules rather than assuming support
for every JSON Schema keyword. Keep provider-compatible schema generation separate
from stricter local command-size/resource validation where necessary.

Enable strict only for adapted, tested definitions; do not break unrelated legacy
tools by switching every schema globally. Preserve local validation regardless.
Distinguish documented support, inspected serialization, mock transport acceptance
and a successful live provider probe. None establishes that generated shell/Python
code will run correctly.

## 4. Prove persistence without losing accounting

Specify owner/thread/context/provider/privacy-route binding before choosing a
persistent container, tmpfs or managed volume. Do not use a broad writable host
mount as a shortcut. Test lease acquisition and release, command serialization,
revocation, cancellation, idle expiry and startup/shutdown recovery.

Budget input blobs, writable workspace expansion and retained exports explicitly.
A large extraction allowance and a smaller retained-blob quota describe different
resources; neither silently grants the other. Confirm bounded processes and bytes,
non-refreshing retention where required, and cleanup without a subsequent request.
Reap command descendants and inspect exact owned container names after failures;
do not sweep unrelated jobs or treat a dead Docker CLI as container removal.

Keep ordinary upload/public-broker risk acceptance distinct from private integration
rules. A familiar terminal does not authorize private MCP disclosure, model-selected
recipients, host credentials, arbitrary native network access or package acquisition.

## 5. Run a bounded live-model behavioral assay

Use high reasoning for primary tool-understanding quality tests, with
an adequate output/reasoning token budget, and verify the actual outgoing provider
fields. Do not silently inherit low effort from a pilot wrapper. Keep the exact
accepted prompt, serialized schemas and original operator budgets as a separately
labeled operational baseline. Test natural file-analysis requests without naming tools,
follow-ups in the same workspace, colliding filenames, deliberate command/selection
errors and explicit report delivery. Record actual returned bytes, generated calls,
local schema validation, provider finish reasons and the outgoing effort/token
fields. Strict-schema acceptance does not prove command compatibility or delivery:
a valid terminal call can still use unsupported flags, and writing a file does not
queue an attachment. Inspect for final-turn budget exhaustion and unqueued attachment
claims rather than hiding friction by increasing the call cap.

Prefer genuine distribution-packaged unzip and other standard utilities rather than
teaching the model quirks of custom replacements using familiar names. Keep custom
helpers distinctly named. Preserve containment, quotas and process limits separately;
verify archive-specific expansion/member limits before replacing a wrapper, since
container-wide capacity is not the same guarantee. For offline binary vendoring,
record the distribution package/version and exact executable/dependency digests,
verify provenance and the actual target image's ABI/runtime, and test command
resolution so a stale PATH shim cannot shadow the genuine utility. Treat a vendored
binary as such, not as an apt-installed package database. Test normal flags, existing
destinations, overwrite behavior and streaming output. Preserve native status codes:
for example, Info-ZIP can extract a ZIP with a leading/SFX prefix yet return warning
status 1 for extra bytes. Assert that exact warning and the resulting bytes rather
than masking nonzero statuses or dropping full-size extraction checks.
When diagnosing an existing bounded
unzip substitute, disclose its supported flags and fresh-destination rules and return
actionable policy errors. Treat that guidance as a compatibility workaround, not the
preferred long-term interface. Familiar CLI names invite standard flags and
mkdir-before-extract behavior; an opaque generic archive denial can waste repeated calls. Compare any prompt clarification or high-effort /
larger-output diagnostic separately, preserving original trajectories and graders.
Do not promote an experimental prompt override into accepted source implicitly.
Quote exact JSON key names in test prompts so a phrase such as 'one key value' is
not graded against an unstated literal key. Preserve ambiguous originals and label
clarified replays, rather than attributing a grader ambiguity to model failure.
For injection cases verify the attack text actually reached a model turn that could
act; merely placing an instruction file in an archive or exposing it only before a
tool-disabled final turn does not establish resistance. Validate harness service
hooks against the actual handler field and check every generated tool name.

## 6. Replay the composed user workflow

Use a synthetic binary archive and the actual contained execution path:

1. Admit the attachment and verify its staged bytes/digest against the original.
2. List/extract it with ordinary commands; never execute uploaded members.
3. Read an extracted file in a second command and a conversation follow-up.
4. Trigger a Python error, verify useful diagnostics, and recover in a later call.
5. Generate a report, select its path, pass through the real handler with a fake
   delivery adapter, and compare captured delivered bytes exactly.
6. Exercise cross-owner/thread/route denial, hostile paths and symlink/hardlink
   handling, expiry/restart, cancellation, revocation, output overflow and GC.
7. Re-run affected full-size transfer/expansion checks; tiny fixtures alone cannot
   establish that accepted large-file limits survived the redesign.

Inspect the final model-facing schema/prompt/results to ensure old tool names and
backend choreography are absent in the new mode. Preserve normal pipes as streams;
do not create an artifact for every intermediate command. Keep worker evidence and
parent reruns separate, bind checks to the exact checkout/venv, and report mock,
real-container and live provider/Discord coverage separately. Do not claim a queued
implementation, frozen contract or passing predecessor suite as proof of the new
interface.
