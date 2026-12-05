# The capture tag: model-written text is released only by the capture of what its writer was shown

Refactor step D8 provenance, designed in `docs/reviews/refactor-d8-provenance-design.md` (owner defaults Q1 to Q6
accepted 2026-12-03), built in `docs/reviews/refactor-d8-provenance.md`. This tag is `mvp-0.82`, its migration 280 (built as
`mvp-0.80` and 279; renumbered at the merge after TE6's `mvp-0.80` and migration 279 and the workbench fixes'
`mvp-0.81` landed): both numbers appear only here and in the build record.
One constant (`DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION`, read through `learnloop.ai.input_capture.enabled`), one upgrade
row (`ops/upgrades.py`: `legacy_diagnosis_inputs_then_projection`), one test row (`tests/test_upgrades.py`). No kill
switch (owner rule, 2026-11-16). Below the tag every producer, every release decision and every stored byte is the
predecessor's.

## What changes for the learner

Below the tag, chat shows a model-written text (a diagnosis summary, a cause, a belief, a generated topic's name)
only when `diagnosis.chat_shows_recorded_text` is on, and then from a record its writer computed after the model call.
Two histories showed that record can be wrong while it says complete: a generated topic renamed between its record and
the reading that showed the new name (F2), and a C4 history answer regraded between the history read and the freeze
(F3). From the tag the switch no longer decides anything. A text is shown when the input capture its writer froze
before calling the model proves it complete and every input it names passes today's protection; otherwise it is held
back. With the switch at its default, texts that were held below the tag can now be shown; texts the switch released
below the tag are held when their history cannot be proven (Q1).

## What changes at the tag

- **Capture before dispatch** (`learnloop/input_capture.py`, `db/stores/input_captures.py`; adapters for the gap
  reader and drafter, inline and snapshot diagnosis, grading and regrade, joint and offline grading, deterministic
  copies; physical transport requests and corrections). Each invocation's fragments, shown names, dependency closure
  and request hash are frozen in `diagnosis_input_captures` (RAW_LEDGER, append-only, both identities immutable) in a
  short fenced transaction before anything is sent; its output's `text_write_provenance` row references the capture
  (`provenance_version = write_provenance_capture_v1`, inline columns empty and incomplete by construction).
- **Release** (`learner_context.default_provenance`): at the tag the source is `captured_write_provenance`; a row
  speaks only through its capture (a historical row through the capture the activation froze for it). An unaccounted
  producer's inline row is held back.
- **Rebuild**: at the tag `rebuild_all_derived_state` refuses to write a text-write record or an input capture
  (`no_provenance_writes`; the error names the live repair), warns of integrity problems, and still validates every
  capture reference before any projection write. A missing interpretation is never materialized from today's rows.
- **Doctor**: `input_captures:integrity` errors for a capture reference that no longer resolves and, at the tag, a
  mandatory producer's text with no capture. Only a live repair (a re-diagnosis or a re-reading) replaces one.
- **EP2**: `input_captures.packet_detail` is the packet's detail row for one model input; its request is `exact` only
  where a kept receipt holds the captured bytes, else `missing`; snapshot export entries are always `missing`.
- **Paid grades** (`attempts/paid_results.py`, one mechanism for every grading door): a door that names its
  operation keeps each paid result under that operation and the hash of the complete request it paid for (prompt
  bytes, output schema, sample count, model route and generation settings, revision identities). Only a validated
  result awaiting publication is restored, and only by a retry whose request hashes the same. A restored result
  supplies only the model's output: everything the attempt records about the submission (latency, active time,
  admission stamp, instant, priming, coldness, exposure, scheduling) is computed by the retry exactly as for a fresh
  submit; a retry after the answer was shown is primed, and a phone retry records its own latency. A changed request
  never restores the old result (marked superseded) and pays once for its own, kept under its own key. A response
  the door's validation refuses is kept as evidence and never restored; the call fails as before the tag, and how
  often a client retries is the client's. The doors: the practice, phone, workbench, TUI and inline-check submits
  (the submission), `learnloop attempt` (a `cli:` submission, resumed with `--submission-id`), both regrade doors
  (the attempt's grading epoch), the teach-back finish (its conversation), the teacher's lesson checks and probes
  (the answer's attempt) and the offline review (its run's answer). The exam-answer doors, `learnloop
  probe-regrade` and per-sample retention under configured sampling keep nothing yet (ledger D8-38, D8-43, D8-44).

## The activation

In the activation's one transaction (`_legacy_inputs_then_project`):

1. the predecessor's own whole-vault replay, kept, so whatever it still owed is appended as the predecessor appends
   it (on the migration-head fixture: 71 hypothesis versions of old diagnoses and their records, plus the activity,
   calibration and outcome-schema seeds its first rebuild always writes). On a vault the predecessor already rebuilt
   (every vault that took the predecessor's own whole-vault activation) it appends nothing;
2. every text written before the tag frozen once (`db/stores/legacy_captures.py`): certified only from evidence bound
   to the field it proves, else frozen incomplete with each unproven part labelled and the original row kept
   verbatim. A model write needs exactly one retained root call of its own producer (purpose, the owner its row
   names, the output field it stored), whose prompt, read as that producer's structure, shows each topic it names
   in that topic's own title field under a title the topic's certified record wrote (an authored topic's shown title
   is bound to no retained revision, so a write naming one stays incomplete), and each claimed contract revision
   whole in its own answer's one rendered object (the question as presented with the required method's exact
   instruction, the key, every rubric criterion's id, points and text; a revision with fatal errors, or one whose
   object does not show a field, is never established); a grading row needs its own evidence rows to pin exactly
   the contract it claims and no other answer shown; a copy needs every origin certified and its text to be an
   origin's own stored text. Learner text, sources, tutor questions and snapshot diagnoses stay incomplete. Today's
   titles are never read. An attempt no context-bearing write names gets a `no_context_recorded` inventory row;
3. the idempotent projection, whose receipt is the committed predicate.

No model is called. A second run adds nothing. A death at any point rolls everything back with the transaction.

## Deltas

- **Numerical**: none intended and none observed. The predecessor replay in the activation reproduces the predecessor's
  derived state; the projection is the idempotent one. On the head fixture upgraded to the tag, the first ordinary
  rebuild writes no provenance and no other raw row except relabelling each attempt's replay trace with the tag it
  replayed under (six `attempt_debug_payloads` rows, as after every projection-activated tag); the second writes
  nothing raw and derives identical rows.
- **Release**: at the tag, the old switch's state no longer matters; history released by it is withheld unless
  certified; new captured texts are released by their captures.
- **Identities**: the nine pins every tag moves (new-vault manifests and offer identities carry the tag); no other pin.
  The new capture identity's pin was added by the build (`D8-input-capture.capture`).
- **Goldens**: the effective-defaults and placement goldens' tag line; the CLI's `upgrade --to` default; the diagnosis
  journey golden, whose at-tag journeys now record their captures and capture-backed provenance rows.

## Undoing it

Before a vault takes the tag, revert the landing. After, a successor that restores the old behaviour or a restore of
a copy taken before the upgrade (the captures are append-only; the tag never steps back).
