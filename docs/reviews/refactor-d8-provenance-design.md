# D8 provenance: one capture of the inputs a diagnosis was shown

Design for review, on `refactor/d8-provenance-design`, base `a7810f08a6`. **Nothing here is built.**
Source references are repository-relative and line numbers are at that base. Examples use synthetic identities.
This pass read source and tests; it ran no tests, opened no learner vault, and made no network or model calls.

The scope is the two reopened findings, F2 and F3, named by D8
(`docs/specs/refactor_strategy_v3.md:329-335`, `docs/reviews/refactor-status.md:91-95`). There is an important
correction to that grouping: these two tests pin unsafe release of model-written text, **not a demonstrated
live-versus-rebuild mastery difference**. The existing test explicitly requires an idempotent rebuild to read
neither the release switch nor the write-time records (`tests/test_diagnosis_input_provenance.py:957-1001`).
This design preserves that separation. Recording what a model saw must not become another mastery input.

The three earlier D8 records refer to a “D8 design pass,” but do not give its filename
(`docs/reviews/algorithm-mvp-0.65.md:3-6`, `docs/reviews/algorithm-mvp-0.66.md:3-6`,
`docs/reviews/algorithm-mvp-0.67.md:3-7`). No separate copy was found in this checkout's Markdown files.
The available design direction is the strategy's D8 section and the provenance landing's explicit follow-up
(`docs/reviews/diagnosis-input-provenance.md:284-294`). The landed records supply the decisions and departures
from the earlier design; this note does not claim to have read an unavailable document.

## 0. The short version

| Step | What changes | Tag needed? | Migration needed? |
|---|---|---|---|
| Capture | One context builder records the rendered names, immutable input identities and complete dependency closure before a call. Inline diagnosis, snapshot diagnosis and the gap reader use it; output writers receive its reference. | Yes, with the release below: proposed `mvp-0.81` | Yes: one capture ledger; references on text-write records |
| Read | A generated name must match the name actually shown. A C4 dependency is checked even when reached indirectly. Unknown or changed inputs remain labelled incomplete. Above the tag, the tag replaces the old release switch. | The same tag; no new switch | Included above |
| History | Upgrade freezes labelled reconstructions of old provenance. Missing historical names or dependency revisions remain unknown; they never become an exact capture by reading today's rows. | The same tag, custom activation | Included above; no rewrite of old ledger rows |
| Rebuild and EP2 | Rebuild reuses recorded diagnosis outputs and preserves capture rows. EP2 points to the same capture and existing model-call payloads; it does not build a second provenance record. | No additional tag | No second payload table |

`mvp-0.81` is the requested next slot after `mvp-0.80`, **not this checkout's immediate successor**. The checked
chain currently ends at `mvp-0.79` (`src/learnloop/algorithm_versions.py:1095-1100,1176-1179`). Integrate the
intervening landing and check the reservation before implementation; never append a jump or silently reuse a tag
(`docs/algorithm-change-playbook.md:7-25`). Section 8 lists the owner decisions and defaults.

## 1. The two gaps, with the histories that expose them

### 1.1 F2: the title shown and the title certified are different

History: a generated topic has a recorded safe title. A content edit changes its title without writing provenance.
A stuck answer is read with the new title in its context. The gap reader writes a belief containing that title.
The belief's record folds the topic's **old** complete record without checking the **new** name. After the answer
window closes, enabling the release switch exposes the belief even though the title itself is withheld.
The exact setup and assertions are in `tests/test_diagnosis_input_provenance_landing.py:210-261`.

| Reader or writer | Current behavior and source |
|---|---|
| Generated title's provenance writer | The prerequisite pipeline records the generated topic's title with the drafter's record: `src/learnloop/diagnosis/text_gaps/pipeline.py:1116-1123`. The test records the original title, then edits its YAML without a record: `tests/test_diagnosis_input_provenance_landing.py:221-226`. |
| Stuck-answer context reader | Reads the current item's prompt and current topic title into `LearnerText.context`: `src/learnloop/diagnosis/text_gaps/sources.py:366-391`. |
| Prompt and dispatch | Renders `learner_text` and that context, then dispatches it: `src/learnloop/diagnosis/text_gaps/judges.py:353-378`. |
| Job checkpoint | Saves a successful reading and can reuse it on retry: `src/learnloop/diagnosis/text_gaps/pipeline.py:857-896`. It does not save the required title-bound input capture. |
| Belief writer | Its deferred `candidate()` closure computes `reading_record` when the candidate is written, after the reading: `src/learnloop/diagnosis/text_gaps/actions.py:417-435`. The writes run with the gap row: `src/learnloop/diagnosis/text_gaps/pipeline.py:1046-1057`. |
| Provenance readers | `text_record` resolves answer contracts and topic ids, not the shown title: `src/learnloop/diagnosis/text_gaps/provenance.py:237-258`. `reading_record` calls `fold_topic_records` without `titles`: `:357-367`. The latter already supports checking every shown name, but only when supplied: `src/learnloop/db/stores/write_provenance.py:676-725`. |
| Ledger writer and release reader | The candidate INSERT and provenance write share a connection: `src/learnloop/db/stores/learner_model.py:745-782`. `record_text_write` appends the claimed closure and output hash: `src/learnloop/db/stores/write_provenance.py:308-338`. `stored_record` unions its rows: `:356-370`. `recorded_write_provenance` adapts them for chat: `src/learnloop/learner_context.py:420-445`; `TextGuard` checks completeness, the output hash and input safety: `:673-712`. The output hash cannot detect a missing input-name check. |

The off-case pins today's erroneous `complete=true` while checking that chat withholds it; the on-case is a strict
xfail (`tests/test_diagnosis_input_provenance_landing.py:244-261`). Rebuilding does not rerun the gap reader and
does not repair that raw record. **The observed differing reading is the recorded old title versus the new title
shown live, followed by an unsafe release.** There is no assertion in this reproduction that replay changes mastery.
Do not invent one to fit the D8 heading.

### 1.2 F3: an indirect C4 dependency changes between history read and freeze

History: legacy joint grading A has no stored grading provenance, but its C4 receipt names answer B. The history
store captures grading identities while B is under contract B1. Before the diagnosis context is frozen, B is
regraded under B2. The diagnosis directly reads A. Its freeze validates A, but `grading_record(A)` reconstructs
its C4 closure by resolving B **now**, yielding B2. B is not in the direct-attempt validation set. The diagnosis's
record claims completeness with B2 even though the earlier read was made with B1. The entire interleaving is
constructed at `tests/test_diagnosis_input_provenance_landing.py:264-307`; `:310-327` pins the wrong B2 record and
the strict-xfail release assertion.

| Reader or writer | Current behavior and source |
|---|---|
| C4 receipt writer | Stores history **attempt ids**, not their historical contract/grade identities: `src/learnloop/db/stores/grading.py:599-631`. The reproduction installs that receipt and the legacy joint grade: `tests/test_diagnosis_input_provenance_landing.py:275-284`. |
| Grade-time writers | The blind grade has a write transaction and records its grading inputs after application: `src/learnloop/attempts/attempts.py:2293-2326`. Regrade publishes in its transaction, replays the affected LO, then records its own inputs: `src/learnloop/attempts/regrade.py:428-435,670-704`. The reproduction replaces B's evidence and writes its grading record at `tests/test_diagnosis_input_provenance_landing.py:285-298`. |
| Live diagnosis reader | `live_history_store` captures blind rows and all grading marks in one snapshot: `src/learnloop/diagnosis/split/live.py:87-104`. `_diagnose` chooses the captured blind grade or a joint-grade view: `src/learnloop/diagnosis/split/jobs.py:815-824`; the joint reader reads evidence, errors and feedback: `src/learnloop/diagnosis/split/live.py:107-120`. |
| History identity | The store loads database payloads under `read_snapshot` and exposes its marks: `src/learnloop/diagnosis/split/history.py:769-804,1239-1247`. Marks cover evidence/contract ids, errors, blind records, provenance rows and C4 receipt ids: `src/learnloop/db/stores/write_provenance.py:550-601`. A's mark does not recursively include B's mark. |
| Closure expansion | `diagnosis_record` folds graded attempts through `closure`: `src/learnloop/diagnosis/split/provenance.py:489-523`. `closure` calls `grading_record`: `src/learnloop/db/stores/write_provenance.py:648-663`. Its legacy C4 branch reads the receipt, then `grading_inputs` → `answer_inputs` resolves current pinned contracts: `:454-479,503-532,422-438`. |
| Freeze validation | `_read_attempts` lists direct and factor attempts, before closure expansion. `frozen_record` and `freeze_entries` check only those ids: `src/learnloop/diagnosis/split/provenance.py:526-593`. Consequently B is omitted even though the closed record contains it. |
| Dispatch and output persistence | Inline freeze precedes dispatch; snapshot records are frozen before the model opens files: `src/learnloop/diagnosis/split/diagnoser.py:144-186,200-219`, `src/learnloop/diagnosis/split/snapshot.py:338-353`. The output and provenance commit together under job ownership: `src/learnloop/diagnosis/split/jobs.py:402-458,986-1021`. Chat uses the same ledger and guard as F2. |

This is also a reconstruction difference, not a pinned arithmetic replay difference: B1 at the history read,
B2 in the later inferred provenance. Rebuilding cannot recover which revision A's original joint grader saw
from a receipt containing only B's id. Even when B has not changed during the **new** diagnosis call, the old C4
receipt alone does not prove A originally saw B's current contract. The successor must label that older uncertainty.

### 1.3 What replay actually does, and the prior D8 pattern to keep

The post-attempt pipeline queues diagnosis after a blind grade and queues stuck-text reading after completion;
the submit does not synchronously run the diagnoser (`src/learnloop/attempts/post_attempt.py:186-212`). Thus
“capture at grade time” cannot mean capturing a later diagnosis's entire history in `apply_attempt`. The grade
captures its own input; the diagnosis captures **its** input when that later call is built.

Replay consumes the stored diagnosis overlay, not a fresh model call
(`src/learnloop/attempts/attempts.py:3307-3324`; `src/learnloop/db/table_roles.py:109-111`). Causal materialization
prefers the recorded hypothesis versions; an identical version returns before evaluating its provenance callback
(`src/learnloop/diagnosis/causal_attribution.py:2439-2458`; `src/learnloop/db/stores/causal.py:230-244`). That is why
the existing replay test can refuse every provenance read and still pass its stated invariant. There is an
exceptional branch: if no identical version exists, materialization can call `_statement_provenance`, which reads
the grade and diagnosis closures (`src/learnloop/diagnosis/causal_attribution.py:1919-1933`). The D8 build must
distinguish a **live regrade** publishing a changed interpretation from an ordinary rebuild trying to fabricate
a missing raw interpretation. The latter must report missing input, not append new provenance.

Keep the earlier D8 principle, without pretending these gaps have identical consumers:

| Landing | Capture and historical label |
|---|---|
| Same-second order | Reserve order inside the live application; old rows get `legacy_order_unknown`, never guessed transaction order (`docs/reviews/algorithm-mvp-0.65.md:36-69`). |
| Retired items | Capture the actual facet set once; replay reads it; activation records the predecessor replay's set as `legacy_reconstructed` (`docs/reviews/algorithm-mvp-0.66.md:40-47,93-116`). |
| Mastery seed | Capture the claims at first persistence; replay uses that seed; activation records labelled predecessor seeds (`docs/reviews/algorithm-mvp-0.67.md:38-100,110-119`). |
| This step | Capture the actual model input and closure once; later output/provenance readers use it. Old outputs get an explicitly incomplete historical reconstruction where the original input cannot be established. Ordinary rebuild preserves these inputs and the model outputs. |

Those patterns remain in the checked source: the application sequence writer is
`src/learnloop/db/stores/attempts.py:185-221`; the lifecycle seam captures only live and reads the stored set on
replay (`src/learnloop/attempts/lifecycle_inputs.py:57-65,89-105`); the seed writer skips existing mastery and
persists the first seed atomically (`src/learnloop/learner/mastery_seed.py:77-110`), and replay reads it at
`src/learnloop/substrate/replay.py:411-420`.

## 2. The one capture point

### 2.1 The boundary and its contract

**Proposed:** a small `diagnosis/input_capture.py` service, with SQL in a registered store module. One operation,
`capture_context`, owns rendering and freezing. It accepts typed fragments carrying both the value to render and
the identity of the read that produced it. It returns the rendered context and an immutable capture reference.
It is not a parser that tries to infer dependencies from a finished prompt, and callers cannot independently
construct a prompt and certify it with an unrelated list of ids.

The common operation performs these steps:

1. Read selected rows, their immutable revisions, payload hashes and complete dependency closure in **one read
   snapshot**. File-backed names come from the same loaded content objects used to render them; record each
   `(topic_id, name_role, exact_shown_text)` before rendering. File content is not made transactional by SQLite.
   Do not reload a title later and call it the title shown. The present snapshot helper is reusable
   (`src/learnloop/db/stores/write_provenance.py:605-621`); the present independent late freeze is not.
2. Resolve the closure before fixing the set of identities to validate. Include every answer reached through
   C4, a factor, a derived-text record or a generated topic. Record provenance row ids and the edges by which each
   dependency was reached, not merely the flattened set. Use a visited set keyed by immutable identity, retaining
   edges; cycles terminate, missing/unreadable nodes contribute explicit incomplete reasons.
3. Render and trim using each consumer's existing policy. Names discarded with a section are not “shown”; retained
   names and snippets retain their origin. Canonicalize semantic sets, but preserve presentation order and exact
   UTF-8 bytes. Freeze the closure, all shown names and the post-trim hash together. The adapter supplies the
   final request renderer too: the dispatch hash covers the prompt wrapper and instructions, not only a context
   object's JSON. Transport corrections must return through this boundary before a different request is sent.
   No prompt, token budget,
   relevance ordering, history cutoff or scoring constant is changed just to capture provenance.
4. If an adapter supplies a previously read payload, require its original identity for **every dynamically resolved
   dependency**, including indirect B in F3. Compare those identities in the freeze snapshot. Missing stamps or a
   changed stamp make the record incomplete; never substitute a newer contract and mark it complete. New adapters
   should retain the frozen fragment from step 1 rather than resolve it again. For old C4 id-only receipts, retain
   `legacy_dependency_revision_unknown` even if a current lookup succeeds.
5. Persist the capture under the writer fence before dispatch, in a short transaction; no transaction spans a model
   call. Dispatch only the returned bytes. A failure to persist a mandatory capture prevents dispatch. A known
   incomplete capture may still support internal diagnosis, but cannot authorize release of its derived text.
6. Carry the reference through the result and durable job checkpoint. Commit the output's capture reference with
   its output/provenance row and job ownership check. A retry reusing a reading reuses its capture; it never
   certifies a paid old result using a newly built context. A correction request with different bytes gets a new
   capture, linked to its parent request, before dispatch.

This fixes F2 by construction: a named fragment cannot omit its shown name. It fixes F3 by retaining or validating
the **expanded** dependency identities, not just the direct roots. The final closure is immutable; a regrade
during the model call changes current state, not the record of what was sent. Current protection is still checked
at delivery (`src/learnloop/learner_context.py:677-710`). Historical completeness is not permission to disclose.

### 2.2 Adapters, not separate capture implementations

| Adapter | Proposed integration point |
|---|---|
| Inline diagnosis | Replace `assemble` followed by `frozen_record` with the capture operation around selected fragments; pass the returned reference in `DiagnosisOutcome` (`src/learnloop/diagnosis/split/context.py:897-968`, `src/learnloop/diagnosis/split/diagnoser.py:200-219`). Keep `history_v1` and existing trim rules. |
| Snapshot diagnosis | Export each file from captured fragments; retain its logical relative name, hash, size and frozen closure. Record the exported set separately from reported opened entries. Combine only the recorded selection with the inline capture at output commit. Preserve `unreported`, `outside` and conservative whole-export handling (`src/learnloop/diagnosis/split/provenance.py:421-483`). Never record a machine-specific workspace root. |
| Gap reader | `stuck_answer_text` supplies named fragments; `reader_prompt` consumes the capture's rendered view. The checkpoint stores the capture reference beside `GapReading`. `record_belief` receives it instead of doing its own `reading_record` query (`src/learnloop/diagnosis/text_gaps/sources.py:366-391`, `judges.py:353-378`, `pipeline.py:872-895`, `actions.py:417-435`). The Tier-1 route at `pipeline.py:865-869` must pass the same captured input rather than bypass this boundary. |
| Prerequisite drafter | Its existing before-call provenance read becomes another adapter of the same operation; it records the anchor, prerequisite and concept names together (`src/learnloop/diagnosis/text_gaps/pipeline.py:666-688`, `provenance.py:370-395`). |
| Grade and regrade | Capture their own actual question/contract and grade context; bind the resolved grading epoch at publication. Blind grading must remain blind. Legacy C4 reconstruction uses the common closure resolver; any remaining joint/offline C4 caller uses the adapter around its actual `diagnostic_history` (`src/learnloop/attempts/grading.py:807`, `src/learnloop/diagnosis/diagnostic_augmentation.py:906`, `src/learnloop/diagnosis/offline_review/runner.py:1142`). No new history is added to the blind grader (`src/learnloop/attempts/blind_grading.py:105,269`). |
| Tutor-derived reading and other unaccounted text | Do not invent a complete record. Until that producer supplies captured fragments, propagate its existing incomplete reason (`src/learnloop/diagnosis/text_gaps/provenance.py:44-45,357-363`). The shared adapter is the extension point; enabling general tutor-text release is not a prerequisite for withholding unaccounted text safely. |

### 2.3 The durable record, identity and size

**Proposed new table: `diagnosis_input_captures`, `TableRole.RAW_LEDGER`.** Its name describes the provenance
family, including the gap-reader and grading origins of a diagnosis. It has no replayer and is never cleared by
rebuild. A capture is per logical model invocation/input, **not per attempt**: an attempt can have several grading
epochs, diagnosis jobs and gap readings. The existing per-attempt `text_write_provenance` identity is insufficient
by itself because it unions all writes (`src/learnloop/db/stores/write_provenance.py:298-304,356-370`).

| Field | Definition |
|---|---|
| `id` | Deterministic hash of schema version, logical owner key and semantic capture hash. Not a new random draw affecting router seeds. |
| `owner_kind`, `owner_id`, `owner_revision`, `purpose` | Logical invocation: job/request identity plus input revision; grading uses the attempt and grade-request identity, bound to its epoch on publication. Legacy scopes use the original text-write row id or attempt id. Equal-looking prompts for different owners never share ownership. |
| `basis` | `captured_at_context_build`, `legacy_reconstructed`, or `no_context_recorded`; checked vocabulary. A current capture may include individual legacy dependencies. |
| `algorithm_version`, `capture_version`, `builder_version`, `prompt_version` | Policy and serialization identities; included in the semantic hash where they govern interpretation. |
| `cutoff_json` | The caller's actual serialized cutoff, anchor and approximations. A diagnosis keeps `history_v1`; `as_recorded` is not a new cutoff (`docs/specs/spec_evidence_packets_v1.md:269-290`). |
| `fragments_json` | Ordered section/entry identifiers, source row/revision ids, rendered content hashes and UTF-8 lengths; per-fragment closure references. Named fragments additionally carry topic id, name role, exact shown name and its hash. Content-derived ids are not proof of a later name. |
| `dependencies_json` | Nodes with input kind, stable id, exact revision/contract ids, payload hash, provenance row ids, captured grading mark and basis; directed dependency edges including C4. Explicit null/unknown fields, never inferred equality. |
| `record_json` | The resolved `Inputs`/`WriteRecord` semantic closure, completeness and coded reasons, once for this context (or per export entry where selections differ). Includes answers/contracts, items, solution items, topics, sources, question contracts and derived-text origins. |
| `rendering_json` | Context and actual request hashes/byte counts, renderer identity, offered/kept/cut counts and rules; snapshot logical entry names/hash/size. Payload locations are table/id references, never filesystem paths. |
| `semantic_hash`, `recorded_at` | Hash of the canonical semantic content; capture time is audit metadata and excluded from identity. A legacy row has no invented original capture time. |

Unique `(owner_kind, owner_id, owner_revision, purpose, semantic_hash)` plus primary key. Inserting an identical
capture is idempotent; conflicting bytes under its identity are an error. Refuse update, delete and replacing
inserts against **either** unique key. Add the classification and deny these learner-bearing inputs to unrelated
AD readers in the same migration's contract changes. This follows the table-role requirement, not an assumption
that “diagnosis metadata” is harmless (`docs/algorithm-change-playbook.md:35-37`).

Extend `text_write_provenance` with nullable `capture_id` and `capture_selection_json`; existing columns and rows
remain. A successor model-written output stores its output hash, writer and capture reference. Its old inline
closure columns carry empty inputs and `complete=0` with a `capture_reference_required` reason under a new
`provenance_version`; the successor decoder recognizes that version and resolves the closure from the capture.
An older decoder therefore fails closed, and a successor decoder must never treat empty inputs as a complete
standalone record. Deterministic copy/materialization writers carry source capture references and their typed
dependencies, using the same resolver; they do not capture a model call that never happened. For these unions,
`capture_selection_json` is a typed list of capture ids and selected fragment/entry ids, validated in the output
transaction; a single model invocation uses `capture_id` as its root. This avoids storing the same closure on each
diagnosis, hypothesis and candidate. A referential check and transaction-bound output write enforce the link.

Legacy captures use `owner_kind=legacy_text_write`, `owner_id=<old row id>`. The reader finds them without updating
the old append-only row. Keep every original row's contribution when resolving the existing union; one incomplete
contribution must not be washed away by a later complete one. Do not change grading-epoch selection or claim that
a new record retroactively certifies an old grading. A later independently produced output has its own identity.

**Size:** there is no new fixed cap, token allowance or sampling rate. The record costs O(retained fragments +
unique transitive dependencies + edges + shown-name bytes), not O(vault size); a snapshot additionally accounts
for the files it actually exports. Deduplicate nodes by exact identity and reference them from fragments. Measure
`capture_bytes` as the canonical record's UTF-8 length and record per-section counts. Full answers, prompts and
model outputs stay in the existing payload stores. A closure cannot be silently truncated to make it fit: storage
failure prevents dispatch; a renderer's intentional trim happens before capture and is recorded. Section 7 gives
the size experiment; there is no measured byte estimate in this reading-only pass.

### 2.4 EP2: one source record, two readers

EP2/P1 is already approved (`docs/reviews/refactor-status.md:348`,
`docs/specs/spec_evidence_packets_v1.md:524`). It specifies a `packet` decision manifest over existing payload
stores, with offered/sent/answered stages and `exact`, `pruned`, `missing`, `not_sent` retrieval states
(`docs/specs/spec_evidence_packets_v1.md:292-307`). D8 supplies its diagnosis-family input capture, not a competing
general evidence-packet system.

The EP2 `packet` record's `detail_table/detail_id` points to `diagnosis_input_captures/id`; it reuses the captured
row hashes, section counts, cutoff and byte counts. It does not rescan current rows or serialize a second manifest.
The diagnosis's existing decision record can link to that packet; it already points to `attempt_diagnoses`
(`src/learnloop/diagnosis/chain_records.py:130-146`). Dispatch/output receipts link the capture to the actual call;
snapshot selection is bound with the output, referring to the frozen export entries rather than repeating them.
The three EP2 stages remain distinct: preparing/exporting a file is not proof that the model opened it.

Keep full prompt bytes in `model_call_receipts.input_text`; keep the capture's semantic dependency record even
when payload bytes are absent. The checked dispatcher stores prompt text only for root calls when input is not
withheld (`src/learnloop/ai/execution.py:588-605`), and snapshot workspaces are temporary
(`src/learnloop/diagnosis/split/snapshot.py:358-369`). Therefore neither this design nor EP2 can truthfully promise
exact historical prompt/export bytes for every call today. `as_recorded` must say `missing` where no retained
payload exists, even when the dependency capture is complete. Extending existing receipt payload coverage is an
EP2 adapter choice, not a second D8 prompt store or permission to reconstruct bytes from today's content.

`decision_records` stays a best-effort, prose-free audit receipt that nothing replays
(`src/learnloop/provenance.py:10-21`). Correctness depends on the fenced capture ledger, **not** on successful EP2
audit logging. Replay must never import the EP2 decision-record reader to obtain its inputs. This maintains the
spec's no-packet-replay boundary (`docs/specs/spec_evidence_packets_v1.md:496`).

### 2.5 Replay, legacy inputs and the writer fence

At the successor, the read-side provenance resolver follows the capture reference; it never expands a captured
C4 edge against the current grading head. F2's changed name and F3's unverified/replaced dependency remain the
same recorded reasons after a rebuild. The arithmetic replay continues to read the stored grade/diagnosis output.
Where causal replay needs an interpretation's provenance, it may validate/reuse its recorded reference; it must
not call `capture_context`, close an uncaptured context against today's rows, or append a text-write record.
A missing mandatory successor capture is an integrity error reported by doctor/rebuild, not an automatic backfill.

The upgrade is the only historical writer. For each old text-write record, freeze the predecessor's stored closure
with `basis=legacy_reconstructed`, its source row ids and explicitly unknown shown-name/indirect-revision fields.
For an old attempt with no context-bearing record, store a small `no_context_recorded` inventory row, not a fake
model invocation. It remains legitimate for a self-grade or undiagnosed answer to have no diagnosis input.
An old attempt newly diagnosed after the tag gets an ordinary new invocation capture, with old dependency gaps
labelled inside it. Classify by the capture's publication, not merely the attempt's timestamp.

**Default historical release rule:** reconstructions lacking the actual shown-name bindings or C4 revision proof
are incomplete and cannot authorize release. In this first build, do not promote a legacy reconstruction to exact
solely because its old `complete` bit was true. Preserve its recorded ids/contracts as historical claims; never
replace them with current values. This deliberately differs from numerical D8 reconstruction: an approximate
canonical input may be sufficient to reproduce a numerical predecessor, but it is not evidence that protected
text is safe. The old default already withholds model-written text
(`src/learnloop/config/schema.py:2042`, `src/learnloop/learner_context.py:448-455`).

Add INSERT fences for `diagnosis_input_captures`, `text_write_provenance`, `attempt_diagnoses`,
`learner_text_gaps` and `misconception_candidates`. The latter two output writes are at
`src/learnloop/db/stores/learner_gaps.py:71-80` and `src/learnloop/db/stores/learner_model.py:745-781`.
The implementation's writer inventory must extend this set for any additional output door that can publish a
new capture-backed text without hitting one of these guarded writes. A schema guard also refuses an unbound
successor model-written provenance row. The present
`GUARDED` list includes none of those provenance tables (`src/learnloop/db/writer_fence.py:95-112`), so relying
on the grade's fenced INSERT is insufficient for a delayed worker. Bind both pre-dispatch capture and post-call
publication to the loaded tag; check job lease ownership too. A worker whose call straddles an upgrade may retain
its paid call receipt, but must not publish successor output from its stale context. The refused output transaction
rolls back whole; retry reloads under the new tag. `WriterFenceRefusal` must propagate through broad exception
handlers, as the fence requires (`src/learnloop/db/writer_fence.py:39-47`).

## 3. Persisted meaning, tag and activation

This is a versioned change to recorded input meaning and text admissibility. It is not a change to the mastery
likelihood, rubric points, due-date formula or diagnosis history policy. Proposed constant:
`DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION = "mvp-0.81"`; append it only after the checked `mvp-0.80` landing.
Use one `successors_from` gate, no new config switch. Below the tag keep the predecessor paths, including its
existing `chat_shows_recorded_text` setting. At/above the tag use capture-backed release and retire that setting
from controlling the new behavior. A pre-existing explicit false value is therefore a visible policy transition,
not a hidden default change; Q2 makes the choice explicit.

| Stored rows | Upgrade | Ordinary same-version rebuild |
|---|---|---|
| Existing attempts, grades, diagnoses, candidates, hypotheses and text-write records | Preserved; no fabricated model output or changed old `complete` flag | Preserved as authoritative inputs; reuse their recorded interpretations |
| `diagnosis_input_captures` | Append labelled historical records and no-context inventory rows once | Read/preserve; no inserts, replacements or deletes |
| New outputs after activation | Their live writers bind captures in their own publication transaction | Reuse, never recapture |
| Mastery, facet and schedule projections | No D8-specific numerical change is intended; report any predecessor inconsistency separately | Exactly the live semantic values for the same authoritative history |
| Activation/fence receipts | Record successful activation and advance the database tag atomically | Normal rebuild receipts only; they are not input captures |
| Chat read model | New exact captures may release; uncertain legacy text remains withheld, including legacy records previously exposed under an explicit on switch | Same capture interpretation and current protection checks as without rebuilding |

**Proposed upgrade row:**

```python
Link(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, legacy_diagnosis_inputs_then_projection)
```

Use a custom `Activation`: in the activation transaction, enumerate old provenance/attempt identities, write
idempotent labelled captures, then invoke the existing idempotent projection activation. Its `committed` predicate
uses that activation's receipt, which can exist only if the captures committed with it. Add the corresponding
`EXPECTED_ACTIVATIONS` row. The existing API permits this shape
(`src/learnloop/ops/upgrades.py:98-138`); fence advancement, journal, config publication and commit remain owned
by the upgrade walk (`:558-586`). A failure rolls back the captures with the activation; a committed rerun adds
nothing. Preparation and publication must remain recoverable at every existing crash point.

Unlike mvp-0.66/0.67, do **not** run the diagnoser or gap reader inside an observation replay to reconstruct old
contexts. Neither is a deterministic historical replay input, and model calls cannot establish missing history.
Read the predecessor's durable provenance records through an explicit legacy decoder. The earlier savepoint
observer is suitable for facets/seeds (`src/learnloop/ops/upgrades.py:166-218`), not for inventing model input.
Choose a whole-vault activation instead only if fail-first implementation work demonstrates an actual derived
consumer whose meaning moves; record that evidence and the expected deltas before changing the upgrade row.

Migration: add the capture table, reference/selection fields, indexes, immutable-key guards and fences together;
allocate its number at implementation after rebasing. Classify every new table/column and update the synthetic
head fixture/reference checks under the repository procedure. No data-dependent migration backfill: historical
capture belongs to the tag activation, where its policy and recovery are explicit. Regenerate identity/default
pins only with the version decision (`docs/algorithm-change-playbook.md:26-34`).

## 4. Real choices and the rules that decide them

| Choice | Alternatives | Recommendation and deciding rule |
|---|---|---|
| Fix the two call sites or unify capture? | Pass `titles` to one function and expand the validation set in another; or capture value and identity together | One capture boundary. The local fixes leave the next renderer free to omit a dependency and leave retry-time reconstruction intact. The source-capture follow-up explicitly asks for the common boundary (`docs/reviews/diagnosis-input-provenance.md:294`). |
| Storage | Put another copy in every output; use EP2's optional receipt as authority; or keep one durable capture and output references | One RAW_LEDGER capture, referenced by text writes and EP2. Raw inputs survive rebuild; best-effort audit failure cannot certify text. No DERIVED table, hence no invented replayer. |
| Historical confidence | Trust old complete bits; reconstruct from current state; or retain labelled uncertainty | Label and withhold unprovable history. The F2/F3 tests demonstrate that the old complete bit is insufficient. Learner data may be kept locally, so privacy is not a reason to discard the identities needed for exact future capture. |
| Release | Leave the old default-off switch indefinitely; or activate the validated new rule at the successor | Tag-only activation after all capture/release tests pass. Preserve old behavior below the tag. No new monitoring switch or permanent parallel policy; the owner rule for new successors is explicit (`docs/algorithm-change-playbook.md:160-168`). Superseding this existing release switch is a separate proposed owner decision, Q2. |
| Missing input during replay | Reconstruct and append; or refuse/report the integrity gap | Refuse/report. Rebuild reproduces live rows and writes no new raw provenance. A live repair/re-diagnosis is a separately recorded event, never a side effect of rebuild. |
| Retention and limits | Cap or sample provenance; retain full prompt duplicates; or retain the complete compact capture and reuse payload stores | Keep complete capture metadata permanently; existing payload retention/absence is visible through EP2. No hand-set dependency cap, TTL, constant confidence or sample rate. Measure size first. |

The owner's no-raw-write rebuild rule needs a precise guard. This checkout already has exceptional raw-writing
paths: the activity backfill prerequisite (`src/learnloop/substrate/rebuild_orchestrator.py:123-126,318-329`),
and D8 mastery-seed materialization for an unsynced, attempt-free topic
(`src/learnloop/substrate/rebuild_orchestrator.py:448-465`). They are not permission to add a D8 provenance backfill to replay.
Prepare supported synthetic histories through the live/upgrade doors before the equality check, then assert no
capture/text-provenance/diagnosis/hypothesis additions. Separately test missing-input histories with SQL write
guards. If an existing raw-writing branch defeats the required ordinary-rebuild invariant, that is a reported
implementation blocker with a concrete failing history, not an allowed unexplained golden change.

## 5. Tests: fail first, then both histories

These are build requirements, not results of this design pass. Use only synthetic vaults and deterministic fake
providers. No new test should merely repeat the serialization implementation.

| Test | Required evidence |
|---|---|
| F2 minimal reproduction | At the successor, remove the xfail from `test_on_f2_a_belief_from_a_renamed_generated_topic_is_withheld` (`tests/test_diagnosis_input_provenance_landing.py:255-261`). Before the fix it releases; after it, the captured shown name produces an incomplete reason and the statement stays withheld. Rewrite the off-case's pinned erroneous completeness (`:249-250`) only for the successor. |
| F2 actual job and retry | Render the title through `stuck_answer_text`, capture the fake provider's exact prompt, checkpoint its reading, rename again, resume publication. Assert the record covers the first shown name, not the later title; safe unchanged-title control still releases after the existing answer-window rule. Include the Tier-1 door and a prerequisite-drafter reuse. |
| F3 minimal reproduction | At the successor, remove the xfail from `test_on_f3_a_summary_over_a_regraded_c4_history_attempt_is_withheld` (`tests/test_diagnosis_input_provenance_landing.py:321-327`). The old F3 freeze produces `complete=1` with B2 (`:313-316`); the new one must retain B1's stamp or report the changed/unknown dependency, never certify B2 as shown. |
| F3 interleavings | Barrier-controlled two-connection cases: regrade B before closure expansion, between expansion and freeze, after capture while the model runs, and before publication. Repeat with a second indirect dependency and a cycle. Exact captured dependencies remain immutable; legacy id-only C4 remains labelled unknown even with no concurrent regrade. |
| Snapshot and inline parity | Same selected fragments have the same dependency identities in inline and export modes. Verify per-entry bytes/hashes, opened selection, `unreported`/`outside`, whole-export fallback and names already folded through another text. Preserve the existing direct-race/name checks (`tests/test_diagnosis_input_provenance.py:679,792,822,1021,1067,1091,1141,1167,1210,1260`). |
| Both sides of the tag | Parameterize predecessor/successor paths. Below the tag retain the two known-failure characterizations and switch-off behavior; at the successor assert withholding for both bad histories and release for an exact safe control. Do not erase below-tag evidence by globally deleting xfail coverage. No new kill-switch matrix. |
| Live versus rebuild | Snapshot all authoritative capture/output rows and semantic projections after live grade → diagnosis → gap result, then full rebuild twice. Compare capture ids, dependency contracts, completeness/reasons, selected hypothesis versions, mastery/facets/schedules and chat results. Use SQL guards to reject new raw provenance writes and a provider that raises on any call. Preserve the arithmetic nondependence asserted by `tests/test_diagnosis_input_provenance.py:957-1001`; split that test if intentional capture-reference validation is added. |
| Regrade versus rebuild | A live regrade may append its new grade/capture and queue a new diagnosis; ordinary replay must not. A removed successor capture causes an explicit integrity failure, not a silent reconstruction. An old no-context attempt newly diagnosed after upgrade gets a new live capture. |
| Transactions, retries and fence | Failure before capture, before dispatch, after a returned fake answer, lost lease, stale worker across upgrade, repeated checkpoint and conflicting capture identity. No output commits without its required capture; no second candidate/diagnosis on an idempotent retry; stale inserts fail even without the grade door. Exercise both unique-key replacing-insert attacks. |
| EP2 composition | Packet references the same capture; hash actual dispatched bytes, not just a pre-render object. Root/nested/withheld payloads produce truthful `exact`/`missing`; pruned payloads preserve semantic inputs. Optional packet-write failure does not lose the mandatory capture. No replay imports the decision-record reader. |
| Upgrade walk | Extend `tests/test_upgrades.py` with the custom activation. Test every death point, refused jumps, recovery and committed rerun. Pre-tag raw row bytes remain unchanged, legacy captures occur once, uncertain text is withheld, and a second rebuild adds no input rows. Include empty vault, no diagnosis, orphan/missing provenance, old C4, renamed topic and mixed new/legacy history. |

Run the affected provenance, diagnosis history/modes, text-gap, post-attempt, grading/regrade, writer-fence,
table-role/replay-completeness, architecture and upgrade tests; then the required identity/default/golden checks.
For the implementation's acceptance walk, use a synthetic predecessor copy: baseline read/projection snapshot,
upgrade to the successor, doctor and foreign-key/integrity checks, shadow comparison, ordinary rebuild, second
rebuild. Report raw additions by table and basis, incomplete reasons, missing links, release changes and numerical
deltas. Do not accept mastery/due-date movement as an expected “provenance fix.” Shadow work must leave the source
copy's hash unchanged (`docs/algorithm-change-playbook.md:38-53`). Owner-vault evaluation requires a separately
authorized task; none is part of this design pass.

## 6. Build steps, each reviewable on its own

1. **Pin the boundaries.** Add the F2/F3 real-door and transitive-race tests beside the existing minimal cases;
   retain predecessor characterizations. Inventory all producers that can claim complete provenance and all
   callers of the late closure helpers. Record fail-first output using fakes. Confirm the integrated predecessor
   and reserve the tag/migration numbers.
2. **Add durable storage, inert.** Migration, raw role, guarded keys, output references, SQL store, AD access
   classification and synthetic fixture. No serving behavior changes. Add conflict, rollback and fence tests.
3. **Build the common capture operation.** Typed fragments, closure traversal, identity validation, canonical
   hashing and named fragments. Add inline/snapshot adapters without enabling successor release. Existing prompt
   bytes must remain equal for the same inputs; identity/version changes must be explicit.
4. **Move the gap reader and drafter.** Carry captures through both kind-selection routes and saved readings;
   make belief publication consume the capture. Remove the successor's late `reading_record` reconstruction.
   Land F2 and retry tests passing under the prepared successor path.
5. **Move diagnosis and grade origins.** Capture transitive C4 dependencies at the input read, bind actual epochs
   on publication, and unify inline/export freezing. Carry captures through delayed jobs and deterministic
   materialization; leave unaccounted tutor/workbench inputs incomplete. Land F3 and closure tests passing.
6. **Historical activation and replay guards.** Legacy decoder, labelled captures, no-context inventory, doctor
   checks and custom activation; guard ordinary replay against inventing raw provenance. Exercise the full walk.
7. **Activate once.** Add the tag/chain/upgrade/test rows and switch the successor to capture-backed release only
   after the adapter inventory and verification are clean. Update pins with explanations, the algorithm record,
   D8 status and ledger entries. This is one behavior landing; earlier commits are inert support, not multiple tags.
8. **Attach EP2.** The packet adapter consumes this capture and links existing payload receipts; no second capture
   implementation. This can land with step 7 or with EP2, since optional audit storage is not the correctness gate.

If intermediate commits are individually merged, keep all new production reads inactive until step 7. Do not
introduce a temporary release flag. Before a vault takes the tag the landing can be reverted; afterwards undo
requires a successor or restoration from a pre-upgrade copy (`docs/algorithm-change-playbook.md:160-168`).

## 7. What reading could not settle

| Unknown | Experiment or check that settles it |
|---|---|
| The unavailable earlier “D8 design pass” | Locate a tracked copy or have the orchestrator supply its text; compare its owner decisions with §8. The available records do not identify its path. Do not search another machine or private notes as part of this task. |
| What occupies `mvp-0.80`, and whether `mvp-0.81` is still free at implementation | Read the integrated chain and upgrade table after that landing. This checkout ends at 0.79. Renumber this proposal before any vault takes it if the slot is consumed. |
| Capture size and read-lock cost with large transitive histories | Generate synthetic C4 chains, shared subgraphs, cycles, many topic names and full exports; measure p50/p95/max capture bytes, node/edge counts, build/insert time and competing-grade latency. Compare with existing context construction. Choose any later optimization from those measurements, not an invented cap. |
| Complete adapter coverage, including Tier-1 and unusual source kinds | Enumerate successful provenance writers and model-context doors in a synthetic integration trace; require each complete successor text to resolve to a capture of the actual sent fragments. Inject an unaccounted fragment and assert incomplete. The table in §2.2 names required doors, not a claim that every source-kind adapter has been implemented. |
| Exact payload availability for nested/corrected calls and snapshot files | Fake transports capture actual sends and file opens. Resolve the linked model receipt and assert byte/hash equality or a truthful missing state. Decide within EP2 whether to extend its existing payload store; never infer an exact old export from current content. |
| Existing exceptional replay branches adding raw causal/provenance rows | Run the §5 live/rebuild matrix with SQL insert guards over the authoritative tables, including a changed live regrade and a deliberately missing raw interpretation. Identify the exact writer before proposing any additional behavior change. |
| How many legacy records could be certified from retained exact payloads | First test a synthetic matrix with complete/partial/missing receipts, original titles, replaced contracts and nested C4. Default remains incomplete. Any later real-vault census is counts-only on separately authorized copies; no historical promotion policy is justified by this reading pass. |

### Status and ledger discrepancies found while reading

- The D8 parent row calls all four “replay gaps” (`docs/reviews/refactor-status.md:91`), while its provenance row
  accurately says “input provenance gaps” (`:95`). F2/F3 are pinned text-release defects; the separate test
  requires provenance-independent arithmetic replay (`tests/test_diagnosis_input_provenance.py:957-1001`).
- The claims row's action label says “Re-anchor claims created after replay materializes state”
  (`docs/reviews/refactor-status.md:94`). The landed behavior instead preserves the original seed and keeps
  non-reanchoring claims from changing existing mastery (`src/learnloop/learner/mastery_seed.py:7-15,84-95`,
  `src/learnloop/substrate/replay.py:411-420`). Its notes
  describe that behavior correctly. The provenance design must not copy the misleading action label.
- This checkout's D8 ledger section contains D8-1, D8-2 and D8-3 only
  (`docs/reviews/refactor-bug-ledger.md:685-691`). No F2/F3 input-provenance rows naming these tests were found in
  that ledger. The reopened findings are documented in the provenance landing at
  `docs/reviews/diagnosis-input-provenance.md:284-294` and in the tests. Add explicit ledger rows at implementation;
  do not claim the ledger currently contains them or change it in this document-only task.
- The strategy's old retired-item prescription says it “needs closures as ledger events”
  (`docs/specs/refactor_strategy_v3.md:330`); the landed choice is an input-set capture, not a lifecycle ledger
  (`docs/reviews/algorithm-mvp-0.66.md:40-44`). The status and D8-2 ledger notes already reflect the actual choice.
- The `text_write_provenance` role comment says replay never reads it
  (`src/learnloop/db/table_roles.py:770-774`). That is true of the tested idempotent path, not an unconditional
  call-graph guarantee: unmatched causal materialization reaches the callback at
  `src/learnloop/db/stores/causal.py:235-244`. Section 5 makes the ordinary-rebuild restriction testable.

## 8. Owner decisions with defaults

| Decision | Default | Consequence |
|---|---|---|
| Q1. Historical records without proven shown names and transitive revisions | Freeze labelled, incomplete reconstructions; preserve original evidence | Some text previously exposed with the old switch explicitly on becomes withheld. Old complete bits are not sufficient proof. No retroactive model calls. |
| Q2. Release policy after verification | The successor tag enables the capture-backed rule; the old switch affects only predecessor tags | One policy above the tag, no new kill switch. Unaccounted producers remain withheld. If the owner wants recording-only first, leave activation out and treat release as a later explicit version decision, not a hidden flag. |
| Q3. Durable input storage and EP2 ownership | One RAW_LEDGER capture, referenced by text writes and EP2; full prompt bytes remain in existing receipt stores | No competing packet/provenance ledgers, no replay dependency on optional audit records. Local learner input names and identities may be retained. |
| Q4. Activation | Custom labelled-reconstruction-then-idempotent-projection activation at proposed `mvp-0.81`, after 0.80 | No intended numerical reinterpretation; full upgrade/rebuild verification still required. Change to whole-vault reconstruction only on demonstrated derived-state need. |
| Q5. Missing mandatory successor capture | Integrity failure requiring a live repair event; never reconstruct during rebuild | Rebuild cannot silently manufacture a trustworthy past. The output may remain stored while its text is withheld. |
| Q6. Limits and payload completeness | Retain the full compact dependency capture; measure before adding limits; report missing prompt/export bytes honestly | No hand-set constants or silent truncation. EP2 can later widen its existing payload coverage without duplicating the input record. |

These are proposed defaults for implementation review, not approvals inferred from this design-writing task.
