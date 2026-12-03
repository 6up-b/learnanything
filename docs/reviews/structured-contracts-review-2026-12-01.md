# Structured contracts: the review fix round (Dec 1)

The adversarial review of steps 13 and 15 to 21 (2 blockers, 5 majors) and the owner's rule behind it: an answer
that parses but fails a declared predicate is discarded and asked for once more, inside the caller's own budget;
after that the call fails the way it failed before. This round fixes each finding and its class in every adopted
family on the branch (steps 8, 11, 12, 13, 15 to 21), on top of the K9.17 batch's fix round for steps 11 and 13
(merged first: `PaidCalls.call(incomplete="default")`, `structured_contracts.LastAnswer` / `last_answer_or`).

## The four classes and the shared mechanisms

**A. After the correction, the old ending.** A call that ends with a rejected answer in hand gives that answer back
to the caller's own handling (`last_answer_or` raises `LastAnswer`; `PaidCalls.call(incomplete="default")` returns
it), which then does exactly what it did before contracts: default, filter, settle or fail with its own error. The
answer is in hand when the correction was spent (`contract_failed`), not sent for want of a slot or time
(`recovery_refused`, `deadline`), or failed itself: unparsed (`schema_failed`), or cut off, unavailable or over
budget (`correction_failed`, only for a caller that takes the answer back). The correction was the only new request,
so its failure ends where the first answer did before it existed. A cancellation (`AIInterrupted`) is the caller's
own stop and propagates; so does any refusal the caller's own admission raises (protection, state). Families whose
old ending was a failure keep `paid_contracts.failure`.

**B. Predicates no stricter than the old code and the prompt.** Each family's predicate was checked against the
prompt it answers and the code that read the answer before (table below). Two changed: an extra unique project
grade id is accepted (the stage reads only supplied ids), and a teach-back summary owes a point or quote only when
the transcript holds the learner's own words (`router_teach_back.learner_spoke`: a nonblank opening explanation or
answered follow-up; every list is "up to" its limit).

**C. Reuse never pays.** `PaidCalls.call` reuses a saved answer (checkpoint, else completed receipt; a correction's
receipt is found through the contract that names it) through the caller's own `validate` alone, never the contract.
The teach-back summary's saved checkpoint, the offline drafts' saved draft (its probe id kept) and the prerequisite
pipeline's saved draft go back to their pre-adoption handling. The figure prefetch judges read the old two rounds'
saved answers free (`PaidCalls.saved_answer`, read only): a valid first answer, else a valid second-round answer;
only a failing first answer with no second one owes a request, the correction, in the second round's slot
(`PaidCalls.call(owed=...)`, never the first prompt again).

**D. A correction is readmitted.** `RecoveryAllowance.readmit` runs before a correction is sent (after time and
cancellation, before the budget reserves anything) and raises the caller's own refusal. The shared check is
`learner_protection.readmission`: protection is read before the first request and again before the correction
(`protection_snapshot`: the withheld items with their reasons, the exam and held-out source material they were read
from, and the holds of the attempts a prompt shows), and any difference, or an unreadable read, refuses the
correction with `ProtectionChanged` (an `AIProviderUnavailable`: each family fails as it fails for an unavailable
model). Families whose fresh request reads protection per attempt already met this; families whose fresh request
reads none have nothing to read again.

## Findings

| Finding | Outcome |
|---|---|
| B1 router re-asks resend frozen context | Fixed. `call_llm` reads `router_answer_contracts.readmission` (the card's shown attempts) before its first request on an admitted call and again before a correction; a change fails the component (`FAILED`) with no resend. Decision-level test with five options: `tests/test_router_contract_decisions.py`. |
| B2 saved answers become paid work | Fixed in PaidCalls (all families), the summary, the offline drafts, the prerequisite pipeline and the prefetch judges (legacy rounds included), as in C. |
| M1 retrieval batch loses usable questions | Fixed: `incomplete="default"`; the old filter keeps the covered passages' questions and every supplied passage's progress. The prompt requires questions for each passage, so the predicate stays. |
| M2 extra project grade id re-asked | Fixed: the grade predicate checks missing and duplicate ids only (the stage's own two checks). Closed-book answers keep rejecting unknown ids, as they did. |
| M3 empty project authoring becomes retryable | Fixed: the authoring stage takes `last_answer_or`; an empty batch settles `under_probed` as before, also when the correction is refused or fails. |
| M4 offline draft exhaustion regenerates | Fixed: the last draft is saved as `drafted` under its probe id and goes to the verifier or the exclusion checks; a saved draft is reused as it is. |
| M5 summary exhaustion loses the empty summary; predicate overstates | Fixed both: the clipped summary is saved as before (empty included); no learner words, no owed content; saved and old empty summaries are reused and shown as before. |

Tests the review listed as enforcing the defects, replaced: `test_project_contracts` (empty authoring left pending,
extra grade rejected, refused or failed corrections reported over budget or failed), `test_summary_contracts` (saved
empty summary regenerated, two empty answers saving nothing, old empty summaries hidden from the card, refused or
expired corrections saving nothing), `test_offline_draft_contracts` (saved blank draft regenerated under a new id,
exhaustion as `generation_failed`), `test_retrieval_generation_contracts` (exhaustion and a refused correction
writing no progress). The same class, outside the review's list: `test_path_contracts` (a saved answer bought
again; a refused correction reported capped), `test_compare_contracts` (exhausted, refused, expired or failed
corrections reported as failures, a saved workbench answer bought again), `test_generated_content_contracts` (each
family's exhaustion, refused, expired and failed corrections raising instead of reaching the old handling),
`test_generated_content_checkpoint` (a saved draft refused instead of resumed), `test_router_answer_contracts` (a
refused or spent correction returning no answer). The prefetch double that turned valid when its queue ran dry is
scripted (`test_the_section_judges_answer_is_checked_and_retried_once`).

## Fail-first

The new and changed test files run against the tree before this round's source changes (the K9.17 merge,
2a310d068a): 80 failed, 141 passed. By file: generated content 21 and its checkpoint test 1, compare and workbench
11, project contracts 12, summary 12, paths 4, retrieval questions 3, offline drafts 4, router unit 2 and decision
tests 2 (the failed correction, the protection change; the late correction and a valid first answer pass on both
trees, as preservation controls), prefetch legacy reuse 1, readmission 7 (one of them needs the new snapshot API).
The summary's corrected-before-saving case fails there only for the new `summary_contract` name.

## Per family

Requests are logical operations; each may also make its provider's one schema repair where the transport allows
it (metered PaidCalls routes admit one physical request per operation).

| Step, family | Before adoption, an incomplete answer | After the correction now | Reuse | Readmission | Worst case |
|---|---|---|---|---|---|
| 8, prerequisite draft | returned; creation (a blank field included, SC-25) | the same | saved draft resumes as before | per request (`NoteGate`) | 2 |
| 8, exercise import (admitted) | returned; the import's own error | the same | none at this boundary | the selection's exam check again | 2 |
| 8, passage and selection checks | the check's own `ReaderQuickCheckError` | the same (a refused correction too) | saved check, as before | none read at send (n/a) | 2 (the two-call cap) |
| 11, reading and deliverable paths | defaulted path published | the same (refused or failed correction too) | free, unchecked | reading: shared check; deliverable: its guard per attempt | 2 |
| 12, source comparison | verified and published | the same | free | shared check | 2 |
| 12, workbench check | published | the same | free | none read at send (n/a: the learner's own item) | min(3, session room) |
| 12, method comparison | empty contract | unchanged | free | n/a | 1 |
| 13, project candidates | `under_probed` | the same | completed stages | n/a (the bundle's redaction is fixed at capture) | 2 per stage |
| 13, closed-book, grades, owner grading | the stage's own error, pending | the same | completed stages | n/a | 2 per stage |
| 15, teach-back summary | clipped summary saved (empty too) | the same; no owed content without the learner's words | free | its own checks again (hold, revision, protection) | 2 in 120 s |
| 16, dossiers | facet failed | the same | free | shared check | 2 |
| 16, query rewrite | retrieval fallback | the same | free | n/a (the learner's own question) | 2 |
| 16, listwise coverage | unjudged / failed | the same | free (ledger) | shared check (plus callers' own admits) | 2 |
| 17, prefetch judges | `JudgeUnavailable` invalid_output | the same | free, the old rounds' answers too | per attempt (`revalidate`) | 2 |
| 18, router LLM | parser `INVALID`, component fallback | the same; protection change `FAILED` | n/a | shared check on the card's attempts | 2 (3 with truncation) |
| 19, relatedness | no relationships | unchanged (`contract=()`) | free | no correction | 1 |
| 20, retrieval questions | filtered; covered questions and progress | the same | free | per attempt (`admit`) | 2 per batch, inside 2N |
| 21, offline drafts | drafted; verifier or exclusion | the same, under its probe id | saved draft as before | n/a (offline review reads no protection) | 2 |

## Found by the gate

SC-27: step 18's predicate parsed with the schema's default parser, which reads the request's options; the
follow-up gate's request carries none, so every LLM answer there failed the component
(`test_ro5_landing::test_r5_1_at_the_tag_fg1s_gate_is_the_two_policy_mix_with_its_trace` failed on the branch since
step 18, and passes with the K9.17 sources). Fixed: `call_llm(parse=...)` takes the caller's own parser as the
predicate (`test_the_contract_is_the_callers_own_parser`).

## Judgment calls and what is left

- A failed correction hands back the first answer (provider and budget failures only). This reads "after that the
  call fails the way it failed before" as covering a correction that could not be completed, not only one that came
  back incomplete; a cancellation still stops the call.
- The protection read before the first request costs one `withheld_items` read per call that can correct (router
  LLM calls on admitted runs, listwise, comparisons, reading paths, dossiers). A difference anywhere refuses the
  correction (fail closed), even on an item the prompt does not show.
- Not verified: live billing, crash recovery mid-correction, a prefetch legacy second-round answer (the test covers
  the saved first answer; building the second round's prompt needs a private instruction constant).
- SC-25 (new, open): a blank prerequisite draft still creates a blank-titled concept after its correction, as it
  did before the adoption; settling it as `draft_failed` is an owner decision.
