# Lesson steps in the background (LS): leave a long wait, use the app meanwhile, come back

A lesson turn takes 30 to 83 seconds today, and the whole desktop app waits behind it. This spec makes a lesson step
run in the background, so that (goal 1) the rest of the app is usable while the teacher writes and (goal 2) the
learner can leave a long wait and come back to it, even after LearnLoop restarts. True Cancel comes later, on the
same foundations.

**Review status:** reviewed three times (2026-12-07); the last verdict was "build after these changes", and revision 4
applies them. Revision 5 (2026-12-08, a draft for review) changes LS5 only, after LS5's step 0 (below). Revision 6
(2026-12-09) changed LS6 only, after LS6's step 0, and was reviewed "build after these changes" the same day; revision 7
(2026-12-09) answered it with two options and was reviewed again the same day ("LS6a: build after changes; LS6b: build a
corrected Option B"); revision 8 (2026-12-09, **a draft**) answers that review: LS6a complete and buildable, Option B
corrected to its real shape, Option A corrected as the fallback. The stages are built in order (§14), with
an adversarial review after each stage.

**Status:** revision 5 (revision 4 for everything but LS5); for LS6, revision 8 for LS6a, revision 9.3 for LS6b-1 and
revision 9, a draft, for LS6b-2. LS6b-1 is built on branch `lessons/ls6b`, not landed (record `docs/reviews/lessons-ls6.md`
"LS6b-1: built": migration 285, no tag, no decision changed; the scoped design review's checklist applied, revision 9.1
written first; the implementation review's rework answered by revision 9.2, which shrinks it to captures in their own
transactions, and the verification review's by revision 9.3, which states its limits); LS6b-2 is not built. LS6a landed at `e9feda852b` (merge into main; record `docs/reviews/lessons-ls6.md` "LS6a: built" and its review and
fix rounds: migration 284, no tag, no eligibility decision changed, the exam-Finish defect pinned and ledgered as UX-186
for Q23; **not complete**: the read-it-first prompt, the primed-practice line and §6.4's two attribution counters
(attempts primed by an unopened lesson reply; checks ended on one) are a named follow-up needing their own design, with
the second review's requirements in the record). LS6b: the owner chose Option B on 2026-12-10 (Q16, with Q18, Q19, Q24,
Q26 and Q27 decided); a third design review followed, and revision 9 (§6.1B, §13.8) answers it from LS6b's step 0 census
(record: "LS6b: census", "Revision 9"); LS6b-1 built to revision 9.3 (above), LS6b-2 not built. LS0 and LS1 landed at `d1725e2642` on 2026-12-08 (record:
`docs/reviews/lessons-ls0-ls1.md`). LS1b and LS2 landed at `30e6dec45c` on 2026-12-08 (record:
`docs/reviews/lessons-ls1b-ls2.md`). LS3 landed at `65837ad0f5` on 2026-12-08 (migration 283; record:
`docs/reviews/lessons-ls3.md`). LS4 landed at `59f22d8715` on 2026-12-08 (no migration, no tag; record:
`docs/reviews/lessons-ls4.md`), shrunk after three reviews to the capture plus key-based reuse (restoration by the turn
checkpoint's key "as today"; ledger UX-123, UX-124). LS5's step 0 (the inventory of item writers and adoption paths) is
on branch `lessons/ls5` (record: `docs/reviews/lessons-ls5.md`) and stopped there: §9's two step-0 checks do not hold as
written (writers inside a transaction or under the completion lock when FG1's switch is off; request-thread writers in
flows §6.1 says are not held; a vault open that can neither wait nor keep a snapshot), and the record gives options for
a decision. Revision 5 is the decision drafted from it (below), reviewed "build after these changes" and amended; LS5 as
amended landed at `e286f8248b` on 2026-12-08 (no migration, no tag). LS6's step 0 (the analysis of what the hold protects)
is on branch `lessons/ls6` (record: `docs/reviews/lessons-ls6.md`); revision 6 was drafted from it and reviewed, and
revisions 7 and 8 answer its two design reviews; revision 8 is not reviewed. LS6a is built (above); LS6b
onwards are not built. The text below is the design as written; line references
are at its base, `origin/main` `253a0f832a` (head tag `mvp-0.87`, migration head 282). The owner chose this direction ("Lesson steps:
option A", 2026-12-07) after two designs were rejected in adversarial review. Revision 1 was itself reviewed "rework"
the same day: its staging and most foundations stood, but its presentation-gated exposure (old LS6) changed how
evidence is read everywhere and drew most blockers. Revision 2 keeps the two goals independent of it: exposure stays
at acceptance exactly as on main, and the timing problem is removed at the other end, by holding every
evidence-bearing answer while a lesson step runs (§6). Presentation-gated exposure becomes an optional later stage
(LP, §13.12), with that review's findings as its entry requirements. Revision 2 was reviewed "build after these
changes": revision 3 replaces LS5's item registry with the same exclusion idea (no item write commits while a step
runs, so a step's inventory read at admission is complete), and answers the remaining majors. Revision 3 was reviewed
"build after these changes" with no blocker; revision 4 applies its four majors and one minor exactly: a verified complete
snapshot before the admission drains (§9), nonblocking adoption on request threads (§9), a retryable outcome for
publication at admission (§6.3), an admission handshake for boundary debts (§6.2), and TE8a's dating kept (§6.2).

**What changed in revision 5 (LS5 only).** Revision 4 made the inventory complete by **exclusion**: every item writer
took the lesson lock shared, background writers waited, foreground saves were refused with words, and adoption on request
threads was deferred to a background adopter. LS5's step 0 (`docs/reviews/lessons-ls5.md`) found that exclusion
cannot be applied as written: with FG1's switch off some writers write inside a transaction or under the completion lock;
starting a teach-back, a calibration session or turn, a Reader question or a remint writes an item on the request thread,
so refusing them breaks §6.1's "opening a question is not held"; and a vault open can neither wait nor keep a snapshot. It
also showed that exclusion does not close the harm in its likeliest case: a write held back lands after the step, so after
every display the step makes, which is the same "written after a display" gap that remains anyway. Revision 5 keeps
revision 4's **intent**, that every guard and reveal row of a step reads a complete, current item inventory, and gets it
by **reconciliation**: the step owns one item inventory, read from the files at admission and refreshed (by the bytes'
digests) at each display and accounting boundary, so every item whose file a display's refresh read is guarded and
accounted, whoever wrote it. No item writer is excluded, refused or made to wait; no adoption is deferred. LearnLoop's own
item writes become atomic, and a served probe's question is pinned for redisplay. The draft was reviewed "build after these
changes" (2026-12-08); its findings are settled in §9 as now written and listed in `docs/reviews/lessons-ls5.md`. Changed: §4 item 4, §6.1 (one table row), §6.3 (first paragraph),
§6.4 (one cost bullet), §7.2 (the item-writer and publication rows), §9 (rewritten), §10.3, §13.7 (rewritten), §14,
§17 (Q2, Q6 restated; Q13, Q14 new), §18 (revision 5's rows). Revision 4's §9 text is kept in `docs/reviews/lessons-ls5.md` beside the
inventory that led to the change.

**What changed in revision 6 (LS6 only; draft).** Revision 5's LS6 refused every evidence-bearing answer, on every
surface and host, while a lesson step ran (30 to 83 seconds measured), against goal (1). LS6's step 0
(`docs/reviews/lessons-ls6.md`) traced what that protects: main already decides each answer's exposure inside the answer's
own write transaction, against every reveal row committed before it, and a lesson display commits its reveal rows in the
transaction that makes it visible, so SQLite's single writer orders the two and the later reads the earlier. A display
committed after an answer could not have been seen and does not prime it; one committed before or during its grading
primes it (conservative). The hold does not change the second case in effect (the refused answer, sent again after the
step, is primed by the same display) and loses more cold answers than accepting them does. The one false-cold path is a
same-second pair (the ledger stamps to the second and its readers compare strictly or inclusively). Revision 6 drops the
hold, keeps exposure at acceptance and every other part of §6 (boundary debts, the admission handshake, the vault-wide drain,
the read-it-first prompt, the counters), and adds an ordering repair: a lesson display never commits in the same second as
an earlier answer on an item it accounts. Changed: the status lines, §2.3 (one row), §2.4 (a sentence added), §4 items 1 and 5, §6.1 (rewritten), §6.3 (first
paragraph), §6.4, §6.5, §7.2 (one row, the census sentence), §7.6 (two bullets), §12 (held surfaces), §13.8 (rewritten),
§13.10 (the walk), §13.12 (two phrases), §14, §15, §16 (one reason), §17 (Q1 restated, Q4 extended, Q15 and Q16 new), §18 (two rows, a new one, and LS6's renumbered invariants),
§19 (a paragraph added). Revision 5's text of each is kept verbatim in `docs/reviews/lessons-ls6.md`.

**What changed in revision 7 (LS6 only; draft).** The design review of revision 6 (2026-12-09, "build after these
changes") agreed to drop the vault-wide hold and found, verified in the code (`docs/reviews/lessons-ls6.md`, "Revision
7"): (1) a cold answer whose grading spans a display's commit is **refused** at application by a second eligibility check
(`compute_attempt_application` → `_resolve_attempt_target` → `submit_decision`), so no attempt is written and the paid grade
cannot be used, where revision 6 said it was recorded as primed; revision 5's hold had protected an answer already being
graded; (2) the ordering repair cannot retry inside `_record_reveals` (a nested `atomic()` is a savepoint; `_append`
changes memory before the commit; a probe's own uncommitted attempt would be found; a first-serve claim precedes the
display transaction), its total wait is unbounded, and writing views would meet it on the request thread; (3) independence
and delayed-check exposure read across the learning object; (4) the claim "decided only in the answer's transaction" needs
narrowing and a census of evidence doors; (5) the counters missed refusals that write no attempt. Revision 7 keeps what
stands under any choice (§6.1: no vault-wide hold, lesson answers still lesson mutations, the census, the counters table,
the debts and the drain) and gives two complete options: **A**, application-time exposure with a late-exposure
disposition (the answer and its grade kept as practice) and the ordering repaired at an outermost publication boundary
(not tag-free unless the owner records an exception); **B**, exposure as of Submit with a transaction-assigned sequence on
reveal rows and a cutoff on each answer (one tag, `idempotent_projection`, a migration). LS6 lands in two parts (LS6a
common, LS6b the option). Changed: the status lines, §2.3 (one row), §2.4 (its added sentence), §4 item 5, §6 (heading,
§6.1 rewritten, §6.1A and §6.1B new, §6.3's first paragraph, §6.4, §6.5), §7.2 (one row, the census sentence), §12, §13.8
(rewritten), §14, §15, §17 (Q1, Q4, Q15, Q16 restated; Q17 to Q22 new), §18, §19. Revision 6's text of each is kept
verbatim in `docs/reviews/lessons-ls6.md`.

**What changed in revision 8 (LS6 only; draft).** The second design review (2026-12-09), checked point by point in
the code (`docs/reviews/lessons-ls6.md`, "Revision 8"), found: LS6a had no measurement protocol it could run alone (a
refusal at application rolls back anything written with it; disposition and overlap were mixed in one value; no
admission record, retry identity, unresolved case or exact denominator) and no export contract (`RECEIPT` tables go into
the JSONL by default; `CAPTURE_EXCLUDED_TABLES` is separate); Option B lacked an immutable server-owned submission record
(a self-grade placeholder could carry its freeze's cutoff into an edited answer), one snapshot for its two watermarks,
precedence over later exposure-driven changes to the measurement (a recorded terminal `exposed`, a withdrawal, a retime,
re-teaching), a lower bound that survives out-of-order completion (an exam Finish after a later practice answer), a
recovery that keeps the same operation's cutoff, a classification of retrospective writers (the probe overlap row), a
behavioural reader gate, a rule for routine displays, verdict rows' display order, and allocation at the stores; Option
A's composite was not today's history (routine exposure is retimed, not withdrawn; every unexpired task; the replacement
cold check lost). Revision 8: LS6a gets the measurement protocol (admission and disposition records, overlap facts
apart, durable refusal after rollback, de-duplication, unresolved admissions, the denominator), the export and
preservation contract, the debt drain with its receipts in one transaction, the exam-Finish defect (Q23), copy scoped to
what it produces, a step order and eleven invariants; Option B is respecified (B1 to B14) as two landings (LS6b-1 records
and sequence with the migration; LS6b-2 the decisions with the tag); Option A is corrected briefly and defaults to a tag.
Changed: the status lines, §6 (heading, §6.1, §6.1A, §6.1B, §6.4, §6.5), §13.8, §14, §15, §17 (Q15 to Q22 restated, Q23
to Q27 new), §18, §19. Revision 7's text of each is kept verbatim in `docs/reviews/lessons-ls6.md`.

**What changed in revision 9 (LS6b only; draft).** The owner chose Option B and dropped Option A (2026-12-10). A third
design review of revision 8's Option B found eight gaps, each verified in the code (`docs/reviews/lessons-ls6.md`,
"Revision 9"): (1) LS6b-1's records and the activation contract contradicted each other; (2) the record had no
authoritative identity, payload, application link or relation to LS6a's admission; (3) help is not covered by ordering
three stores; (4) a pending transition had no lifecycle; (5) no compatibility matrix for legacy, shadow and tagged rows;
(6) the allocator's operational contract; (7) classification and export of the completed schema; (8) the reader census
had no completeness check or distinct expected decisions. LS6b's step 0 census (record, "LS6b: census") also found a
fifth exposure ledger (`source_exposure_events`, deletable), a second cold measurement (Check once), a tutor display
written in three commits, and main's question-hint gap. Revision 9 respecifies §6.1B (B1 to B15): an evidence order
without a counter (a statement-level maximum, as `reveal_verdicts.seq` is assigned), one canonical submission record with
its help and application link and a capture version apart from an immutable interpretation, the frozen window with its
anchors and the compatibility matrix, frozen help, holds and entitlement without a pending table, the migration in full,
and a census test with an expected decision per reader class; §13.8 gives each landing's step plan and invariants.
Changed: the status lines, §6 (heading, preamble, §6.1A reduced to a pointer, §6.1B rewritten, §6.3's first paragraph,
§6.4, §6.5), §13.8 (heading, preamble and LS6b), §14, §15, §17 (Q15 to Q19 and Q23 to Q27 restated; Q28 to Q34 new),
§18 (a row), §19 (a paragraph). Revision 8's text of each, Option A's section included, is kept verbatim in the record's
appendix E.

**What changed in revision 9.1 (LS6b-1 only; 2026-12-10, before the build).** A scoped design review of LS6b-1
(record, "LS6b-1: built", the checklist) found that revision 9 did not yet make an inert landing: (1) no failure
contract for a shadow write (a capture or link failure, a trigger or the writer fence could fail an answer, and the
fence's refusal is a `BaseException`); (2) capture ids drawn from `new_ulid()` would shift the router's next decision id
and seed; (3) the allocator's `1 + MAX` had no index for its global maxima; (4) no key recipe for unkeyed practice and
teach-back submissions, lesson-local check references or an edited assessment; (5) LS6a's admission identity and the new
revision identity were not reconciled; (6) "read the fold again" is not a field contract; (7) adaptive difficulty's
second registry (`protected_tables.COLUMNS`) was missed; (8) parent and link integrity, every unique identity's
no-replace guard and the admission's foreign key were missing; (9) the differential proof could pass with a
non-inert landing; (10) the storage cost of full payloads was unstated. Each was checked in the code (record). Revision
9.1 changes only §6.1B's LS6b-1 contract: B2 (the allocator's indexes and SQL shape), B3 (the revision identity covers
the binding; LS6a's admissions), B11 (the static gate's reach), B12 (the DDL as built), B16 (new: the capture contract:
failure, ids, keys, fields, storage) and §13.8's LS6b-1 steps and invariants. LS6b-2's text is unchanged.

**What changed in revision 9.2 (LS6b-1 only; 2026-12-10, after the implementation review).** The implementation
review ("rework") found that a savepoint cannot isolate a capture that joins an answer's transaction (a full disk or an
interrupt makes SQLite roll back the whole transaction, after which the savepoint's cleanup fails and the answer's work
is gone while the call reports success), that a fence check which cannot be answered let the write proceed, that the
revision ignored an inherited default rubric and freeze reuse ignored the assessment, that two capture costs grew with
history (the time anchor's walk and a quadratic help-membership trigger), that one help object mixed values from two
instants, that the census missed readers of run-time tables (one of them adaptive difficulty's row reader, unhidden),
that the proof compared response keys rather than values and lacked journeys, and that capture read the caller's clock.
Revision 9.2 makes LS6b-1 smaller and stricter: **a shadow write never joins an authoritative transaction**. A capture
exists only where it is its own transaction, finished before the answer's authoritative work begins on that connection
(the practice door, the self-grade freeze after its checkpoint commits, teach-back's close, a lesson's check and probe
answers); on a connection already in a transaction it does nothing. Every capture that joined a caller's transaction is
removed and becomes LS6b-2's (exam Next and the CLI's exam answer, the eliciting answer, every historical writer) and so
is every application link: in LS6b-2 the record is authoritative and failing with the transaction is correct. The fence
must answer a clear yes; the revision binds the effective assessment; freeze reuse compares it; each part of a record
carries its provenance; the anchors read are two bounded index lookups, the frontier and the time anchor recorded as not
evaluated; shadow stamps read the system clock. Migration 285 changed (it had not landed): a help row's ordinal below
its record's declared count (a constant-cost membership check), and `anchors_json`. Changed: B4 (the capture column),
B12 (the DDL), B16 (rewritten), §13.8's LS6b-1 part, and LS6b-2's step 2 gains the deferred captures and the link.
Revision 9.1's replaced text is kept in the record's appendix F.

**What changed in revision 9.3 (LS6b-1 only; 2026-12-10, after the verification review).** The verification review
("rework") found the transaction-aborting savepoint and the fail-open fence repaired, and reproduced what remained: on a
connection with Python's `autocommit` attribute set, a capture's commit left its own `BEGIN` open and returned the id of
an uncommitted record; freeze reuse ignored the graded contract and rubric and read every revision under a key; two
error-hunt items alike but for their worked solution had one revision (the trace contract was outside the identity
too); `INSERT OR REPLACE` at a help row's taken ordinal swapped the row; a simulated teach-back's close captured; one
reader of exposure rows kept the place and one census entry misdescribed its reader; a cold task's measurement key was
labelled as read at capture though it is derived from the door's inputs; the fault tests checked a reveal write, not
the whole answer. It also showed limits no bounded change removes (a capture that takes the last pages the answer
needed, a borrowed connection whose cleanup is refused, a transaction-scoped pragma reset by the capture's commit,
timing). Revision 9.3 removes freeze reuse (a self-grade final captures its own record); skips a capture on a
connection not under Python's legacy transaction control; binds the whole item as loaded (deliberately over-inclusive:
any item edit is a new revision); guards both of a help row's unique identities and each ordered table's place; makes
a simulator's teach-back close capture nothing; hides the place in the reading-exposure collectors' reader; labels a
derived measurement key as derived; tests each real fault by continuing the whole answer against the stub; and states
the limits as accepted (B16). Changed: B3's binding sentence, B4 (two rows), B12 (the DDL), B16, §13.8's LS6b-1
part. Revision 9.2's replaced
text is kept in the record's appendix G.

**Built from five reviews.** Design D ("accept, then resume in a job; cancel stops further requests") and design v2
("the whole turn in a job, one lock per vault") were reviewed "redesign" (their notes and stage record are on branch
`ux/cancellable-lesson-steps`, `docs/reviews/ux-cancellable-lesson-steps-design.md` and
`ux-lesson-steps-in-background-design.md`, not on main at this writing). Revisions 1, 2 and 3 of this spec were reviewed
"rework", "build after these changes" and "build after these changes". All five reviews are kept outside the
repository. §3 says what is kept and what is not proposed again; §18 traces every blocker and major of all five to the
section or stage that answers it.

**Depends on:** UX-115 (Close keeps a saved, ungraded answer as an unassessed answer), being fixed now on branch
`ux/cancellable-lesson-steps`; LS3 and LS7 must not land before it.

References are repo-relative. `S` = `src/learnloop/teacher/service.py`, `H` = `src/learnloop_sidecar/handlers/lesson.py`,
`PJ` = `src/learnloop_sidecar/polled_jobs.py`, `LDS` = `src/learnloop/scheduling/lesson_delayed_serve.py`,
`LV` = `apps/learnloop-tauri/src/screens/LessonView.tsx`. Line numbers are at the base commit.

## 1. Standing rules that bind this spec

- **Avoid strictness that starves cold-check data** (the owner's standing lean). §6.4 says what the chosen rule costs
  and why it is small.
- **Proportionate protection** (owner, 2026-10-24): block only on realistic learner-visible harm or unapproved spend.
- **No made-up constants** (owner, 2026-10-24): every bound is a named parameter derived from an existing one (§16).
- **No kill switch** unless argued (owner, 2026-11-16); none is argued. **No shadow stages.** **Persisted meaning**
  changes follow `docs/algorithm-change-playbook.md`; this spec says "next tag" and assigns no number (another session
  may take `mvp-0.88`).
- **Public repository:** no learner data in tests or fixtures; synthetic text only.
- **Never resend a paid request on the learner's behalf.** A second paid call is an explicit act with honest words.

## 2. What exists today (checked at the base commit)

### 2.1 Why everything waits

The sidecar's stdin loop calls each handler inline (`src/learnloop_sidecar/server.py:37-53`); the desktop's Rust client
keeps one mutex across the whole call, one request in flight (`apps/learnloop-tauri/src-tauri/src/sidecar.rs`,
`call_issued_in` from line 219; 16-minute timeout at line 14). A polled job passes both: the starting request answers at
once, the work runs on a thread the context owns, short polls read its state (`PJ:1-30`; the companion's answer already
works so). All three reviews found this sound.

### 2.2 What a lesson step writes, in order

`take_turn` (`S:1142-1205`): load the state; the lesson's spend gate (`S:674-694`); the protection check; `recover`
(an interrupted turn's effects; reads and a visual can call models, `S:1013-1034`); `_finish_topic_requests` (the
resolver may be called, `S:1192`, for `close` too); then the action. A reply journals `learner_reply`, then calls the
teacher. A typed command (*Add t7*, *Library t7*) retrieves or resolves **before** its row is written (`S:1290-1343`).
`answer_prediction` attaches to whatever prediction is open now (`S:1275-1281`). A check answer saves its submission as a
checkpoint (`S:754-761`, a discard then a save), grades, then journals answer, application and `check_result` in one
transaction (`S:1429-1547`). Each teacher call saves its answer in a turn checkpoint after the receipt has finished,
and journals the accepted turn **with its reveal rows** in one transaction (`S:2083-2105`). Every write is its own
transaction, every effect is marked with its turn, and what waits is durable (`_pending_call`, `S:1079-1110`).

### 2.3 Defects on main that this spec fixes

| Defect | Where | Ledger |
|---|---|---|
| Close hides a saved, ungraded answer | `S:1239-1246` vs `S:785-808` | UX-115 (other branch) |
| After an unknown outcome the screen puts the words back although the ledger may hold them | `LV:326-330` | (D §1.7) |
| Saved answers come back with empty fields (`openCheck.submitted` unused) | `S:3394` | (D §1.6) |
| A lesson auto-resumes on mount, buying an uncertain paid request again | `LV:342` | UX-118 |
| Two app instances buy one pending turn twice, each with its own spend reading | `S:581-595` | (reviews 1, 2) |
| An answer (practice, phone, inline check) can commit while a lesson turn runs in another process; its coldness follows the order of the two commits, which is right except when both fall in one second (the ledger's precision: the item's next answer misses the turn's rows) | `serve_eligibility.submit_exposure` vs `reveal_ledger.production_admissibility` | (review 2, blocker 4; §6.1B's evidence order, revision 9) |
| Another process's published check is missing from a turn's guards and reveal rows; a view's probe serve reloads only when the probe's own item is missing | `S:2243`, `LDS:184-221`, `teacher/probes.py:339` | UX-117 |
| An item written or edited during a turn (any process, any writer) is not in the turn's inventory, which is the context's snapshot | `S:2243`, `vault/writer.py:265`, `content/authoring/item_authoring.py:140` | UX-116 |
| `lesson.goal` makes a model call on the serial loop | `H:336-351` | (v2 L2) |
| A polled job whose thread fails to start stays registered | `PJ:339-396` (registration `:365`, spawn `:395`) | (review 2) |
| The close reads partial receipts and probe statuses before its transaction | `S:2737-2750` | (new) |
| A paid answer can be marked finished on its receipt and lost before it is saved: the receipt's finish precedes the save and is itself best-effort; the grader keeps its paid result after the call returns | `ai/transport.py:263`, `ai/structured_contracts.py:454`, `ai/execution.py:681-691`, `teacher/checks.py:262-330` | (review 2) |
| A capture failure loses its type in `_teach_loop`, `_teach`'s `finally` and grading's broad `except`; Stop's fallback closes the lesson on any teacher failure | `S:1667-1690`, `S:1641-1645`, `S:1466` | (review 3) |

### 2.4 Exposure today, and the one assumption that breaks

Every accepted turn writes `tutor_answer` (and `source_review`) reveal rows for each item on the lesson's LOs, in the
turn's own transaction, basis `lesson:<id>` (`source_retrieval/display_accounting.py:158-181`); from TE8a, grader
feedback and a served probe's question likewise (`S:2192-2213`). Every "was the answer shown" reader reads these rows:
`serve_eligibility`, `reveal_ledger.production_admissibility`, `attempts/delayed_check_exposure.py`, the probe answer's
independence, AD's pre-exposure, lesson weight, intervention outcomes. On main the screen shows a turn within
milliseconds of its acceptance, so "accepted" and "shown" coincide. In the background they come apart. Revision 1 tried
to move every reader to "shown"; revision 2 keeps "accepted" and stops answers from being given in the gap (§6).
Revision 7 keeps "accepted" and holds no answer in the gap; how an answer meets a display that commits while it is being
graded is decided as of its Submit (§6.1B, the owner's choice of 2026-12-10).

## 3. The rejected designs: kept, and not proposed again

**Not proposed again:** D's accept/resume split with a step id written into lesson rows; D's in-memory exclusivity;
request-boundary cancellation as the first deliverable; v2's "turn whole and unchanged, no durable additions"; v2's
lock **as a publication gate** (starvation) and its deferred boundaries replayed "as of" a cutoff (backdating);
acknowledgment by "a learner row after the seq at Send"; a completed receipt as proof the answer was saved; revision
1's presentation-gated exposure as a dependency of the goals (deferred to LP); revision 1's "settled prefix" boundary;
revision 2's item registry and its reconciliation writes; revision 2's in-memory owed boundaries.

**Kept, because the reviews found them sound:** the polled-job transport; an independently loaded worker vault; an OS
lock released on process death, never on a timer, re-entrant by explicit token; contended views that write nothing;
every model-reaching action through the job, Close included; atomic journal acknowledgment in a separate outbox; a
durable `started` receipt read as "unknown" (never as proof of a charge); provider work outside transactions with
bounded capture retry and no resend; WORKFLOW classification of the outbox; Cancel optional and later.

## 4. The design in one page

1. **Ownership (LS2).** One `flock` per vault beside the database, released on process death. A lesson step holds it
   **exclusively**. Everything that must not overlap a step holds it **shared**: a boundary, the probe worker's commit,
   the worker's screen job. So no other writer's lesson row commits beside a step, on any process on the machine, and
   two steps never overlap. (Revision 5: item writes are not held; LS5 keeps the step's inventory current instead. Revision 6:
   answers are not held; each is decided at its own commit, §6.)
2. **Durable input (LS3).** What the learner sent goes into an outbox before any work, keyed by a client request id,
   bound to its lesson, reference and revision, validated under ownership, acknowledged exactly in the transaction that
   records it, with text-free tombstones that outlive every run.
3. **Paid results (LS4).** A teacher's or grader's answer is captured in the same fenced transaction that finishes its
   receipt; "outcome unknown" belongs to unresolved logical work, not to old receipts; nothing resends by itself.
4. **A complete inventory (LS5, revision 5).** A step starts from a complete item snapshot and refreshes it exactly (by
   file content hashes) before each guarded display, so every item written before a display, by any thread or process,
   is in that display's guards and reveal rows. Item writers are not excluded. No registry, no reveal row later than its
   display, no migration, no tag.
5. **No answer waits for a step (LS6).** An answer already sent is never thrown away: it is decided as of its Submit,
   on an immutable submission record, with exposure rows and submissions placed in one evidence order (§6.1B; LS6b-1
   records, LS6b-2's tag decides). A
   boundary that meets a step becomes a durable debt drained before any later step's first write; every exclusive
   admission first screens and publishes the vault's due generated checks.
6. Then **LS7** runs every model-reaching lesson action as a polled job (with the minimum desktop wiring to use it),
   **LS8** gives the screen its states, **LS9** (if wanted) adds Cancel, and **LP** (optional, later) is
   presentation-gated exposure. **LS0, LS1, LS1b** fix pre-existing defects early.

## 5. Durable input (LS3)

### 5.1 The table

`lesson_inputs` (role `WORKFLOW`; never cleared by a rebuild, never replayed; added to `CAPTURE_EXCLUDED_TABLES`, so it
is excluded from the dataset JSONL; it is included in database backups, of which the export's `snapshot.sqlite` is one;
read by no rule and by no AD reader).

| Column | Meaning |
|---|---|
| `request_id` | primary key; a ULID the client mints before dispatch and reuses on every resend of the same input |
| `lesson_id` | the lesson; for an opening, the id minted at admission (§10.2) |
| `action`, `ref_json` | the action and its exact reference: `check_ref`, `probe_ref`, `prediction_ref` (the id of the turn that posed the prediction), the offer a typed command names, an opening's entry, LOs and selection |
| `based_on_seq` | the revision: the lesson's last row the screen had shown when the learner pressed Send |
| `replaces` | a `returned` request this input replaces, if any |
| `payload_json` | the learner's words; released per §5.4 |
| `input_hash` | hash of lesson, action, reference, revision and payload: the same id with another input is `request_reused` |
| `state` | `pending`, then one terminal: `journaled`, `done`, `settled`, `returned` (§5.3) |
| `disposition`, `result_turn_id` | the refusal code for `returned`; the lesson row the terminal state names otherwise |
| `admitted_by`, `created_at`, `resolved_at` | the sidecar run that admitted it (a `pending` row of a gone run is orphaned); instants |

### 5.2 Validation under ownership

The input is checked inside the job, holding the exclusive lock, before anything is consumed:

- **Referenced actions** (`answer_check`, `answer_probe`, `answer_prediction`, `teach_anyway`, a typed command) must
  name exactly the open check, probe, prediction, preparing probe, or unsettled offer; otherwise `returned` with
  `stale_check`, `stale_probe`, `stale_prediction`, `stale_offer`. `answer_prediction` gains `prediction_ref`, so an
  answer typed against prediction P1 in one window can never attach to P2 opened by another.
- **Free replies and commands** must be based on the lesson's latest learner-visible row (a teacher turn, a check
  result, a probe served, a close): if newer output exists past `based_on_seq`, the input is `returned(stale_revision)`,
  and the screen shows the new output with the words back in the box (*The teacher said something new. Read it, then
  send your message again.*). This is how "the learner sees intervening output before continuing" is enforced.
- **Control actions** (`stop`, `close`, `resume`) are not bound to content; `close` from Today needs no revision.

### 5.3 Every action's resolution

`journaled`: the input itself is recorded in a journal row. `done`: a control action, naming the durable row its work
produced. `settled`: the lesson already holds exactly this input or decision (same reference and text, or the offer
already settled), naming that row; decided by exact identity, never by "a later row". `returned`: the input cannot be
used; the code says why. Each terminal state is written **in the transaction of the row it names**.

| Action | Success | No-op | Refused | Interrupted |
|---|---|---|---|---|
| `reply` (words) | `journaled` (`learner_reply`) | — | `returned` (empty, `probe_open`, `stale_revision`, lesson closed) | `pending` |
| `reply` (*Library t7*) | `journaled` (`library_lookup`) | `settled` (offer settled) | `returned(stale_offer)` | `pending` (the retrieval ran or not) |
| `reply` (*Add t7*, *Skip*) | `journaled` (`topic_requested`, `topic_declined`, or `topic_refused` when the resolution changed: the command was consumed) | `settled` | `returned(stale_offer)`; an outage of the resolver: `pending` | `pending` |
| `answer_prediction` | `journaled` (`prediction_answer`) | — | `returned(stale_prediction)` | `pending` |
| `answer_check` | `journaled` (the answer row, in the grade's transaction) | `settled` (this text already answered under its attempt) | `returned(stale_check)`; grading failed: `pending`, submission saved, Submit resends the same id | `pending` |
| `answer_probe` | `journaled` (`probe_answer`, in `record_answer`'s transaction) | `settled` | `returned(stale_probe)`; grading failed: `pending` | `pending` |
| `stop` | `journaled` (`learner_stop`) | — | `returned(lesson_closed)` | `pending` |
| `teach_anyway` | `done` (`probe_retired`) | — | `returned(stale_probe)` | `pending` |
| `resume` | `done` (the accepted turn, or the close, it produced) | `done` (nothing pending: names the lesson's last row) | `returned` (code) | `pending` (text-free; the lesson's own state offers *Continue*) |
| `close` | `done` (`close`) **and**, in the same transaction, the request that saved an ungraded submission `journaled` (the unassessed answer row, UX-115), and every other pending input of the lesson `returned(lesson_closed)` | `done` (already closed) | — | `pending` |
| `open` | `journaled` (the lesson row and its `open` turn) | `settled` (`lesson_exists`) | `returned` (code) | `pending`, found vault-wide (§5.5) |

The service receives an `intake` handle (`acknowledge(connection, state, row_id)`, `settle`, `done`); each site in the
table calls it. No lesson row gains a key, so no transcript, prompt, checkpoint key or identity pin moves.

### 5.4 Retention

- **Payloads** are released (set NULL) only when the input is `journaled` or `settled` (the journal holds the words),
  or when the learner explicitly discards it, or when a replacement naming it in `replaces` is itself `journaled`.
  Rendering returned words in a box never releases them. A `returned` or `pending` row keeps its words across crashes.
- **Tombstones** (terminal rows with no payload: id, lesson, action, state, result row, hash, times) are kept
  indefinitely; they are about a hundred bytes per input, and they are what makes a retry of a lost response exact
  after any restart or from another instance. No run prunes them.
- The export: excluded from the dataset JSONL; included in database backups, as `lesson_turns` is. Main's saved,
  ungraded answers (`lesson_answer_submission`) are in the exported `model_work_checkpoints`; Q8.
- The migration-head fixture gains the table **empty**, asserted by a test.

### 5.5 Reconciliation and resending

**Same id only for unresolved work.** A request id is resent only while its row is `pending` (its work never reached a
terminal state). A `returned` input sent again after the learner reviewed or corrected it is a **new** request: a new id,
the current binding (reference, revision), and `replaces = <old id>`; the old payload stays until the replacement is
`journaled` or the learner discards it (§5.4).

| Situation | What the screen does |
|---|---|
| Leaving the screen, the job running | Today and the lesson show "the teacher is writing"; on return the screen attaches by `request_id` |
| A lost response | `lesson.step_job(request_id)` answers from the job or the outbox row; new words are never sent |
| `pending`, no live job (a failure before journaling, or an orphan after a restart) | the words in the box: *This didn't reach the lesson. Send it again?*; Send resends the **same** id after validation (§5.2); never sent by itself |
| `returned` (including `stale_revision`) | the words in the box with the refusal's line; Send mints a new id with `replaces`; *Discard* releases the old payload |
| An opening `pending` with no lesson row (died during its resolution) | `lesson.pending_inputs` is vault-wide: Today shows *A lesson you started didn't open: "…"* with *Start it again* (same id) or *Discard* |
| The same id with another input | `request_reused` |
| Two windows | each clears only on its own ids' terminal states |

## 6. Answers during a step (LS6; revision 8 for LS6a, revision 9 draft for LS6b): LS6a landed; LS6b is Option B

Revision 5's §6 (the hold), revision 6's (each answer decided at its own commit), revision 7's (two options) and revision
8's (LS6a buildable, Option B corrected, Option A as the fallback) are kept verbatim in `docs/reviews/lessons-ls6.md`.
**LS6a** (§6.1) is built and landed. The owner chose **Option B** for LS6b on 2026-12-10 and dropped Option A (§6.1A is
a pointer to its kept text). Revision 9 (§6.1B) answers the third design review from LS6b's step 0 census. §6.2 and §6.3
are unchanged but for one reference.

**What LS6 removes:** nothing. Main has no implemented answer hold (revision 5's hold was never built; no `step_running`
exists in the code), so dropping it removes no protection. On main today a desktop answer and a desktop lesson turn cannot
overlap only because the sidecar's loop runs one request at a time; LS7 ends that, which is why LS7 needs LS6b.

### 6.1 LS6a: what is built now, under either option

**6.1.1 No vault-wide hold; lesson answers stay lesson mutations.** No answer workflow outside a lesson takes the lesson
lock; a step's admission never waits for an answer; ordinary contention (SQLite's writer, the completion lock, the vault
mutation lock) is untouched. `lesson.turn`'s `answer_check`, `answer_probe` and `answer_prediction`, from any window, take
the exclusive lock and pass LS3's stale-reference and idempotency checks, as built.

**6.1.2 Accounting at publication, and old lessons.** Newly published lesson content has its required accounting
committed no later than its publication: an accepted turn and a built figure always; grader feedback and a probe's first
serve for lessons opened at the open-lessons tag (`OPEN_LESSONS_ALGORITHM_VERSION`, `mvp-0.87`). Redisplays account
nothing. A lesson opened below that tag keeps main's behaviour (feedback and first serves unaccounted,
`service._display_account` returns None; no partial receipts). LS7's job state carries no result text before its
publication commits (an LS7 invariant).

**6.1.3 The evidence-door census** (step 0 re-checks it; LS6-3 fails on an unclassified door):

| Door | Evidence | Exposure decided today |
|---|---|---|
| Practice, Check once, cold and delayed checks, the inline check, pads, the workbench, the phone host, the TUI, the CLI, diagnostic probes, placement | a new attempt through `_apply_attempt_in_transaction` (the only new-attempt insertion path) | at the door before grading (`_resolve_attempt_target`: `auto_primed_draft`, `submit_decision`, which can refuse), and again inside the application transaction (`auto_primed_draft`, `primed_if_exposed`, and `compute_attempt_application` → `_resolve_attempt_target` → `submit_decision`, which can refuse: the **late refusal**); a draft already primed stays primed; verdict knowledge frozen at the door's `stamp_watermark`; a failed ledger read admits. The CLI's `validate_attempt_draft` preflight runs before the answer is typed and is not a submission |
| Exam Next | an immutable saved answer (`queue_exam_answer` refuses replacement text) and its asynchronous grade | nothing |
| Exam Finish | one attempt per answer, each in its own transaction | window bounded at each answer's own application instant |
| Teach-back grading (pad teach-back included) | one attempt for the transcript | at application |
| Self-grade | the freeze fixes the trace and its own-disclosure exemption; the final submission is the attempt | at the final application; an edited trace loses the exemption (`reveal_ledger.serving_draft`) |
| A lesson's check and probe answers | attempts inside the step; probe independence and its retrospective overlap row in `probes.record_answer` | inside the step, after grading |
| Eliciting repair answer | a causal report with stamped independence | read, then insert (made one transaction by LS6a, 6.1.6) |
| Regrades, adjudications, replay, rebuild | existing evidence | historical priming and knowledge kept |
| Imports and exam seeding, sims, measurement corrections, self-report | historical attempts | bounded windows at their own instants |

**6.1.4 The measurement protocol** (`attempts/cold_outcomes.py`, new). It changes no eligibility decision: under LS6a a
late refusal stays a refusal and is recorded as one.

- **Scope.** A *cold submission* is a submission whose door decision before grading names a cold measurement: a due cold
  follow-up task (`serve_eligibility.COLD_FOLLOWUP_TASK_KINDS`; the task the decision's `task_ids` name) or a ready
  generated delayed check on the item (`delayed_check_exposure.answer_exposure`'s check identity). Its **measurement key**
  is `followup_task:<id>` or `lesson_delayed:<lesson>:<node>:<purpose>`.
- **Admission record** (`cold_submission_admissions`, append-only): written by the door, in its own short transaction,
  after the payload is final and before grading starts, at the door's first decision of a real submission (never the
  CLI preflight, never replay, never a regrade): `id`, `submission_id`, `payload_hash` (the hash of the learner trace the
  door will grade), `practice_item_id`, `measurement_key`, `door` (practice, inline, pad, workbench, phone, TUI, CLI,
  probe, placement), `decision` (`admitted` or `refused_before_grading`, with the refusal reason), `seen_reveal_ids_json`
  (the ids of every reveal row, ledger and verdict-stream, the decision's read returned for the item and its learning
  object: exposure provenance by row identity), `reveal_watermark` (the verdict watermark the draft carries),
  `admitted_at`. Unique on (`submission_id`, `payload_hash`, `measurement_key`): a resend of the same submission with the
  same words inserts nothing (`INSERT OR IGNORE`) and its later decision attaches to the first row; changed words are a
  new admission.
- **Disposition record** (`cold_submission_dispositions`, append-only, one per admission, unique on `admission_id`): the
  terminal disposition, kept separate from the overlap facts.
  - `disposition`: `attempt_recorded` (with `attempt_id`) or `refused_at_application` (with the refusal reason).
    Whether the attempt then answered its measurement cold is not stored here; the report reads it from the measurement's
    own ledger (the task consumed by that attempt, the delayed check answered), so no second source of truth exists.
  - Overlap facts, as separate columns: `late_reveal_ids_json` (rows the application decision counted that are not in the
    admission's seen set: exposure committed after admission, by row identity) and `late_decisive` (whether the decision
    taken on the seen rows alone would have differed; `serve_eligibility.decide` is pure and is evaluated a second time on
    the inputs restricted to the seen ids).
  - **On success** it is written inside the attempt's application transaction (beside `record_attempt_knowledge`), so it
    exists exactly when the attempt does.
  - **On a refusal at application** the application transaction has rolled back. The refusal leaves
    `_resolve_attempt_target` as a typed `EligibilityRefused` (a subclass of `AttemptValidationError` carrying the
    decision; its type and every caller's handling unchanged, its words changed only for a late refusal, 6.1.8), and each
    grading door's outer wrapper
    (`cold_outcomes.track`, around `_complete_attempt_with_agent_fallback`, `complete_attempt_with_ai_required`, the
    deterministic and self-graded doors, teach-back's grading) writes the disposition in a new short transaction on the
    repository after the exception has left every transaction, then re-raises. The agent door's self-grade fallback, which
    meets the same refusal, writes nothing twice (`INSERT OR IGNORE` on the disposition, unique per admission): the first
    disposition of an admission stands, and a later resend under the same admission adds none.
  - **Unresolved:** an admission with no disposition. No sweep writes one (no chosen timeout); the report shows
    unresolved admissions as such, and a later resend of the same submission resolves its admission.
- **The denominator:** admitted cold submissions, that is distinct admissions with `decision = admitted`: accepted
  operations, not delivery attempts (a resend adds none) and not completed decisions (unresolved ones stay in it).
- **Never written by:** replay, rebuild, regrades, adjudications, seeding, sims, the CLI preflight.

**6.1.5 Preservation and export.** `lesson_boundary_debts` is `WORKFLOW` (never cleared, never replayed); the two
outcome tables are `RECEIPT` (append-only, never cleared, never replayed). Database backups (and the export's
`snapshot.sqlite`) keep all three. The dataset JSONL: `WORKFLOW` tables are not exported unless listed as captured, and
`lesson_boundary_debts` is also added to `CAPTURE_EXCLUDED_TABLES` as a second guard (as LS3 did for `lesson_inputs`);
`RECEIPT` tables are exported by default, and the two outcome tables are **exported** (Q27): they hold ids, hashes, row
ids and reasons, no learner words, and they are the measurement the owner's later n>1 contributions need. Rebuild clears
none of them, manufactures no outcome (the writers never run under replay) and drains no debt.

**6.1.6 Boundary debts and the drain** (§6.2, §6.3), with one addition: a debt's drain writes every open lesson's partial
receipt and marks the debt drained in **one** transaction, by `UPDATE … SET drained_at = ? WHERE id = ? AND drained_at IS
NULL`; a competing waiter or admission whose update changes no row rolls its receipts back, so a debt is repaid once. The
screen job's skip, as specified. The eliciting repair answer (`record_eliciting_response`, model-free) reads its
independence and inserts its report in one transaction.

**6.1.7 The exam-Finish defect.** Found while checking revision 6: `serve_eligibility._decide_submit` applies the cold
guard to the item's first due task of any kind whatever the attempt type, and the exam's Finish loop
(`goals/exam_session.finish_exam`) does not catch an application refusal. An exam answer saved at Next, on an item with a
due cold task whose answer a display showed between Next and Finish, makes Finish raise; every retry raises again until
the task expires or a serve withdraws it, so the sitting cannot complete meanwhile. An exam attempt never answers a cold
measurement (`remediation` skips exam attempts), so the guard protects nothing there. **Fix in LS6a** (Q23, default): the
cold-task refusal does not apply to `exam_attempt` and `exam_evidence`; the answer is admitted primed as the ledger says
and claims no task. It changes which answers are admitted, so it needs the owner's recorded defect exception in the
playbook (no history changes: no sitting with such an answer could complete before); without it, it is ledgered and fixed
in LS6b under its tag, with LS6-10 pinning today's refusal meanwhile.

**6.1.8 Learner-facing copy LS6a produces** (and only that): the read-it-first prompt (§6.4); on an attempt primed by a
lesson row the learner had not opened, *Your lesson's last reply covered this answer, so it counts as practice*; on a
late refusal, *Your lesson covered this answer while it was being checked, so it can't count as your check on your own,
and it wasn't recorded.* in place of today's *its answer was shown (…)* (the typed refusal carries the late rows; the text
stays in the answer field as for any refusal: step 0 confirms per surface). Nothing says the learner was shown anything.

### 6.1A Option A: dropped (the owner, 2026-12-10)

The owner chose Option B. Option A's text (revision 8) is kept verbatim in `docs/reviews/lessons-ls6.md`, appendix E,
recoverable if it is ever wanted; nothing below depends on it.

### 6.1B Option B (chosen 2026-12-10): exposure as of Submit (revision 9, draft)

Revision 8's §6.1B is kept verbatim in the record's appendix E. Revision 9 answers the third design review (record,
"Revision 9") and is built from LS6b's step 0 census (record, "LS6b: census", tables 1 to 4, cited here as W, A, R and
L rows). **The owner's decisions (2026-12-10):** an exam answer's exposure is decided at Next (Q18); the same accepted
answer resent keeps its cutoff and an edited one gets a new one (Q19); an accepted answer prevails over a later
exposure-driven withdrawal of its check, while unrelated invalidations still win (Q24); answer displays and help shown
after Submit do not count against that answer (Q26); the measurement records are exported, and the export may carry
learner text (Q27).

**B1. The rule.** An answer's exposure is what had committed when its evidence became final at the server. At that
moment a server-owned, immutable **submission record** is captured in one write transaction: the payload itself, the
assessment it is bound to, the help it had taken, the measurement it was sent for, and its knowledge (an exposure cutoff
in one evidence order, a verdict watermark, and the anchors of its window, B6). Every decision about that answer, when
it is applied and whenever it is read again, reads exposure and help through that record, if the record's
interpretation is `submit_order` (B5). Nothing sleeps, no publication is retried, and no client value is a cutoff.

**B2. The evidence order (no counter).** The ordered tables are those whose rows a later decision compares with a
submission: `reveal_events`, `reveal_judgment_inputs`, `lesson_checks` and `source_exposure_events` (W1 to W16). Each
gains `evidence_seq INTEGER`, unique where not null.

- *Allocation.* A row's place is `1 + MAX` over every `evidence_seq` of the four tables, every recorded
  `evidence_submissions.exposure_cutoff` and every `evidence_submission_applications.applied_position`, computed by a
  subquery inside the row's own INSERT (one SQL fragment owned by `db/evidence_order.py`). *Its shape (revision 9.1):*
  six independent aggregate lookups, each `COALESCE((SELECT MAX(c) FROM t WHERE c IS NOT NULL), 0)` on a column that
  leads an index (the four partial unique `evidence_seq` indexes, whose `WHERE evidence_seq IS NOT NULL` the lookup
  repeats so the planner may use them; `idx_evidence_submissions_cutoff`; `idx_evidence_submission_applications_position`),
  combined by SQLite's scalar `MAX(a, b, c, d, e, f)`, never a union of ledger rows aggregated afterwards. Each lookup is
  an index endpoint read (SQLite's min/max optimization), so an insert costs six index seeks however many rows, placed
  or NULL, the ledgers hold; a test reads the query plan on a vault with a large NULL population. A writing statement takes
  SQLite's write lock before it reads, so places follow commit order across connections and processes; this is how
  `reveal_verdicts.seq` is already assigned, and migration 261's rowid order rests on the same fact (a transaction that
  read before its first write and finds the database changed fails with `SQLITE_BUSY_SNAPSHOT` rather than taking a
  stale place; `Repository.atomic()` begins `IMMEDIATE`, so it never does). It works on
  whatever connection a store is handed (`insert_check` and `record_input` take a connection; `insert_reveal_event` opens
  the repository's), inside a caller's `atomic()` or not, so no store opens a transaction of its own for it.
- *Rollback.* A rolled-back row takes its place with it; the place may be used again by a later row, and nothing
  committed ever carried it. (A read on the same connection can see an uncommitted row; the protection is that such a
  reader shares the row's transaction and rolls back with it, so no committed record carries a place that was rolled
  back.) Places follow commit order across transactions and insertion order within one; a savepoint rolled back inside
  a transaction frees its places for the transaction's later rows.
- *Deletion.* `source_exposure_events` rows are deleted with their source (`Repository.delete_source_artifact`). Because
  recorded cutoffs and application positions are in the maximum, a deleted row can never free a place at or below one a
  record has seen; a place above every record is harmless to reuse.
- *A cutoff* is the same maximum (without the `+ 1`), read inside the capture's `BEGIN IMMEDIATE`, beside
  `MAX(reveal_verdicts.seq)` (the verdict watermark).
- *Preservation.* Places are row data: a database backup and the export's `snapshot.sqlite` keep them; no rebuild
  clears an ordered table or a record; no replay writes an ordered row; there is nothing to repair at open. No JSONL
  import exists (`substrate/dataset.py` writes, never reads); a future import must keep one vault's order or refuse a
  merge.
- *Old writers.* A binary from before the migration still running against a migrated vault writes rows without a place.
  They are read as unpositioned rows (B6, by time), which counts them whenever their stamp says they could have been
  seen: conservative, and only possible for a process that predates the upgrade.
- *Verdicts.* A verdict's display is placed by its judgment input (`reveal_judgment_inputs.evidence_seq`), which exists
  for every `ok` verdict (a display without one is judged `no_input`). A tutor display is three commits (W2's reveal rows,
  W12's input, W14's question): each reveal row counts by its own place, and the verdict replaces the count only when its
  input is inside the window (B8); a display split by a capture is therefore decided by its count, the conservative side.

**B3. The submission record and its identity.** One canonical table, `evidence_submissions` (`RAW_LEDGER`, append-only,
immutable by trigger, writer-fenced), with two children, `evidence_submission_help` (B7) and
`evidence_submission_applications`; columns in B12.

- *The server-owned revision* is (`source`, `submission_key`, `revision_hash`) (revision 9.1: `revision_hash`, not
  `payload_hash`). `submission_key` follows B16's recipe per source (the door's key after `answering_key`, its successor
  key included; the exam answer's persisted id; the teach-back conversation id; the lesson's check reference **namespaced
  by the lesson**; the probe's attempt id namespaced by the lesson; the causal report's id; a historical writer's attempt
  id; and for an unkeyed live invocation a shadow-only identity, B16). `payload_json` holds the evidence-bearing payload
  itself (per source, B16; the learner's text included); `binding_json` holds the assessment (per source, B16: the
  contract version, the digest of the whole item as loaded and of the rubric it is graded by (revision 9.3: any item
  edit is a new revision, B16), the asked criteria, the lesson references). `revision_hash` is SHA-256 over `payload_version`, a newline and the canonical JSON
  of `{"binding": …, "payload": …}`: unchanged words under an edited item or rubric are another revision, so a lookup
  that finds a record has found exactly this payload under exactly this assessment. A new hash with its own tests,
  never the disclosure trace hash and never LS6a's `payload_hash`.
- *LS6a's admissions* (revision 9.1). LS6a's admission identity (`submission_id`, `payload_hash` = the trace hash,
  `measurement_key`) and its de-duplication do not change. An admission row names a record
  (`evidence_submission_id`) only when the call that **creates** that admission captured one; an admission that already
  existed (a resend) is returned unchanged and is never taken as the acceptance of the record the resend captured
  (whose words may match while its declarations differ); admissions written before migration 285 stay NULL (they are
  append-only). LS6b-2's `submit_order` admissions use a domain-separated identity in the same TEXT column
  (`revision:<revision_hash>` in `payload_hash`), so a legacy admission keyed by its trace hash and a tagged one keyed by
  its full revision can never collide; no migration is needed for it.
- *Changed words under an old key* are a new revision: a new record with its own cutoff, decided like any submission.
  Every idempotency mechanism stays keyed as today: at most one attempt per key (migration 053's index), so the first
  revision applied owns the key, and every other revision of it is superseded. A resend whose key already has an
  attempt is answered by `_cached_submission` exactly as today and captures nothing (Q31): the edited text never gains a
  record or a cutoff.
- *Capture versus acceptance.* A record is a capture. An **accepted** submission is a record whose door decision
  admitted it: for a measured submission, LS6a's admission row with `decision = admitted` naming the record
  (`cold_submission_admissions.evidence_submission_id`). Only an accepted record is entitled to its measurement (B9); a
  freeze or capture that no decision admitted reserves nothing.
- *Recovery.* The capture's first act is the lookup of its revision; a found record keeps its cutoff, watermark, anchors
  and help, and no exposure is read afresh. The application still checks every unrelated invalidation (the item, the
  binding, the task's expiry, the episode).
- *Application link.* `_apply_attempt_in_transaction` (and the causal report's insert) writes
  `evidence_submission_applications` in the application transaction: the owner, the record, the interpretation, and
  `applied_position` (the order's maximum then). It is the one place a later reader finds an attempt's record.
- *Regrades, adjudications, replay, rebuild* read the link and never capture, re-anchor or allocate.

**B4. Where each source captures** (census table 2):

| Source | Capture | Payload | Transaction |
|---|---|---|---|
| Practice door (desktop, phone, inline, pad, workbench, TUI, CLI, empty stuck; A1 to A8) | `_resolve_attempt_target`'s first door decision under `cold_outcomes.track`, after the draft is final and before grading; never at the CLI preflight or a draft save | the composed trace, attempt type, declared stuck and "I don't know", the presentation ids | its own short `atomic()`, before the admission |
| Self-grade freeze (A9) | the freeze RPC, before the key is shown | the trace | its own `atomic()` |
| Self-grade final (A10) | a practice-door record of its own, beside its freeze's (revision 9.3: no reuse) | as the practice door | as the practice door |
| Exam Next, the CLI's exam answer (A11, A12) | LS6b-2 (revision 9.2: their writes are the answer's own transaction, which a shadow write never joins) | the answer | `queue_exam_answer`'s / `record_exam_answer`'s `atomic()` |
| Teach-back close (A14), early finish included | `finish_teach_back`, after the transcript is rendered, before grading; a simulator's close captures nothing (revision 9.3: every simulated source is LS6b-2's) | the transcript and the asked criteria | its own `atomic()` |
| A lesson's check and probe answers (A15, A16) | in the step, at the answer's acceptance, before grading | the answer | a short `atomic()` under the lesson lock |
| Eliciting answer (A17) | LS6b-2 (revision 9.2: its one transaction is the answer's) | the response | the same |
| Historical writers (A18) | LS6b-2 (revision 9.2: at application, inside the application's transaction) | the attempt's answer | the application transaction |
| Regrades, replay, rebuild (A19, A20) | never | — | — |

An empty or placeholder submission and "I don't know" are immutable answers like any other; a later edit is a new
revision.

**B5. Capture version and interpretation.** Two separate, immutable columns.

- `capture_version` names the capture contract (fields, canonical payload, help rows). It changes when capture changes;
  no decision reads it.
- `interpretation` names how every decision reads the submission: `legacy` (main's rules, exactly), `submit_order` (B6
  to B9), or `historical` (main's bounded window at the writer's own instant; absorbs by time; never raises the
  frontier, since such a writer's instant can be earlier than its application). It is chosen at capture from the tag
  the capturing process writes under (the writer fence's binding): live sources at or above LS6b-2's tag write
  `submit_order`, below it `legacy`; historical sources always `historical`. The writer fence's trigger on the record
  and the link refuses a process that loaded the vault below the tag after the vault was upgraded, so no stale process
  captures `legacy` after activation.
- **A record's presence never selects anything.** Readers ask the attempt's link for its interpretation; no link (an
  attempt from before LS6b-1) is `legacy`.
- **LS6b-1** captures `legacy` and `historical` only. `stamp_watermark` keeps today's separate read and stays
  authoritative; the record's own watermark is shadow. Under `submit_order`, the draft's watermark is the record's.
- **Upgrade-straddling cases.** An exam answer staged at Next before LS6b-1 has no record and is applied `legacy` at a
  Finish after activation; one staged during LS6b-1 has a `legacy` record and is applied `legacy`; one staged after
  activation is `submit_order`. A freeze captured `legacy` is not reused by a final submission after activation: the
  final submission is captured anew (`submit_order`, its own later cutoff; the own-disclosure exemption still follows the
  trace hash). A grading in flight across activation, and a recovery resend after it, apply by the record's
  interpretation (`legacy`). A teach-back conversation is captured at its close, so by the tag then. A regrade or a
  rebuild reads the attempt's own interpretation.

**B6. The window, and the compatibility matrix.** A `submit_order` record S freezes: `C` (exposure cutoff), `W`
(verdict watermark), `f` (`finalized_at`), and three anchors read in the capture transaction from the item's links:
`F` = the largest `C` among the item's `submit_order` applications (the frontier); `A` = the largest `applied_position`
among its `legacy` applications (attempts applied by live doors from LS6b-1 on); `T` = the `created_at` of its latest
attempt that has no link or a `historical` one; and `P` = the `created_at` of its latest attempt of any kind (in the
vault's attempt order), for unpositioned rows.

*Submit's window* (R1, R2): a positioned row counts when `evidence_seq ≤ C`, `evidence_seq > max(F, A, 0)` and, if `T`
exists, `created_at > T`; a positioned routine display when `evidence_seq ≤ C` and its coverage holds at `f`
(`created_at ≥ routine_covered_from(f)`), whatever attempts came between, as today. An unpositioned row counts by main's
rule with `P` as the last attempt and `f` as the upper bound (`P < created_at ≤ f`, a linked post-attempt row in `P`'s
second included); an unpositioned routine display by its coverage at `f`, up to `f`. A verdict row when its input's
place is `≤ C` (an unpositioned input: `displayed_at ≤ f`) and its `seq ≤ W`. The own-disclosure exemption is
unchanged. *Every other reader of class SUB, OWN or HIST* (B11) replaces only its upper bound (positioned rows `≤ C`,
unpositioned `≤ f`) and its knowledge (`W`) and keeps its own lower bound (the check's commitment, the source attempt,
a lifetime), except a lower bound defined as "the item's last attempt", which becomes the anchors above. One helper,
`attempts/evidence_window.py`, holds the Python and SQL forms and `for_attempt(connection, attempt_id)` (None for a
`legacy` or unlinked attempt). A `submit_order` decision considers only the measurement its record bound at capture
(`measurement_json`, B9): a task created or falling due after the capture is not this answer's.

| Row | Answer `legacy` (no record, or `legacy`) | Answer `submit_order` | Answer `historical` |
|---|---|---|---|
| unpositioned (written before the migration, or by an old binary) | main's rule | by time: after `P`, at or before `f` | main's bounded rule |
| positioned, committed before the capture | main's rule (by time) | counts in `(max(F, A), C]` and after `T` | main's bounded rule |
| positioned, committed after the capture (during grading or later) | main's rule (counts if committed before the read) | **never** | main's bounded rule |
| verdict | the draft's watermark (today) | input place `≤ C` and `seq ≤ W` | main's |
| help | today's fold and refold | the frozen help (B7) | today's |

*Live and rebuild* read the same stored `C`, `W`, `f`, anchors and interpretation; rebuild never recomputes an anchor
from today's ledger. The frontier and anchors a *future* capture takes are read then from the links. The review's five
cases: a tagged answer reading NULL-place rows (by time, row 1); a pre-tag answer reading rows placed during LS6b-1
(main's rule, column 1); a tagged first answer after an old attempt absorbed earlier exposure (`T` or `A`); a pre-tag
staged answer completed after activation (B5, `legacy`); regrading an old answer after activation (its own
interpretation). Out-of-order completion: an exam answer finalized at 10 and applied after a practice answer at 11
reads `(its own anchors, 10]`; the frontier stays 11 (monotone, a maximum). Overlapping submissions both count the rows
committed before each one's capture: each was sent after them.

**B7. Help.** Frozen, not ordered (help is shown by updates of `help_assists.shown`, counted from `question_events`, and
folded at the door and again in the application, census R4, R5).

- *Representation.* In the capture transaction the door's whole fold is computed (keyed, keyless and held windows; the
  client's authored and declared hints; worked help; question hints): its scalars in `help_json`, and every counted id
  in `evidence_submission_help` (`help_kind` `help_assist` or `question_event`, `counted_as`). Membership is decided under
  the capture's write lock: a row is shown at capture or it is not; no second-precision comparison.
- *Application* (`submit_order`): the draft's help is the record's; `hint_fold.refolded_draft` leaves it unchanged; the
  attach functions (`attach_keyed`, `attach_keyless`, `attach_held`) attach exactly the frozen `help_assists` ids.
- *Help shown after capture* is neither counted nor attached; it is **carried** (Q29). The next `submit_order` capture
  on the item also counts: keyed `help_assists` rows on the item, shown and unattached, whose key already has an attempt
  or whose revision was superseded; keyless rows in its session, shown and unattached, requested after the item's
  latest attempt in the session that has no `submit_order` link (every row a `submit_order` answer counted is attached
  to it, so being unattached is what marks a row as carried); held workbench rows as today (they stay held until an
  attempt attaches them); and the hint-equivalent `question_events` on the item, by the window rules,
  created after `T` and counted by no applied `submit_order` record on the item. The last rule also closes main's
  question-hint gap for tagged answers (census table 3; Q34 for older ones).
- *Later readers* (R15) read a `submit_order` attempt's help from its frozen rows.

**B8. Verdicts.** `verdict_stream_row` and its SQL twins (`verdict_given_items`, `shown_before_sql`'s verdict branch)
carry their input's place. A `submit_order` read applies both filters (input place within the window, verdict `seq ≤
W`) and keeps the verdicts' replacement semantics; a verdict that does not apply leaves its display to its count rows.

**B9. Precedence and lifecycle** (Q24). An accepted `submit_order` submission is **entitled** to the measurement its
record names when its admission says `admitted`, it has no disposition and no application, and its key has not been
applied by another revision. Entitlement is the answer's own frozen decision, so both knowledge dimensions are already
in it. No pending state is stored: each writer re-evaluates entitlement inside its own write transaction over immutable
rows, so nothing is deduplicated, released or swept, a restart reads nothing new, and no rebuild runs these writers.

| Measurement and writer (census L) | Closure to new submissions | The accepted answer | What ends a hold or the entitlement |
|---|---|---|---|
| Cold follow-up task, exposure- or attempt-driven withdrawal (L2; L3, Q28) | the serving build's decision still reads the exposure now (the item served as practice, the task withheld) | the withdrawal is **held**: `withdraw_cold_measurement`, inside its transaction (it already re-reads the task there), writes nothing while an entitled submission exists | the answer applies (consumes the task, L5) or is refused (its disposition): the next serving build decides as today; the task's `expires_at` (L4's sweep, right-censored as today); the episode closed, the item retired or edited, the binding stale (L13); another answer consumed the task. A task with no `expires_at` (only older rows) is never held |
| Cold follow-up task, retime (L1) | applied at once | its record binds the task as due at `f`; the application claims that task if it is still open and unexpired at `f`, whatever `not_before` now says | as above |
| Generated delayed check (L6, L7, L8) | applied at once: `exposed` and the withdrawal, each writer reading the exposure **inside** its transaction (the worker and the door move their read) and storing the causes in the event's `detail` (row ids with their places, check ids, verdict ids) | answers cold when its frozen window shows no exposure: `answer_exposure` evaluates the answer on that window and ignores a recorded `exposed` whose causes all lie outside it; the check's readers (`lesson_delayed.state`, `lifecycle`, `forecast_report.resolve_lesson_check`, lesson weight) read "exposed, then answered by an entitled attempt" as answered | another attempt answered first (the first answer at or after `ready` wins, as today); content gone; a **screen's** `exposed` (L9, a verdict of the committing lesson's screen, not row exposure: it still wins) |
| Check once (L11, L12; Q32) | the decision at serve, as today | settlement reads `check_once_at_attempt` on the attempt's frozen window | as today; `mark_released` on an administration whose answer is in flight is held like a task's withdrawal if it can happen (step 0 reads it) |
| A lesson's check and probe answers | the lesson lock serializes the lesson's own writers | re-teaching by another lesson is a placed `lesson_checks` row, outside the window if after `C` | — |

**B10. Retrospective writers.** The probe's overlap row (W9) is measured and inserted at the probe answer's acceptance,
before its capture (model-free: the lesson's taught text against the item's key), so it lies inside the answer's
window. A settled self-grade disclosure (W7) restates displays W6 already placed: its later place is harmless. The
comparison's forward stamp (W11) stays for the time readers; places make it unnecessary for `submit_order` reads.

**B11. Readers: the census, its completeness and the expected decisions.** The classes are the census's: **SUB**
(R1, R2, R3, R6, R7: switch), **HELP** (R4, R5: switch), **OWN** (R8 to R12: upper bound switches), **HIST** (R13 to
R18: switch for a `submit_order` attempt; R18 per Q33), **LIVE** (R19 to R24: never switch), **REC** (R25: LS6a's
records, unchanged in meaning).

- *Completeness* (`tests/test_lesson_steps_ls6b_census.py`, static): an AST scan of `src/` for the census's search
  tokens (the exposure and help tables, `evidence_seq`, the reader helpers, the lifecycle writers) maps every enclosing
  function to an entry of `READERS` (class, decision, expected-decision case); an unclassified function fails, a
  classified one that no longer exists fails. In LS6b-1 it also fails on any function outside the capture modules that
  reads the new tables or `evidence_seq`. *Its reach (revision 9.1):* strings are resolved through module-level
  constants (`f"SELECT * FROM {INPUTS}"` is a read of `reveal_judgment_inputs`), module-level SQL is scanned as well as
  functions, `SELECT *` over an ordered table or the admissions counts as a read of the new column unless the function
  hides it (`evidence_order.hide`), every caller of a capture function is a classified source, and the draft's
  `evidence_submission_id` is read only by the link writer and LS6a's admission writer. Legitimate infrastructure
  readers (the schema's role registry, the two AD registries, the writer fence's registry, the dataset export and
  backups, which walk every table) are listed by name, not by pattern. Mutation self-tests prove the gate detects an
  aliased read through a module constant and a decision branching on the draft's record id.
- *The behavioural gate* (LS6b-2): one fixture, with exposure rows before Submit, during grading (committed by a child
  process) and after application, stamped in one second, a verdict on each, a re-teaching check, a routine display, help
  requested before and shown after Submit, an exam answer applied after a later practice answer, a legacy attempt and an
  unpositioned row. Each case is built so that the late row is **decisive** (the expected decision differs when the
  filter is removed):

| Class | Case | Expected decision |
|---|---|---|
| SUB R1, R2 | before-Submit exposure under the threshold, a display during grading that crosses it, a due cold task | admitted cold, the task consumed; the next submission primed |
| SUB R3 | a generated check, a display during grading | answered cold; the next serve finds it exposed |
| SUB R6 | a Check once, a reveal on the learning object during grading | satisfied |
| HELP R4, R5 | a hint requested before Submit and shown during grading; a hint-equivalent question during grading | the answer's `hints_used` excludes both; the next answer counts both |
| OWN R8 to R12 | a display during grading on the learning object | the production independent |
| HIST R13 | the same, then the cold task's final receipt | no hard contamination from it |
| HIST R14 to R17 | the same | the attempt resolves its lesson check; its question hints, assistance class and context exclude it |
| LIVE R19 to R24 | the same display, read by the next serve | counted: the next cold-check serve defers or withdraws, exam material excludes the item |
| REC R25 | the same | no late rows recorded (no late refusal exists) |

- *Mutation self-tests:* the window helper's filter removed for one Python reader (submit), one SQL reader
  (`shown_before_sql` in lesson weight), the help fold and the withdrawal hold; each makes a named case fail.
- *Live and rebuild:* every SUB, OWN and HIST case is asserted live and after a rebuild.

**B12. Storage (LS6b-1's migration, as built: revision 9.3), roles, AD classes, export.** The DDL of
`migrations/285_evidence_order_and_submissions.sql`, its two writer-fence triggers abbreviated. In LS6b-1
`evidence_submission_applications` has no writer (revision 9.2): LS6b-2 writes it inside the application:

```sql
-- One evidence order for exposure rows, and the record of what each submission was when it became final at the server.
--
-- The successor of 284 (boundary debts and the cold-submission receipts).
--
-- evidence_seq (reveal_events, reveal_judgment_inputs, lesson_checks, source_exposure_events): a row's place in the one
-- order a submission's exposure cutoff is compared with. It is one more than the largest place used so far, counting
-- every recorded cutoff and application position as used, and it is assigned inside the inserting statement, which
-- holds SQLite's write lock before it reads, so places follow commit order across connections and processes. A
-- deleted row can never free a place at or below one a record has seen, because recorded cutoffs and positions stay in
-- the maximum. NULL: written before the order existed (or by a binary from before this migration), read by its stamp.
-- The partial unique index makes each place unique and lets the allocator's MAX be an index endpoint read.
ALTER TABLE reveal_events ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_reveal_events_evidence_seq ON reveal_events(evidence_seq) WHERE evidence_seq IS NOT NULL;
ALTER TABLE reveal_judgment_inputs ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_reveal_judgment_inputs_evidence_seq ON reveal_judgment_inputs(evidence_seq)
  WHERE evidence_seq IS NOT NULL;
ALTER TABLE lesson_checks ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_lesson_checks_evidence_seq ON lesson_checks(evidence_seq) WHERE evidence_seq IS NOT NULL;
ALTER TABLE source_exposure_events ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_source_exposure_events_evidence_seq ON source_exposure_events(evidence_seq)
  WHERE evidence_seq IS NOT NULL;
-- The place is a second unique identity on each of these tables: an INSERT OR REPLACE naming a taken place would
-- delete the row that holds it (past the append-only triggers, which REPLACE does not fire) and give its place, one a
-- record may already have seen, to another row. So a place is given once.
CREATE TRIGGER reveal_events_place_given_once BEFORE INSERT ON reveal_events
WHEN NEW.evidence_seq IS NOT NULL AND EXISTS (SELECT 1 FROM reveal_events WHERE evidence_seq = NEW.evidence_seq)
BEGIN SELECT RAISE(ABORT, 'reveal_events evidence_seq is given once'); END;
-- reveal_judgment_inputs_place_given_once, lesson_checks_place_given_once, source_exposure_events_place_given_once:
-- the same trigger on each of the other three tables

-- evidence_submissions (RAW_LEDGER, append-only, new): what a submission was when its evidence became final at the
-- server, kept whole so that a later decision about it can read the same answer, assessment, help and knowledge. One
-- row per (source, key, revision): revision_hash covers the payload and the assessment it is bound to, so changed
-- words, or unchanged words under an edited item or rubric, are a new row; a resend of the same revision finds the
-- row and adds nothing. keyed = 0: an unkeyed live invocation's shadow-only identity, never shared with another
-- invocation. interpretation is how decisions read the submission, fixed at capture by the tag the capturing process
-- writes under (legacy: today's rules; historical: a bounded window at the writer's own instant; submit_order: as of
-- this record), which is why the writer fence guards its insert. exposure_cutoff is the evidence order's maximum and
-- verdict_watermark the largest reveal verdict seq, both read under the capture's write lock; the anchors are read in
-- the same transaction from the item's attempts and their applications, each id paired with its time; anchors_json
-- says, per anchor, whether it was read or left unevaluated (NULL then means unknown, not "nothing to anchor to").
-- help_row_count closes the help membership at capture: each help row takes an ordinal below it.
-- Learner text is in payload_json; exported in the dataset JSONL with the other ledgers.
CREATE TABLE evidence_submissions (
  id TEXT PRIMARY KEY NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('practice_door', 'self_grade_freeze', 'exam_answer', 'teach_back_close',
    'lesson_check_answer', 'lesson_probe_answer', 'eliciting_response', 'historical')),
  submission_key TEXT NOT NULL,
  keyed INTEGER NOT NULL CHECK (keyed IN (0, 1)),
  practice_item_id TEXT,
  learning_object_id TEXT,
  session_id TEXT,
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  payload_version TEXT NOT NULL,
  payload_json TEXT NOT NULL CHECK (json_valid(payload_json) AND json_type(payload_json) = 'object'),
  binding_json TEXT NOT NULL CHECK (json_valid(binding_json) AND json_type(binding_json) = 'object'),
  revision_hash TEXT NOT NULL,
  help_json TEXT NOT NULL CHECK (json_valid(help_json) AND json_type(help_json) = 'object'),
  help_row_count INTEGER NOT NULL CHECK (help_row_count >= 0),
  measurement_key TEXT,
  measurement_json TEXT NOT NULL CHECK (json_valid(measurement_json) AND json_type(measurement_json) = 'object'),
  capture_version TEXT NOT NULL,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  algorithm_version TEXT NOT NULL,
  exposure_cutoff INTEGER NOT NULL CHECK (exposure_cutoff >= 0),
  verdict_watermark INTEGER NOT NULL CHECK (verdict_watermark >= 0),
  frontier_cutoff INTEGER CHECK (frontier_cutoff IS NULL OR frontier_cutoff >= 0),
  legacy_position_anchor INTEGER CHECK (legacy_position_anchor IS NULL OR legacy_position_anchor >= 0),
  time_anchor_attempt_id TEXT,
  time_anchor_at TEXT,
  last_attempt_id TEXT,
  last_attempt_at TEXT,
  anchors_json TEXT NOT NULL CHECK (json_valid(anchors_json) AND json_type(anchors_json) = 'object'),
  finalized_at TEXT NOT NULL,
  UNIQUE (source, submission_key, revision_hash),
  CHECK ((time_anchor_attempt_id IS NULL) = (time_anchor_at IS NULL)),
  CHECK ((last_attempt_id IS NULL) = (last_attempt_at IS NULL))
);
CREATE INDEX idx_evidence_submissions_cutoff ON evidence_submissions(exposure_cutoff);
CREATE INDEX idx_evidence_submissions_item ON evidence_submissions(practice_item_id, exposure_cutoff);
CREATE INDEX idx_evidence_submissions_measurement ON evidence_submissions(measurement_key)
  WHERE measurement_key IS NOT NULL;
CREATE TRIGGER evidence_submissions_no_update BEFORE UPDATE ON evidence_submissions
BEGIN SELECT RAISE(ABORT, 'evidence_submissions is append-only'); END;
CREATE TRIGGER evidence_submissions_no_delete BEFORE DELETE ON evidence_submissions
BEGIN SELECT RAISE(ABORT, 'evidence_submissions is append-only'); END;
-- REPLACE can bypass delete triggers when recursive_triggers is off: every unique identity is guarded.
CREATE TRIGGER evidence_submissions_no_replace BEFORE INSERT ON evidence_submissions
WHEN EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.id OR
 (source = NEW.source AND submission_key = NEW.submission_key AND revision_hash = NEW.revision_hash))
BEGIN SELECT RAISE(ABORT, 'evidence_submissions identity is immutable'); END;
-- writer_fence_evidence_submissions_insert: the writer fence's standard insert trigger on evidence_submissions (as migration 281's)

-- evidence_submission_help (RAW_LEDGER, append-only, new): the help a submission had taken when it became final, by
-- row id, so an application can attach exactly these rows and a later answer can count what came after. Written with
-- its record in one capture and never later: each row takes a distinct ordinal below its record's help_row_count, so
-- once the declared rows exist no row can be added, and checking it costs one lookup of the record per row.
CREATE TABLE evidence_submission_help (
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
  help_kind TEXT NOT NULL CHECK (help_kind IN ('help_assist', 'question_event')),
  help_id TEXT NOT NULL,
  counted_as TEXT NOT NULL CHECK (counted_as IN ('hint', 'worked', 'held', 'primed', 'none')),
  PRIMARY KEY (submission_id, help_kind, help_id),
  UNIQUE (submission_id, ordinal)
);
CREATE INDEX idx_evidence_submission_help_row ON evidence_submission_help(help_kind, help_id);
CREATE TRIGGER evidence_submission_help_no_update BEFORE UPDATE ON evidence_submission_help
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help is append-only'); END;
CREATE TRIGGER evidence_submission_help_no_delete BEFORE DELETE ON evidence_submission_help
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help is append-only'); END;
-- Both unique identities: the row's help and its ordinal (REPLACE at a taken ordinal would swap the row in place).
CREATE TRIGGER evidence_submission_help_no_replace BEFORE INSERT ON evidence_submission_help
WHEN EXISTS (SELECT 1 FROM evidence_submission_help WHERE submission_id = NEW.submission_id
 AND ((help_kind = NEW.help_kind AND help_id = NEW.help_id) OR ordinal = NEW.ordinal))
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help identity is immutable'); END;
CREATE TRIGGER evidence_submission_help_closed BEFORE INSERT ON evidence_submission_help
WHEN NOT EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.submission_id AND NEW.ordinal < help_row_count)
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help membership is closed at capture'); END;

-- evidence_submission_applications (RAW_LEDGER, append-only, new): which record an attempt or a causal report was
-- applied from, written in the application's own transaction; applied_position is the evidence order's maximum then.
-- A later reader finds an attempt's record here, and a future capture reads the item's frontier and anchors from here.
-- An application must agree with its record (owner kind, item and interpretation), so no application can carry
-- another record's anchors. owner_id names no foreign key: a regrade or a replay re-applies attempts in place, and the
-- link must outlive any such rewrite.
CREATE TABLE evidence_submission_applications (
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  owner_id TEXT NOT NULL,
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  practice_item_id TEXT,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  applied_position INTEGER NOT NULL CHECK (applied_position >= 0),
  applied_at TEXT NOT NULL,
  PRIMARY KEY (owner_kind, owner_id)
);
CREATE INDEX idx_evidence_submission_applications_position ON evidence_submission_applications(applied_position);
CREATE INDEX idx_evidence_submission_applications_item
  ON evidence_submission_applications(practice_item_id, interpretation, applied_position);
CREATE INDEX idx_evidence_submission_applications_record ON evidence_submission_applications(submission_id);
CREATE TRIGGER evidence_submission_applications_no_update BEFORE UPDATE ON evidence_submission_applications
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications is append-only'); END;
CREATE TRIGGER evidence_submission_applications_no_delete BEFORE DELETE ON evidence_submission_applications
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications is append-only'); END;
CREATE TRIGGER evidence_submission_applications_no_replace BEFORE INSERT ON evidence_submission_applications
WHEN EXISTS (SELECT 1 FROM evidence_submission_applications WHERE owner_kind = NEW.owner_kind
 AND owner_id = NEW.owner_id)
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications identity is immutable'); END;
CREATE TRIGGER evidence_submission_applications_own_record BEFORE INSERT ON evidence_submission_applications
WHEN NOT EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.submission_id AND owner_kind = NEW.owner_kind
 AND interpretation = NEW.interpretation AND practice_item_id IS NEW.practice_item_id)
BEGIN SELECT RAISE(ABORT, 'an evidence submission application must agree with its record'); END;
-- writer_fence_evidence_submission_applications_insert: the writer fence's standard insert trigger on evidence_submission_applications (as migration 281's)

-- The measured admission names the record its creating call captured (NULL for an admission written before records
-- existed, for a resend's existing admission, and when the capture was skipped). Set only at insert: the table is
-- append-only.
ALTER TABLE cold_submission_admissions ADD COLUMN evidence_submission_id TEXT REFERENCES evidence_submissions(id);
```

Revision 9.3's DDL changes: the help rows' replace guard covers their ordinal identity as well as their help (an
`INSERT OR REPLACE` at a taken ordinal under another help id swapped the row), and each ordered table refuses a second
row at a taken place (`*_place_given_once`); every table in the migration with more than one unique identity now
guards each of them (the applications have one). Revision 9.2's DDL changes: `evidence_submission_help.ordinal` with `UNIQUE (submission_id, ordinal)`, and the closed
trigger checks `NEW.ordinal < help_row_count` by one lookup of the record (it counted the earlier rows, a cost that grew
with them); `evidence_submissions.anchors_json`. Changes from revision 9's DDL, each from the scoped review: `revision_hash` replaces `payload_hash` and covers the
binding (B3); `keyed` marks a shadow-only identity (B16); `help_row_count` and the `evidence_submission_help_closed`
trigger make the help membership one indivisible capture (no later append); the two global-maximum indexes
(`idx_evidence_submissions_cutoff`, `idx_evidence_submission_applications_position`) make the allocator's lookups
index reads (B2); paired anchor nullability and nonnegative anchors; a no-replace guard on **every** unique identity
(the record's natural key included, so `INSERT OR IGNORE` is never relied on: the capture looks up first); the
application's `own_record` trigger (owner kind, item and interpretation must agree with the record); and the
admission's nullable foreign key.

| Object | Role | Rebuild | AD | JSONL export |
|---|---|---|---|---|
| `evidence_seq` (four tables) | the table's own | not cleared | `metadata` in `column_classes.py` for all four tables, **and** a `value` in `protected_tables.COLUMNS` for `reveal_events`, `reveal_judgment_inputs` and `source_exposure_events` (both registries' completeness tests require it; `lesson_checks` is `DENIED` there, so it has no protected-column entry) | with its table |
| `evidence_submissions` | `RAW_LEDGER` | not cleared, never written by replay | outside `protected_tables.ROLES` (AD reads it not) unless Q33: then `PROTECTED` by item, `payload_json`, `binding_json`, `help_json`, `measurement_json` as `content`, the rest `metadata` | **exported** (Q27: learner text allowed) |
| `evidence_submission_help` | `RAW_LEDGER` | as above | as above; all `metadata` | exported |
| `evidence_submission_applications` | `RAW_LEDGER` | as above | as above; all `metadata` | exported |
| `cold_submission_admissions.evidence_submission_id` | `RECEIPT` (the table's) | not cleared | — | with its table |

The two fenced pairs (`evidence_submissions`, `evidence_submission_applications`, INSERT) are registered in
`writer_fence.GUARDED`. The collection version does not move for added files (migrations 282 and 284 added exported
tables the same way); the build confirms. Backups and `snapshot.sqlite` keep everything. Existing readers that select
`*` from an ordered table or the admissions hide the new column (`evidence_order.hide`), so every existing read returns
exactly the keys it returned before.

**B13. The tag and rebuild.** LS6b-2's tag, `Link(tag, idempotent_projection)`: only new `submit_order` captures change
meaning; `legacy` and `historical` evidence keeps its interpretation, so a vault upgraded to the tag rebuilds the same
state for every attempt applied before it. Goldens: `tests/goldens/effective_defaults.toml`; the upgrade row, its test
row, `EXPECTED_ACTIVATIONS`. Identity pins: none expected (no pin dumps `AttemptDraft`, `EligibilityInputs` or reveal
rows; `evidence_seq` stays out of RA1's `input_hash`; the payload hash is new and has its own tests); confirmed in the
build. LS6b-1 takes no tag: nothing that decides reads its objects (B11's static check, LS6-B5).

**B14. Stages and size** (§13.8). LS6b-1: one migration (four columns, three tables, one column), the order in four
stores, capture at nine sources, the application link, the census test and the differential test; about LS6a's size.
LS6b-2: the window helper, about 40 reader functions in five classes (Python and SQL), the help fold, holds and
entitlement in four writers and three check readers, the probe overlap move, verdict filters, the tag and two fixtures;
about twice LS6a. *Hot path:* each placed insert adds a subquery over indexed maxima; each submission adds one short
write transaction before grading and one link row in its application. That is SQLite writer time, not a policy wait.

**B15. What the learner sees:** nothing new; an answer sent before a display keeps its coldness; the late refusal is
gone for `submit_order` answers. **What B does not fix:** a display committed before Submit but never opened (§6.4);
§9.8; evidence from before the tag; the moment of the press before the request reaches the server; selective veils'
content rules; self-graded scores given after the key is shown (an immutable trace prevents substitution, not
dishonest scoring); external help.

**B16. LS6b-1's capture contract (revision 9.3).** It binds every `legacy` capture; LS6b-2 restates it for
`submit_order`, whose decisions depend on the record and so cannot be best effort. The bar: on connections as
production opens them, a capture never loses, alters or fails an answer through a realistic failure. Contrived
injections and a disk within a few pages of full are the accepted limits stated at the end, not defects.

- *A shadow write never joins an authoritative transaction.* A capture is its own transaction (`Repository.atomic()`
  opened by the capture), finished before the answer's authoritative work begins on that connection. If the connection
  is already in a transaction (an `atomic()`, a pinned connection with work pending), or is not under Python's legacy
  transaction control (its `autocommit` attribute set to `True` or `False`: with `True` the capture's commit would not
  end its own `BEGIN`; with `False` a transaction is always open), the capture does nothing and logs it. Production
  opens every connection under legacy control. Why: a savepoint cannot isolate a failure SQLite turns into a
  whole-transaction rollback (`SQLITE_FULL`, `SQLITE_INTERRUPT`, some I/O errors); the answer's work would be lost
  while its call reports success. So a source whose capture could only be written inside the answer's own transaction
  captures nothing in LS6b-1:

| Source | LS6b-1 | Where its capture runs |
|---|---|---|
| Practice door (desktop, phone, inline, pad, workbench, TUI, CLI, empty stuck) | captures | `_resolve_attempt_target` at a tracked entry point's first decision, before grading: its own transaction; the door is outside any transaction (checked) |
| Self-grade freeze | captures | the freeze RPC, after `patch_checkpoint` has committed: its own transaction |
| Self-grade final | captures as the practice door: its own record, beside its freeze's | as the practice door |
| Teach-back close | captures (a simulator's close: nothing) | `finish_teach_back`, after the transcript is rendered, before grading: its own transaction |
| A lesson's check and probe answers | capture | `service._answer_check` and `probes.record_answer`, before `CK.grade_answer`: their own transactions |
| Exam Next, the CLI's exam answer, the eliciting answer, historical writers (seeding, imports, rung self-report, recall calibration, the simulators, a simulated teach-back's close among them) | **nothing** | deferred to LS6b-2, inside their transactions, where the record is authoritative |
| Application links | **nothing** | deferred to LS6b-2, in the application's transaction |

- *Failure.* Any ordinary failure (any `Exception`) rolls back the capture's own transaction and leaves no record and
  no record id. Each real failure (a full database, an interrupt, a busy database held by another connection) met
  inside the capture is tested by continuing the whole answer on the same borrowed connection: it returns the same
  value, draws the same next authoritative id and leaves every pre-285 table as the same answer with capture stubbed
  out does.
- *The fence: a clear yes or nothing.* Under the capture's lock, `writer_fence.allows_optional_write` asks the
  triggers' own rule; any failure to ask (an interrupted query) is no answer, and no answer skips the capture. No
  refusal is counted or raised, so a capture can never raise `WriterFenceRefusal` where the path had none.
- *Ids and clocks.* Record ids and shadow-only identities come from the capture's own `ids.UlidStream`; the record's
  `finalized_at` reads the system clock, never the caller's (a clock that advances on every read would otherwise shift
  the answer's own stamps).
- *Keys* (`submission_key`, `keyed`): the practice door's key after `answering_key`, or `unkeyed:<stream id>` once per
  tracked invocation; the freeze's `submission_id`; teach-back's `conversation_id`, or `unkeyed:<stream id>` per close;
  `lesson:<lesson_id>:check:<check_ref>`; `lesson:<lesson_id>:probe:<attempt_id>`. A resend of the same revision finds
  its record by one probe of the unique index on (source, key, revision hash) and adds nothing.
- *The revision binds the whole item, deliberately over-inclusively.* `binding_json.assessment` = the digest of the
  item as the vault loads it (every field a grader could read: prompt, expected answer, worked and error-hunt solution,
  trace contract, required method, inline rubric, mode, and every other field) and the digest of the rubric it is
  graded by (`rubric_for_item`: an inherited default rubric included), both by the vault's own content hash; the
  practice door adds the contract version and the graded rubric's digest; teach-back the asked criteria by content
  digest; a lesson's check and probe their lesson references. So **any** edit of the item makes a new revision, even one
  no grader reads, and moving an unchanged rubric from the default into the item is a new revision too. This is
  deliberate: a new revision only ever takes a later cutoff, the conservative direction; "the same effective
  assessment, the same revision" is **not** promised. Hashes identify; they cannot reconstruct an overwritten item.
- *Fields and provenance.* `payload_version` `<source>/1`; `capture_version` `submission-capture/1`. Provenance words:
  `door_decision` (as the door decided it, before the capture), `derived_from_door_inputs` (computed from the door's
  inputs, no later read), `read_at_capture` (read inside the capture's transaction), `door_observation` (what the door
  observed and handed over), `not_evaluated`. The practice door's `help_json` = `door` (its counts and server-fold
  scalars, `door_decision`), `fold_rows` (`read_at_capture`: the fold's own row definition on the capture's
  connection; help rows `hint`, `primed`, `none`), `held_rows` (`door_observation`: help rows `held`, `worked`),
  `question_hints` (`not_evaluated`); a door's count and the rows read later may disagree, and each says when it was
  observed. `measurement_json` = `decision` (`door_decision`: verdict, reason, task ids, instant) and `key`: a cold
  task's key (`followup_task:…`) is `derived_from_door_inputs` (the task the decision answers), a delayed check's key or
  its absence `read_at_capture` (a lookup inside the capture, later than the decision's reads). Other sources:
  `not_evaluated` help and measurement. The draft is never refolded to make a record agree with itself.
- *Anchors: bounded reads only.* `legacy_position_anchor` (an endpoint of the applications' item index) and the item's
  last attempt (one descending step of `idx_practice_attempts_item_created`) are read; the frontier and the time anchor
  would walk the item's linked history under the writer lock and are left NULL, `anchors_json` saying
  `not_evaluated`. Help membership costs one lookup of the record per row.
- *Joining a record to its attempt* (no link in LS6b-1): a practice door's record by the attempt's submission key and
  item; a lesson check's by its lesson and check reference; a probe's by its attempt id in its key; a teach-back's by
  its conversation.
- *Storage.* Full payloads are permanent extra copies (the export carries them twice); no size limit is set; one, if
  ever set, skips observably, never truncates.
- *Accepted limits.* Each is stated, not defended against; none is reached on connections as production opens them
  except (a) on a nearly full disk and (d) as timing.
  - (a) **A capture commits before the answer.** On a database within a few pages of its size limit, the capture can
    take the space the answer needed; the answer then fails with the same disk-full error it would soon have met
    (reproduced: a page cap 40 pages above the file and a 100,000-byte answer, saved without capture, failed with
    capture and left no attempt). No storage budget is kept.
  - (b) **A borrowed connection whose COMMIT and ROLLBACK are both refused loses its pin.** `Repository.atomic()`
    invalidates a borrowed pin whose rollback fails, and the capture swallows the error, so the caller's next use of
    the pin raises (reproduced with an authorizer refusing both statements). The safeguard is right and is kept.
  - (c) **A successful capture resets transaction-scoped pragmas on its connection** (`defer_foreign_keys`, reset by
    any COMMIT). No production caller sets one; a static test fails the day a source does, so this limit cannot become
    real unnoticed.
  - (d) **Timing.** A capture adds one short `BEGIN IMMEDIATE` transaction before grading, its wait bounded by the
    connection's busy timeout (then skipped), and so changes interleavings with background workers and the
    database-version stamps some caches compare. The journeys hold workers still, so they show equal results for that
    controlled execution, not for every schedule; there is no phone-host journey.
  - (e) **`BaseException`s propagate by design** (cancellation, `KeyboardInterrupt`): a capture never swallows one.
  - (f) **Joins are not exact until links exist.** An unkeyed record, and several revisions under one key, cannot be
    joined exactly to the attempt that applied them until LS6b-2 writes the application link.
### 6.2 Boundaries: a boundary that meets a step becomes a durable debt

A TE8a boundary (session end and start, vault open, the day's first plan) takes the lesson lock **shared**,
non-blocking. If no step runs, it writes as today. If a step runs, it inserts a row in `lesson_boundary_debts` (new;
role `WORKFLOW`: boundary, origin, recorded_at, drained_at) and returns. A debt is drained, writing every open lesson's
partial receipt as `write_partial_receipt` does today, by whichever comes first:

- **every exclusive admission**, in any context or process, before its step's first write (§10.3), so no later step can
  overtake it;
- **a waiter** the recording context starts at once (a background job blocking on the shared lock, holding nothing else),
  which drains when the blocking step releases, with no further request needed;
- the next boundary, which drains outstanding debts first.

**The admission handshake.** A failed shared attempt and the debt's insertion are two acts, and an exclusive admission
could fall between them. So both sides take a second, short lock first: `lesson-admission.lock`, an exclusive `flock`
beside the step lock, released on process death. A boundary holds it across "try the step lock shared; on failure, insert
and commit its debt row". An exclusive admission holds it across "acquire the step lock exclusively (bounded by
`admission_wait`); read the debt rows". It is never held across model work, a drain, or anything but those acts plus one
short transaction. **Invariant:** every debt whose boundary failed its shared attempt is committed before any exclusive
admission that acquires the step lock after that failure reads the debts, so that admission's step drains it before its
first write. Order: the admission lock before the step lock, always. A boundary that cannot get the admission lock within
`admission_wait` (only a stuck holder could cause it) still inserts its debt and starts its waiter, so the debt is never
lost; only then can one step overtake it.

The debt lives in the vault's database, so it survives the recording context, a vault switch (drained when the vault is
next open, whose own open is a boundary) and process death; the desktop's next vault open is the fallback after a crash,
not the live guarantee. A lesson closed meanwhile is skipped (its close committed its nodes; the writer refuses a closed
lesson). The receipt's meaning is **main's, unchanged**: what had landed when it is written, each lesson dated from its own
last activity at drain time (`teacher/open_lessons.py:80-107`, TE8a's rule, so no scheduling meaning changes). No cutoff is
reproduced, nothing is backdated, and no boundary reads a live step's partial journal (only a crash can leave one, as on
main).

### 6.3 Delayed-check publication: a critical section at every exclusive admission

Answers are not held (§6.1), and neither is publication (revision 5): a check a serving build publishes during
a step is an item write like any other, so the step's next refresh (§9) takes it up and the step's later displays account
it; an answer to it is decided by §6.1B's rule like any other, and a display made before its publication
cannot have shown it as a published question. TE8a's rule stays as built (a partial receipt's check is claimed only while its lesson's `MAX(seq)` equals its latest
passing screen's turn).

**The drain.** The screen at serve is model-free (`teacher/delayed_generated.py:297-337`, one write transaction). Every
exclusive admission (any lesson, any process), after its complete admission inventory (§9.3) and before its step's first write, runs a
**priority drain** over **all due generated checks on the vault** whose question is written (`ready`, or written and
awaiting its screen at serve), using that snapshot, never a reload of its own. Checks whose generation is unfinished are
left to their job: there is nothing to screen. Each eligible check is **attempted once per drain**, isolated from the
others, with one of three outcomes:

- **published**: screened if it needs one, passed, claimed, its file written (vault lock, then database), and added to the
  snapshot;
- **rejected by its screen**: recorded `exposed`, terminal (a screening verdict);
- **operational failure** (its content or learning object unreadable for the moment, as `_record_content_gone` already
  treats an unsettled file; a file write that raises): nothing is recorded as a verdict; the check stays in its durable
  state (ready, due, unpublished, or claimed and unfiled), which is its retry obligation for every later drain and serving
  build; the failure is logged by id and kind and counted. The admission continues.

Under the exclusive lock no lesson's journal can move, so each screen's turn is still the latest at its claim. **The
guarantee, exactly:** every due generated check whose question is written is attempted at every exclusive admission on the
vault, and when no step comes, at every serving build and screen job; it is published at the first attempt that finds its
content readable and its file writable, unless its screen rejects it. No check can block an admission. A crash between
claim and file is repaired by a later drain or serving build before any later turn, under TE8a's claimed-check rule.

### 6.4 What it costs

- **An answer sent after a lesson display committed but before the learner opened it** is judged against the display's
  reveal rows, so on items the display's text overlaps it counts primed (a cold check's answer is refused before grading,
  or a delayed check is withdrawn) although the display was unseen. Conservative in one direction only. Under every
  option.
- **An answer whose grading spans a display's commit:** with LS6a alone (main's rule) it is refused at application and
  not recorded; under Option B (LS6b-2's tag) it is decided as of its Submit and the display counts for the next answer.
  The learner could not have ignored a prompt here: none existed when they sent it.
- **AD counts a landed node's lesson opportunity** from its receipt even if the reply that landed it is never read (as
  on main when the learner closes the window on a reply).
- **Waiting.** No answer waits for a step, and no step waits for an answer; Option B adds SQLite writer time (one short
  capture before grading, a subquery per ordered insert), not a wait.

**Mitigation.** Today and every practice entry point (Today's practice start, Check once, the phone's queue) show, when
a lesson has a reply the learner has not opened, *The teacher replied in your lesson on X. Read it first?* with *Read it*
and *Practise anyway*. "Not opened" is derived from durable rows: the lesson's last accepted teacher turn is later than
the end of its lesson screen's last foreground interval (`lesson_activity_intervals`). It is a hint, read by no evidence
rule. If the learner practises anyway, the answer is recorded as usual; where it counts primed, the feedback says *Your
lesson's last reply covered this answer, so it counts as practice*, never that the learner was shown it.

**The counters** (LS6a, from 6.1.4's records). Per month: admitted cold submissions (the denominator); among them, by
disposition, attempts recorded (and, from the measurement's own ledger, those that answered it cold), refusals at
application, and unresolved admissions; and, as overlap facts across dispositions, those with late reveal rows and those
where the late rows were decisive, each naming the lesson rows. Separately: submissions refused before grading on a
`lesson:` row; attempts primed by a `lesson:<id>` row of a teacher turn with no later foreground interval of that lesson
before the attempt (a proxy: a foreground interval shows the lesson was opened, not read); and generated or cold checks
withdrawn or recorded `exposed` on such a row before any attempt existed. These count what happened; they do not show
whether text was read, and no acceptable rate has been set. If the before-Submit part grows, LP is its remedy.

### 6.5 Lessons opened before these stages

No option changes a lesson's own accounting tag. A lesson opened at the open-lessons tag (`mvp-0.87`) accounts every
newly published display (6.1.2) and writes partial receipts; a lesson opened below it accounts accepted turns and figures
only and writes no partial receipts, as on main. The evidence order and the submission records are vault-wide from
LS6b-1 on, and decisions read them from LS6b-2's tag on, whatever tag a lesson was opened at. Background execution (LS7) requires LS5, LS6a and LS6b.

## 7. Ownership (LS2)

### 7.1 The lock

`teacher/step_lock.py`: one advisory `flock` on `lesson-step.lock` beside the database, one per database however spelled
(as `attempts/completion_lock.py`), released on close, exit and process death, never on a timer. Exclusive (`LOCK_EX`)
for a step; shared (`LOCK_SH`) for short holders that must not overlap a step but may overlap each other. Holding it is
a token, handed from the admitting request to its job and passed to internal calls (re-entrancy by token: `flock`
excludes separate opens in one process, so the loop and a job exclude each other like two processes). The holder writes
`{pid, mode, kind, lesson_id, request_id, started_at}` into the file, for words only, trusted only after a non-blocking
attempt failed. One per vault (Q3): one learner runs one lesson at a time; per-lesson ownership needs cross-lesson proofs
for a second desk window writing at once.

### 7.2 Who takes it

| Taker | Mode | On contention |
|---|---|---|
| A lesson step: synchronous `lesson.turn` (until LS7), `lesson.step` admission, every action incl. Close | exclusive, bounded `admission_wait` | `lesson_busy`, nothing written |
| `lesson.view` with writes (recovery, `finish_recorded`, a probe serve) | exclusive, non-blocking | the read-only view (§7.4) |
| Answer workflows outside a lesson (§6.1) | **not takers**; a step's admission never waits for one (a lesson's own answers are lesson steps, above) | — |
| Item writers and adoption (§9, revision 5): authoring, edits, generation, imports, publication, the watcher, the phone host's refresh | **not takers**: a running step's next refresh takes their items up (the probe worker keeps its shared hold for its lesson rows, §7.5) | — |
| A TE8a boundary (§6.2); the worker's screen job | shared, non-blocking | a durable debt / re-queued |

A census test lists every caller of `lessons.append_turn`, `_append`, `close_lesson`, `insert_receipt`, and fails on one
outside the protocol; answer writers are not in it from revision 6 (§6.1): §6.1's evidence-door census and LS6-1 and LS6-3 cover them. Item writers are not in it from revision 5 (§9); LS5's static
check is over the step's guarded displays instead (§13.7, LS5-6).

### 7.3 Order

Lesson lock first, then the completion lock and the vault mutation lock in the order the code already uses, then
SQLite's writer last. The acquire asserts it is not inside a transaction, the vault lock or the completion lock. No
model request runs inside a transaction or under the vault lock. The lesson lock (either mode) is held across model
requests, and so, deliberately and unchanged, is `completion_lock` across the post-attempt pipeline's provider-backed
normalization (`attempts/post_attempt.py:126`): that serialization prevents duplicate completion work and stays. `_spent_usd` is read under the exclusive lock. LS2 proves the order over indirect callers (review 3 could not
determine it); until proved it is a requirement, checked by the assertion.

### 7.4 The read-only view

Without the lock a view runs no `recover`, no `finish_recorded`, no probe serve (a ready probe reads *A quick question
is waiting*), and adds `step: {running, lesson_id}`. With it, main's view, its inventory read under the lock (§9).

### 7.5 The probe worker

The probe worker is an item writer: after generation (no lock), it waits for the shared lock, then persists the item and,
in one transaction, its `READY` (with the admission receipt) or `REFUSED` (with the reason) and the generation job's
terminal state. Nothing is owed and nothing is drained, so no outcome can be lost or regenerated after the job is
terminal. If the lesson closed or the probe is no longer preparing by then, the item is retired at once
(`lesson_probe_unused`, `record_ready`'s late path). A process death while waiting leaves the job non-terminal; its lease
expires and it runs again (probes are written on the subscription plan only, so no money). A death between the item's
persist and its `READY` leaves an unserved orphan item, as on main (ledgered).

### 7.6 Where the guarantee holds

- **POSIX hosts** (the platforms the app targets): the guarantee is cross-process.
- **No `fcntl`** (Windows): there is no cross-process ownership. The lock is in-process only, background execution is
  off, and two instances or a second host on one vault can still buy one turn twice, as on main today (answers are
  decided as everywhere, §6.1). This is a scoped guarantee, not a fail-closed one (Q11 asks whether to refuse lessons there instead).
- **The lock file cannot be created or opened**: lesson writers are refused (*Lessons can't be changed on this vault
  right now*); views are read-only; answers are unaffected (revision 6).
- **Synced or network vaults**: `flock` covers one machine's inode; SQLite on such folders is already unsafe. Out of
  scope.

## 8. Paid results (LS4)

### 8.1 The capture contract

A capture is the paid answer, stored restorably, in **the same transaction that finishes its receipt**, with an explicit
writer-fence check in that transaction (receipts and checkpoints have no fence trigger today; the capture writes a fenced
marker or calls the fence's check, so a stale writer's capture rolls back whole). Provider work stays outside it.

| | Teacher turn | Grader (lesson check, probe) |
|---|---|---|
| Envelope | the turn checkpoint (key: lesson, model, exact first prompt, as today), result = the wire turn as returned, `state: retained` | the existing paid-result row (`attempts/paid_results.py`: operation `lesson_check:<attempt>` or the probe's, request hash, binding `run_id`), `state: retained` |
| Validation inside the receipt | the structured contract (schema and `TEACHER_MESSAGE_CONTRACT`) | the response's parse |
| Validation after the capture | `_contract_problem` and the guards, on the restored answer; a refusal discards it (as today) | `_validated` (pure), then `retained` → `validated` |
| Restoration | `_turn_checkpoint(...).fetch()` (as today) | `find_paid` restores `validated`; a `retained` row is validated again (validation is pure) and never re-requested |
| Publication | the accepted turn's transaction discards the checkpoint (moved inside it) | `published` in the check result's transaction (as today) |

On a busy error the job keeps the answer in memory and retries **only the capture transaction**, holding the lock, for at
most `capture_window` (§16). At the bound, or on the fence's refusal, the step ends `result_unsaved` or
`vault_upgraded_while_open`, the receipt stays `started`, and nothing is resent.

**Across an activation** (an upgrade while a step runs), two cases, never one promise: a result **captured before** the
activation survives its refused publication and is reused by the next process when its request identity still matches
(the turn checkpoint's key includes the exact prompt; the grader's request hash includes the revisions); a result
**returning after** the activation is refused at its capture by the fence, so the step ends `vault_upgraded_while_open`,
the work stays unresolved and unknown (§8.3), and only an explicit *Continue* asks again.

### 8.2 Typed failures survive every handler

`ResultNotSaved` (and the fence's refusal, already a `BaseException`) is re-raised before `_teach_loop`'s translation to
`plan_unavailable` / `teacher_unavailable` and **before Stop's fallback close** (a capture failure never closes a lesson
without its recap); through `_teach`'s `finally` (LS1 (d)); and through grading's broad `except` before its translation
to `grading_unavailable`. The unsafe-to-repeat state is read from durable receipts, never from the job's memory.

### 8.3 Outcome unknown belongs to unresolved logical work

**Logical work** is a lesson obligation: a pending call (`_pending_call`), an unexecuted turn, an unfinished topic request,
an ungraded submission, an opening not yet written, each named by the journal row (or outbox request) that opened it.
Every root receipt started inside a lesson action carries `lesson_id` and that work's key in `budget_json` (the existing
annotation mechanism), for every model-reaching phase: teacher, grader, resolver, retrieval reads, figure author; an
opening's id is minted at admission (§10.2). Work is **resolved** by the row that answers it: an accepted teacher turn,
a successful recovery's `turn_executed`, a published grade, a topic row, a replacement that is journaled, or the close.
`continue_note` reads only unresolved work with no step holding the lock: `outcome_unknown` when its latest attempt receipt
is `started`; `may_be_paid_again` when it failed at the transport. A receipt of resolved work stays truthfully `started`
and is never marked completed; it just no longer makes anything unknown. **Legacy rule:** unresolved work with no annotated
receipt since the row that opened it reads `outcome_unknown`. Nothing sends a lesson's request without the learner's act in
that lesson (LS0 removes the auto-resume). A strict "never charged twice" needs provider idempotency; this makes a second
charge explicit.

## 9. A complete inventory (LS5, revision 5)

### 9.1 The harm, from the code

A lesson step's guards and accounting read the step's item map (`vault.practice_items`):

- **The key guard.** `teacher/guards.py` `key_sets` builds the lesson's keys and the vault-wide keys from
  `learner_context.key_book`: each mapped item's `expected_answer`, plus the keys recorded in
  `assessment_contract_versions` and `practice_item_snapshots` (written when an item is presented, and also by the
  scheduler's candidate recording and adaptive difficulty's feature audit). A turn whose displayed text reproduces a lesson
  key is withheld (`_call_teacher`).
- **The reveal rows.** Each newly committed display (an accepted turn, a built visual, a grader feedback, a probe's first
  serve) writes `tutor_answer` and `source_review` rows for the mapped items on the lesson's learning objects
  (`service._record_reveals` → `display_accounting.record_lesson_display`, which measures each current answer against the
  text) in the display's transaction.
- **Shown-item identities.** The close and a partial receipt read which mapped items' *questions* the lesson's text
  reproduced (`delayed.shown_vault_items`): exclusions and frozen identities for delayed-check selection, not answer
  accounting.

So an item missing from the map, or present in an older revision, can be left unguarded (a turn may state its key, when
no recorded snapshot holds it) and unaccounted (no reveal row names it). When the item is later served, its answer **can**
count as cold evidence although the lesson gave the answer, where the other protections do not catch it: the reveal
ledger's topic-wide check (`production_admissibility` reads sibling reveals on the learning object) and a lesson probe's
own comparison with the lesson's taught text (`probes.record_answer`) catch some of these cases. This is UX-116. LS5 adds
no retrospective reveal mechanism; it makes the map each display reads current.

**Where it happens today.** The synchronous `lesson.turn` reads the sidecar context's snapshot (`handlers/lesson.py`,
`ctx.require_vault()`). That snapshot lacks every item a background thread of the same process (the follow-up worker,
synthesis and import jobs) or another process (the phone host's worker, a CLI command) wrote since the context last
adopted the vault's files: adoption is the watcher's request, which the serial loop runs only after the step.

**How likely, one learner, default configuration.** One case is realistic: a practice miss queues a follow-up question
(generate-and-serve is on by default; generation is a model call of tens of seconds) and the learner then opens a lesson
on the same learning object (*Learn it with the tutor*). The question lands during or just before the lesson's first step,
on the learning object being taught; the harm follows only if a turn states or overlaps its answer, the question is later
served and answered, and no other protection catches it. Every other writer needs a coincidence of seconds. LS7 makes
concurrent writes ordinary: the app is usable while a step runs.

**What exclusion would have bought.** Revision 4's lock made a background write that met a step land after the step, so
after every display the step committed: in the likeliest case the follow-up question would still have missed the
lesson's opening turn. A refused foreground save might never have been retried at all. Exclusion did give one fixed
inventory across the whole step and kept an unrecorded old revision's key guarded for the step's length; revision 5
trades both for current observations at each display (§9.5 states what that costs).

**Which later stages depend on LS5.** LS6's admission drain screens and publishes due checks with the admission
inventory (§6.3), so it needs it **complete at admission**. LS7 runs steps while the learner uses the app, so it needs items
written **during** a step to reach the step's later displays. Neither needs writers excluded.

### 9.2 The rule

No new writer gate: no item writer is excluded, refused or made to wait by LS5, and no adoption is deferred. (Existing
locking stays: the probe worker's shared hold for its lesson rows, §7.5; and the synchronous sidecar's serial loop still
runs one request at a time.) Instead:

1. **One step-owned inventory.** At admission the step reads the vault's item files itself (an item-only read, §9.3).
   This inventory is never the sidecar context's snapshot, and it is never written into the context or the database.
2. **A refresh at each boundary.** At each display and accounting boundary of §9.4, the step refreshes the inventory
   once, then passes one fixed view of it through that boundary's guards and its reveal transaction.
3. **No wholesale reload** inside a step or a writing view (§9.6).

A **display**, here, is a newly committed display event (a row that accounts what it shows). Showing again text a
committed display already accounted (the feed, a reopened lesson, a served question shown again) is a **redisplay**: it
reads the committed text, never the live item (§9.7), and accounts nothing.

### 9.3 The inventory

**Entries.** One entry per practice-item file under each subject folder the loader reads items from (every folder under
`subjects/` with a valid `subject.md`, two folders declaring one subject id included; `subjects/<s>/practice-items/*.yaml`,
in the loader's order: folders sorted, files sorted): its path, the SHA-256 of
the bytes read, the item parsed **from those same bytes**, and a status. Parsing goes through the loader's own item parser
(`load_practice_item_file`, whose YAML reader is a parameter) with a reader over the buffered text, the round-trip
fallback included, so no second open of the file can disagree with the digest. A re-read for settlement returns its own
digest with its own item. Because the cache is the step's own and starts from disk, no other code's map mutation can
leave an entry whose digest belongs to one revision and whose item to another (the A→B→A case: a context that replaced
its item with B while the file returned to A).

**Statuses and settlement (per entry, the same at every admission).**

- `current`: the bytes parsed into an item. Settled.
- `invalid`: the bytes did not parse, and an immediate re-read returned the same bytes. Settled: no loader serves it.
- `unsettled`: a re-read returned different bytes, within the bound below.

LearnLoop's own item writes are atomic: `vault/writer.py` `upsert_practice_item` publishes through `write_yaml_atomic`
(a temporary beside the file, `os.replace`), as families and proposal materialization already do. A file read while a
LearnLoop writer replaces it is the old revision or the new one, never a prefix. (`write_yaml` itself still truncates in
place; its other callers write learning objects, concepts, goals, source-set and configuration files, outside this
inventory.) A save by an outside tool that pauses after writing a valid prefix (`expected_answer: sodium` of
`sodium chloride`) parses, and no number of re-reads can tell it from a finished save: that is outside the guarantee and
ledgered (§9.8).

**The item map** (what `vault.practice_items` holds for the step) is built from the entries in the loader's order: each
`current` entry assigns its item to its id, so a duplicate id resolves to the last file in that order, exactly as
`load_vault` resolves it (it records `practice_item:duplicate_id` and assigns). **Path ownership** is the entry's id. An id
that no `current` entry owns any more, but that the step's inventory held earlier (its file deleted, renamed to another id,
now invalid), becomes a **retained revision**: it stays in the key guard's keys and in the reveal accounting of later
displays (a context that loaded it earlier may still serve it), and it is never a candidate (not in the item map, so never
chosen for a delayed check, a forecast, a check allocation or a publication). An id that a `current` entry owns again
leaves the retained set (recovery). A renamed file whose id is unchanged is simply the new owner.

**Admission's complete inventory.** Admission reads every entry; while any entry is `unsettled` it reads those again after
the loader's settle pause (`SETTLE_PAUSE_SECONDS`), within **one** bound for the whole admission, `admission_wait` (§16)
counted from the start of the read. Complete means every entry settled. If the bound passes with an entry still unsettled,
the admission is refused: code `vault_unsettled`, words *One of your files is being saved; try again in a moment.*, no
model request and no lesson effect. The same rule applies to the synchronous `lesson.turn`, an opening, a writing view
(which falls back to the read-only view instead) and, later, LS7's job. Continuing churn on the same file (a sync client
rewriting it) can refuse successive admissions; the words say what to wait for, and the file is named in the refusal's
details.

**Refresh.** At a boundary the step lists the files again and reads each one: an unchanged digest keeps its entry; a new or
changed one is parsed from its bytes and settled within the loader's own retry allowance (`SETTLE_ATTEMPTS` with
`SETTLE_PAUSE_SECONDS`), not the admission's. A changed file still unsettled at that bound keeps its previous entry (its
revision stays current) or, when new, stays out until a refresh reads it whole. A refresh never refuses the step. A file
read as `invalid` moves its previous item to the retained set. A refresh writes nothing anywhere: not the context's
snapshot, not `practice_item_state`, not the database.

**Exactness.** Stated per file: every file the refresh's listing found has, after the refresh, the revision of the bytes
the refresh read from it (or, unsettled, its previous one). A file created after its folder was listed, or changed after it
was read, is seen by the next refresh: these enumeration and read races are in the residual (§9.8). Exactness is about the
local filesystem's contents, not a remote synchronization's completion. No mtime shortcut: a tool can restore an older
mtime after a same-size rewrite, so every file is read at every refresh.

**Cost.** One listing per subject folder and one read and hash per item file, plus a parse per changed file, at admission
and at each boundary. Measured on synthetic files in the stage record; the real-vault measurement (warm and cold, at
admission, per step and per writing view) is `docs/reviews/measure-later.md` item 10.

### 9.4 The boundaries

| Boundary | Code | What reads the refreshed view |
|---|---|---|
| An accepted teacher answer (requested or restored) | `service._call_teacher`: refresh after the answer returns, before `key_sets` | the displayed fields' guards, the logged identifiers' guard, the reserved checks, `_record_reveals` in the accepted turn's transaction. A restored (captured) answer passes the **current** guards: a key that appeared since may withhold it |
| A built visual | `service._visual`: refresh after building, before `lesson_keys` | its guards and its accounting |
| A check's grader feedback | `service._answer_check`: a view read after the grader returns | the feedback's screening, its accounting and the reference's candidates; the answer is graded and applied against a pinned copy of the items read before grading (`apply_attempt` resolves the item through the vault it is given) |
| A probe's grader feedback | `probes.record_answer`, from an answer and from `finish_recorded`'s recovery: a view read after the grader returns | the feedback's screening and accounting; grading and the attempt's application read a pinned copy read before grading |
| A probe's first serve | `probes.serve` for a `ready` probe | the question displayed (pinned on `probe_served`, §9.7) and its accounting, own attempt excluded |
| A withdrawal | `_execute`'s overlap and `_withdraw` | the check's committed solution (no inventory read); the withdrawal belongs to the accepted display, not a second display |
| Check allocation and forecasts | `_forecast` (its own refresh) and `_answer_check` (the post-grading view), each passing one view through `_lesson_shown`'s exclusions and the selection | candidates only (retained revisions never) |
| The close | `_close`: `shown_vault_items`, `commit_checks`, the screen's inputs, the receipt | the current item map; frozen identities already on display records keep their revisions |
| A partial receipt and the generated-check screen | `write_partial_receipt` and the screen's job (`followup_run.lesson_delayed`) each read the items before their write transaction, then read the lesson's state and eligibility again inside it; `displays.screen_exposure` and `screen_inputs` read the view they are handed, never the files | inside a step the step's inventory refreshed; outside one an item-only read of their own every time (§9.3's reader, no refusal: an unsettled file is absent, as a loader omits it), never the host's snapshot, and never while holding SQLite's writer; a served probe whose item that view cannot hold fails the screen closed, recorded question or not (its solution and lineage are only in the item), and that outcome decides nothing (§9.7) |
| A writing view | `view_lesson` → `recover`, `view` → `finish_recorded`, `_view_te2` → `serve` | the same rules when it will account something (an interrupted turn's effects, a ready question's first serve, a recorded answer's owed result); a closed lesson's view or one with nothing owed reads no item files; an admission that is not complete gives the read-only view |

### 9.5 What reconciliation gives, and what it gives up against exclusion

Every display accounts every item whose file the display's refresh read whole, whoever wrote it. Against revision 4: a write
during a step reaches the step's later displays instead of landing after all of them; but an existing item edited during a
step is guarded by its new revision from the next refresh on, and its old key stays guarded only through a recorded
snapshot (`practice_item_snapshots`, `assessment_contract_versions`) or as a retained revision when its file stopped
parsing. One step no longer reads one fixed inventory across grading, guards, accounting and selection: each boundary reads
its own fixed view.

### 9.6 The step's reloads it replaces, and the indirect ones

Direct (13): `service._open_lesson` (after a typed goal created topics), `_take_turn` (after `_finish_topic_requests`),
`_topic_decision` (the view after the vault changed), `_answer_check`, `_withdraw`, `_close` and `write_partial_receipt`
(an item missing), `_close_te2` (an added topic's undo state), `teacher/topics.py` `plan_open` (after creating topics),
`teacher/displays.py` `screen_inputs` and `screen_exposure`, `teacher/probes.py` `serve` and `record_answer`. Items come from
the inventory; a learning object the step created is read by its own file and added to the step's vault; `_close_te2` reads
the created topic's learning-object file for its status (a targeted read, not an item refresh).

Indirect: `_pose_check` → `checks.mint_check_item` → `upsert_practice_item` loaded the whole vault to find the item's
learning object: minting now passes the step's vault (`loaded_vault`) and adds the minted item to the inventory. Topic
creation (`create_lesson_topic` → `goals/goal_lo.create_goal_lo`) keeps its own consistency reads under the vault mutation
lock (a writer's read, not the step's inventory), and returns what it created; its whole-vault state sync becomes a sync
scoped to learning objects (no item is reconciled or deactivated by a topic's creation, so a creation can no longer
deactivate an item its load caught unreadable).

### 9.7 Redisplay of a served probe

`probes.serve` returned the live item's prompt for an already-served probe, and the feed (`_te2_feed_entry`) rendered the
live prompt, while accounting was written only at first serve; an edited prompt was thus shown without accounting. The
smaller fix is chosen: `probe_served` records the question it displayed, and a served probe shown again, and the feed,
show that recorded question (a row written before this change falls back to the item, as before). The generated-check
screen compares its candidate with the recorded question too, but it still needs the probe's item for its solution and
lineage: a probe whose item is gone fails the screen closed. Failing closed decides nothing: the screen records no
verdict, no exposure and no missing check, the generated check stays unserved, and it is screened again (at serve, by every
serving build on or after its date; a closed lesson's written question, by its job whenever the serving build queues it,
with the close's recorded screen inputs read against the items as they are then). Restoring the item lets the next screen
pass or refuse on the real comparison. A probe item deleted for good leaves its lesson's generated checks unserved for good
(ledger UX-127; measure-later item 11). Treating a changed
question as a new accounted display would add a display record and reveal rows at every view that found a change, the
backfill-shaped mechanism §9 avoids. Grading still reads the item as the answer finds it, as on main.

### 9.8 What remains (stated, ledgered)

- **Written after a display's refresh read it.** Accounted only by later displays that account relevant text, never
  against that display: this includes a file created after its folder was listed, changed after it was read, or written
  during the guards and the wait before the display's commit (no time bound is promised). Main's "written after a display"
  (UX-116's remaining form, Q6), narrowed.
- **A valid prefix by an outside tool** (a paused external save) is read as the item; ledgered as UX-126.
- **A file unsettled at a refresh:** its previous revision stands until a refresh reads it whole.
- **Outside the item inventory:** learning-object and source-set files (exam protection keeps its own check,
  `protection_changed`); the database's servable state. An item refresh is not a fresh-vault guarantee: facet aliases,
  learning objects, rubrics and subjects come from the vault the step started with.
- **A step's first reveal row** can fall in the same second as an attempt committed just before the step took the lock
  (main allows the same).

### 9.9 Not gated

Every item writer of LS5's step-0 inventory, the watcher's adoption, the phone host's refresh, vault opens and the MCP
runtime behave as on main (item files are now written atomically). The writers inside a transaction or under the
completion lock (only with `followup.generate_and_serve` off) need nothing: their files are read by the next refresh.

**What is not needed.** No registry, no lock for item writers, no deferred adopter, no refusal of a foreground save, no
reveal row later than its display, no migration, no algorithm tag. LS5 changes no rule: the lesson's accounting already
means "every item on its learning objects"; LS5 makes the map that rule reads current at each display.

## 10. Background execution (LS7)

### 10.1 What runs where

Every `lesson.turn` action that can reach a model is a polled job: `open`, `reply` (and commands), `answer_prediction`,
`answer_check`, `answer_probe`, `stop`, `resume`, `teach_anyway`, `close` (it can reach the resolver, `S:1192`).
Synchronous and model-free: `lesson.view`, `lesson.list`, `lesson.open_lessons`, `lesson.activity`, `lesson.suggestion`,
`lesson.suggestion_respond`, `lesson.pending_inputs`, `lesson.input_release`. New desktop-only RPCs (pinned in
`tests/test_mobile_allowlist.py`): `lesson.step(request_id, …)`, `lesson.step_job(request_id)`. `lesson.turn` stays a thin
wrapper over the same path, waiting inline (tests, the harness). Requires the background capability (POSIX locking), LS5
and LS6. **LS7 lands with the minimum desktop wiring** (the Tauri passthroughs, the client, and `LessonView` sending by
`lesson.step` and polling `lesson.step_job` with today's waiting line), so the new transport is live when it lands; LS8
adds the states and words.

### 10.2 Admission

On the request thread: (1) the handler's no-write checks and owed after-hooks; (2) under the admission lock (§6.2), the
exclusive lock, bounded, and the debt rows read; busy: `lesson_busy`, nothing written; (3) reserve registry capacity and the request id without inserting; (4) write the outbox
row (an opening's lesson id minted into it); (5) register and spawn as one step: if the thread cannot start, both
registry entries are removed (LS1 (a)), the outbox row is `returned(admission_failed)` with its words kept, the lock is
released; (6) the job owns the token from here and releases it in its `finally` after its last write. A death between (4)
and (6) leaves an orphaned `pending` row and an OS-released lock.

### 10.3 The job

First, under the exclusive lock, in §9's order: the complete item inventory (§9.3, the step's own item-only read), the boundary debts read at admission (§6.2), the
priority drain of due generated checks (§6.3), each publication added to the snapshot. Then the handler's body with the intake handle, the token, the lesson annotation, the
receipts owner `lesson.step:<request_id>`, its writer-fence scope from `background_jobs.spawn`, and **its own vault**
(that snapshot), loaded off the loop. The job's result is **job state**,
not a delivery: `lesson.step_job` answers `running` (with `phase` and whether a request was sent), `done` (the lesson
view), or `failed` (the typed error; the plan-first fallback offer relayed once under the action `lesson.turn`, so one
"Use OpenRouter instead" grant covers the lesson). After a restart it answers from the outbox.

### 10.4 After a step, leaving, exiting

After-hooks (a reload when the vault changed or a typed goal opened, the worker's wake, figure prefetch) carry the job's
vault key and epoch and run once on the loop at the next request whose context still has them; otherwise dropped. Leaving
the screen stops nothing. Exiting the app ends the process: the lock goes with it, a `started` receipt stays, an
unjournaled input stays `pending`; the next run shows both. A wedged worker keeps the lock until restart (never on a
timer); after `slow_notice_after` the screen says restarting stops it and the words are kept.

## 11. True Cancel (LS9, later, if wanted)

Cancel refuses the step's **next** model request before it is admitted; it never unsends an admitted request (finished,
paid, kept) and never takes back journaled words. The lesson gate's `admit` takes the job's control lock, checks
`cancelled`, writes `spend_reserved`, returns; Cancel takes the same lock, so after `admit` returns the request is "already
sent; it will be kept". Grading's cancel check moves before its `agent_run` row. Postconditions, each an outage state
*Continue* answers:

| Cancelled | Ledger after | Outbox |
|---|---|---|
| reply or prediction, before the teacher's request | the step journaled, awaiting the teacher | `journaled` |
| any action, during recovery or `_finish_topic_requests`, before journaling; a command before its retrieval or resolution | what recovery committed; nothing of the command | `returned(cancelled)`, words kept |
| check or probe answer, before the grader's request | submission saved, no attempt, no run row | `pending` |
| during the grader's request | grade, application, result as without cancel; the teacher not asked | `journaled` |
| a read follow-up or re-ask not yet admitted | the accepted turn kept; the follow-up owed | `journaled` |
| stop, before the recap | `learner_stop` journaled, lesson open awaiting its recap (Q10) | `journaled` |
| an opening, before its lesson row | no lesson; topics a typed opening's plan created stay, and the words say so | `returned(cancelled)` |
| an opening, after its lesson row | the lesson awaiting its first turn | `journaled` |

## 12. The screen (LS8)

The remade lesson screen's look, no new visual language.

| State | Words | Controls |
|---|---|---|
| Waiting | *◐ The teacher is writing… · Stop waiting* / *This can take a minute or two. You can leave: the reply will be here when you come back.* (likewise checking, planning) | *Stop waiting* |
| Left / back still running / back finished | *The teacher is still writing. Your lesson is on Today.* / the waiting line, attached / the reply in place | — |
| Failed (outage) | as today, with *Use OpenRouter instead* when offered | *Try again* |
| Outcome unknown | *LearnLoop closed while the teacher was working, so it isn't known whether it finished. Continue asks again, which may be paid a second time.* (subscription: *…counts against your plan again.*) | *Continue*, never automatic |
| Reply not saved | *The teacher's reply arrived but couldn't be saved. Continue asks again, which may be paid a second time.* | *Continue* |
| Unsent (`pending`) | §5.5's line, the words in the box | Send (same id), *Discard* |
| Returned / stale revision | §5.2's or the refusal's line, the words in the box | Send (a new id replacing the old), *Discard* |
| Another step running | *The teacher is writing in another lesson* (*another LearnLoop window*)*. You can send this when that's done.* | Send returns when it ends |
| Very long | *This is taking much longer than it should. Restarting LearnLoop stops it; your words are kept.* | *Stop waiting* |

**Reason codes and copy for withdrawn checks** (review 3, minor): a check withdrawn because generated lesson text
overlapped its answer says *a lesson reply covered the answer to this question*, never "the lesson had already shown the
answer" (`LV:110` today), unless the learner had opened that reply; a check refused because accounting was unavailable
says so; a guard failure names its kind (exam material, a check's key), never always "exam". **Keyboard:** *Stop waiting*
right after the waiting line in the tab order; focus to the state's primary on settle; no new shortcut (Q12). **Desk
window:** the waiting line without the link, polling only while live. **Today / Lessons tab:** *· the teacher is writing*,
*· the teacher replied* (the §6.4 derivation), *· needs you* (unknown outcome, unsent words); pending openings (§5.5);
*Close it* hidden while a step runs. **Answer surfaces** (revision 7): no held state; the §6.4 line where an unopened lesson
display primed an answer; under Option B no late refusal exists for a tagged answer, and the cold-check refusal's words
never say the learner was shown it. **Phone:** the
read-it-first prompt; no lesson writer.

## 13. Stages

Each stage lands alone from a clean worktree; per step `scripts/affected_tests.py`'s files, ruff, lint-imports, identity
pins, ratchets, references regenerated; the landing gate before push; an adversarial review after the stage. Lanes:
default (in-process through `server._handle`, `StructuredClientFake` doubles that block on an event), durability/WAL,
subprocess (a second process, or one killed), frontend (vitest, the harness).

### 13.1 LS0: the screen's pre-existing defects

Scope: no auto-resume on mount (`LV:342`), Today's *Continue* only opens; after `outcome_unknown` / `sidecar_timeout` the
words go into a *This may not have been sent* panel (*Send again* / *Discard*), never silently into the box (interim until
LS3); saved answers fill empty fields from `submitted`; withdrawn-check copy per §12. Persisted: nothing; no migration,
no tag. Invariants (frontend): LS0-1 no `resume` without a press, from mount, Today, a desk restore or a suggestion Start;
LS0-2 an unknown outcome never refills the box silently; LS0-3 saved fields fill, typed ones are never overwritten.
Cost: one press after an outage. Review focus: any remaining automatic `resume`.

### 13.2 LS1: the sidecar's pre-existing defects

Scope: (a) `PJ.start` removes both registry entries when its thread cannot start, for every polled-job user; (b)
`_save_submission` in one transaction; (c) `_close` re-reads closed state, partial receipts and probe statuses inside its
transaction; (d) `_teach`'s `finally` chains a cleanup failure instead of replacing the primary one. Persisted: nothing;
no migration, no tag. Invariants: LS1-1 a forced thread-start failure leaves no job or remembered id (default); LS1-2 a
crash between discard and save leaves old or new, never none (default, fault injection); LS1-3 a partial receipt or a
READY committed by another connection before a close is re-listed or retired once (subprocess); LS1-4 a busy usage append
raises the teacher's failure (default). Review focus: that (c) re-reads everything the close decides on.

### 13.3 LS1b: `lesson.goal` off the loop

Scope: `lesson.goal_job`, the goal box polling; it writes what it writes today. No lesson row, no lock. Persisted:
nothing; no migration, no tag. Invariant: LS1b-1 `rpc.ping` and a Today read answer while the resolver is blocked
(default, through `serve()`). Review focus: a vault switch during the job.

### 13.4 LS2: ownership

Scope: §7: the lock with both modes, the takers, the read-only view, `_spent_usd` under it, the order assertion, the
census of lesson writers, the probe worker as a waiting shared holder, the scoped guarantee, `working` on `lesson.list` /
`lesson.open_lessons`. Persisted: the lock file only; no migration, no tag. Invariants: LS2-1 two sidecars resuming one
pending turn send one request, one turn, one reservation (subprocess); LS2-2 SIGKILL of the holder frees the lock at once
(subprocess; never a context drop as a stand-in); LS2-3 a view while another process holds the lock writes nothing, and
the next holder writes the owed result once (subprocess); LS2-4 a probe generated while a step runs commits its item,
`READY` and terminal job state together after the step, once (subprocess); LS2-5 the acquire refuses inside a
transaction, the vault lock or the completion lock (default); LS2-6 without `fcntl` the background capability is off
(default, simulated); LS2-7 an unopenable lock file refuses writers and held requests (default); LS2-8 the census
(static). Cost: a second lesson waits; probe commits wait. Review focus: writers outside the census; the order over
indirect callers; the token handoff.

### 13.5 LS3: durable input

Scope: §5 whole; `lesson.turn` takes `request_id` and the exact references; `lesson.pending_inputs`,
`lesson.input_release`; the screen's app-level map replaces LS0's panel. After UX-115 and LS2. Persisted: **migration**
(`lesson_inputs`, `WORKFLOW`, `CAPTURE_EXCLUDED_TABLES`, the empty-fixture assertion, earlier migrations' added-object
sets); the submission record gains `request_id`. Tag: none (transport state). Invariants: LS3-1 the input is in the outbox
before any model request of its action (default); LS3-2 each row of §5.3's table, for success, no-op, refusal and an
injected crash before and after the named row's commit (default); LS3-3 the same id twice: one row, one request; another
input: `request_reused` (default); LS3-4 a P1 answer from a second window after P2 opened is `returned(stale_prediction)`,
and a reply based on an old revision is `returned(stale_revision)` (default); LS3-5 a retry of a journaled id after a
restart and from another instance is answered from its tombstone (subprocess); LS3-6 an opening killed during its
resolution is listed vault-wide and resent under its id (subprocess); LS3-7 returned words survive a crash after being
restored into the box, and are released only by discard or a journaled replacement (frontend + default); LS3-8 Close
resolves its own request, the saved submission's and the lesson's other pending inputs in one transaction (default);
LS3-9 no JSONL file of the export contains an outbox row (default). Cost: one short write per input. Review focus:
exactness of every terminal state; revision validation; the export wording.

### 13.6 LS4: paid results

Scope: §8. Persisted: no table; receipts gain `budget_json` keys (lesson and work); no migration. Tag: none (step 0
confirms no identity pin hashes `budget_json`, and that the teacher's prompt and checkpoint key are unchanged).
Invariants: LS4-1 the write lock held by another connection at the capture, below the window: one request, the turn
recorded; above: one request, no turn, receipt `started`, `result_unsaved` on the screen (durability); LS4-2 the fence's
refusal rolls back receipt and capture together (default); LS4-3 no receipt of a teacher or grader purpose is `completed`
without its restorable envelope, under faults at every write (default); LS4-4 a `retained` grade is validated again and
published without a second request (default); LS4-5 a capture failure during Stop leaves the lesson open and the error
typed (default); LS4-6 a `started` receipt of any phase makes its unresolved work read `outcome_unknown`; once a later
*Continue* resolves the work (or the lesson closes) nothing reads unknown, and the old receipt is still `started`
(default); LS4-7 a result captured before an activation is reused after it when its identity matches; a result returning
after an activation is refused at capture and leaves the work unknown (subprocess); LS4-8 an opening killed in its first
request has its receipt linked to the minted lesson (subprocess). Cost: latency only under contention. Review focus:
uncovered capture paths (a correction's re-ask, a schema repair).

### 13.7 LS5: a complete inventory (revision 5)

Scope: §9 (revision 5): the step-owned item inventory (entries of path, digest, item and status parsed from the same
bytes; settlement per entry; path ownership, duplicate ids as the loader resolves them, retained revisions); the
admission read with one bound and the `vault_unsettled` refusal (synchronous `lesson.turn`, an opening; a writing view
falls back to read-only); a refresh at each boundary of §9.4 with one fixed view through its guards and reveal
transaction; the 13 direct reloads and the indirect ones (minting, topic creation's sync) of §9.6; atomic item writes in
`upsert_practice_item`; the pinned probe question (§9.7). No writer gate, no adoption change. Persisted: a `question` key
on new `probe_served` rows (display text only, read by redisplay); no migration, **no tag** (the build's step 0 confirms no
identity pin dumps `probe_served` payloads or the inventory).

Invariants, each with the test kind that proves it:

- **LS5-1** an item written by another process while the teacher's request is out is in the accepted turn's guards and
  reveal rows: a turn stating its key is withheld, a turn overlapping its answer writes its row (subprocess: the write is
  made during the model wait; the refresh happens after the answer returns).
- **LS5-2** an item written before the step and not adopted by the context is in the step's guards and reveal rows; and a
  context holding a different revision in memory than the file (A→B→A) does not leak into the step (subprocess for the
  unadopted file; default for A→B→A).
- **LS5-3** a known item edited by another process before or during the step is guarded and accounted by its new revision;
  its old key stays guarded when a recorded snapshot holds it, and is not guarded when none does (both cases, subprocess and
  default).
- **LS5-4** a writing view's first serve of a probe accounts another process's publication made before it; a recovered
  feedback (`finish_recorded`) reads the refreshed inventory; a served probe whose item file changed is shown again with
  its pinned question, and the feed shows the pinned question (subprocess; default for the redisplay cases).
- **LS5-5** no item writer depends on the lesson lock: an item write made while another process holds the lesson lock
  exclusively completes without touching it (default; a regression pin of the absence of revision 4's gate).
- **LS5-6** static: every caller of `key_sets`, `lesson_keys`, `_record_reveals`, `record_lesson_display` and
  `shown_vault_items` under `learnloop.teacher` reads its vault through a boundary refresh; behavioural beside it: at each
  boundary of §9.4 the guards and the reveal rows read one and the same inventory view, refreshed at that boundary (default).
- **LS5-7** completeness: an item file that keeps changing at admission makes the admission retry within its one bound and
  refuse `vault_unsettled` with no model request and no lesson effect, the words kept on the screen (default + frontend);
  a stable invalid file is settled, not a refusal; at a refresh during a step, a changing file keeps its previous revision
  and does not refuse; an item written by LearnLoop is never read as a prefix (atomic write) (default).
- **LS5-8** exactness and the inventory model: a same-size rewrite with its mtime restored is detected; a re-read's digest
  is recorded with its own item; duplicate ids resolve as `load_vault` resolves them; a deleted file, an id replaced in its
  file and an invalidated file leave a retained revision that guards and accounts and is never a candidate; recovery
  restores it as current; a refresh mutates neither the context's snapshot nor `practice_item_state` (default).
- **LS5-9** no wholesale reload inside a step, a writing view or minting: a step that completes a topic, mints a check item,
  closes and writes its receipt runs with `load_vault` refused for the step's inventory paths (topic creation's own writer
  reads under the vault lock excepted, and its sync scoped to learning objects) (default).

Revision 4's LS5-1 ("a write during a step commits only after it") and LS5-8 ("deferred adoption") are withdrawn with the
exclusion; LS5-5's frontend case (a refused foreground save) is withdrawn because nothing is refused; LS5-6's census of
item writers becomes the static and behavioural check over boundaries. Cost: §9.3. Review focus: every boundary of §9.4
(a writing view's included); the inventory model; the residual's statement (§9.8).

### 13.8 LS6: boundaries, the drain, measurement, and answers during a step (revision 8 for LS6a; revision 9, draft, for LS6b)

LS6 lands as **LS6a** (landed) and **LS6b** (Option B, chosen 2026-12-10: two landings, LS6b-1 and LS6b-2, §6.1B B14).

**LS6a scope.** §6.1 (6.1.1 to 6.1.8), §6.2, §6.3, the screen job's skip, §6.4's prompt, words and counters. Persisted:
**migration** (`lesson_boundary_debts`, `WORKFLOW`, also in `CAPTURE_EXCLUDED_TABLES`; `cold_submission_admissions` and
`cold_submission_dispositions`, `RECEIPT`, exported in the JSONL; the migration-head fixture upgraded in place; earlier
migrations' added-object sets; the database references regenerated). Tag: **none**, except the exam-Finish fix, which
needs the owner's recorded defect exception (Q23) or moves to LS6b. No eligibility decision changes otherwise.

**LS6a step order** (each step its affected tests, ruff, lint-imports, identity pins):

0. **Census** (recorded in the stage record): every evidence door against 6.1.3's table; every door that reaches a cold
   measurement and where its decision before grading runs; every caller of `_resolve_attempt_target` (door, application,
   preflight, replay); each answer surface's handling of a refusal (does the text stay in the field); that no
   `step_running` or answer hold exists; the dataset export's inclusion of the new tables (and whether the export's
   collection version must move); the exam-Finish defect reproduced.
1. The migration, roles, exclusions and fixture.
2. Boundary debts: the handshake (`lesson-admission.lock`), the shared attempt and debt row, the waiter, the admission's
   drain, the drain-and-receipt transaction (6.1.6).
3. The vault-wide priority drain of due generated checks at every exclusive admission (synchronous `lesson.turn` now),
   and the screen job's skip.
4. The measurement protocol (6.1.4): `EligibilityRefused`, the admission writer at the doors, the disposition in the
   attempt's transaction and in `cold_outcomes.track` after a rollback, de-duplication, the report's queries.
5. The eliciting answer in one transaction.
6. The exam-Finish defect (Q23: fix, or pin and ledger).
7. The copy (6.1.8) and the teacher report's counters (§6.4).
8. The landing gate.

**LS6a invariants**, each with the test kind that proves it:

- **LS6-1** no lesson hold on answers: with a step blocked mid-request in another process (the exclusive lesson lock
  held), a practice submission, an inline check submission, a pad block, a workbench submission, an exam Next and Finish,
  a teach-back graded turn and its grading, a self-grade freeze and final submission, a TUI and a CLI attempt, an eliciting
  repair answer and a phone submission each complete without acquiring the lesson lock (subprocess, the phone host a
  second process); a step admission while an answer is being graded is admitted at once (default). It asserts the absence
  of the lesson lock only; ordinary contention may still make a request wait.
- **LS6-2** a lesson's own answers stay lesson mutations: a second window's `answer_check` or `answer_probe` while a step
  runs answers `lesson_busy`, a stale one is `returned` (default; a regression pin).
- **LS6-3** the evidence-door census: every new-attempt insertion goes through `_apply_attempt_in_transaction` with its
  exposure reads before the write; every door of 6.1.3 is classified; an unclassified door fails (static).
- **LS6-4** the eliciting repair answer reads its independence and inserts its report in one transaction (default).
- **LS6-5** boundary debts: a boundary during a step writes a debt; the debt is drained once, by the waiter at the step's
  release with no further request, or by a later admission in another process before its first write; with the boundary
  paused between its failed shared attempt and its insert, a competing admission waits on the admission lock and drains
  the debt before its first write; two waiters released together write its receipts once (the drained mark and the
  receipts in one transaction); a debt survives a vault switch and a process death; a rebuild drains none (subprocess;
  default for the rebuild).
- **LS6-6** the drain of due generated checks: every due written generated check on the vault, of any lesson, is
  attempted once per admission before the step's first write: passed ones are published, rejected ones recorded
  `exposed`, an unreadable one or a failing file write leaves the check as it was and the admission continues; an
  unfinished one is left; a crash between claim and file is repaired before the next turn; a check whose lesson moved
  after its screen is screened again before publication (default).
- **LS6-7** the measurement protocol: (a) a cold submission's door writes one admission row with its seen reveal ids
  before grading, and a refusal before grading writes a refused admission (default); (b) on success the disposition is in
  the attempt's transaction, and a fault that rolls the attempt back leaves no disposition (default, fault injection); (c)
  a display committed by another process while the answer is graded gives a refusal at application, no attempt, and a
  `refused_at_application` disposition written after the rollback with the late rows and `late_decisive` true (subprocess);
  (d) a resend of the same submission adds no admission and its decision attaches to the first; changed words make a new
  admission (default); (e) a process killed between admission and decision leaves an unresolved admission the report
  shows as unresolved, and a later resend resolves it (subprocess); (f) the CLI preflight, replay, a rebuild and a regrade
  write nothing (default); (g) the report's denominator and figures on a fixture with each disposition (default).
- **LS6-8** old lessons: a lesson opened below the open-lessons tag accounts accepted turns and figures, not feedback or
  first serves, and writes no partial receipt (default; a regression pin).
- **LS6-9** preservation and export: the JSONL holds the two outcome tables and no row of `lesson_boundary_debts`; no
  exported outcome row holds learner words; a database backup keeps all three; a rebuild clears none and writes none
  (default).
- **LS6-10** the exam-Finish defect: with Q23's fix, an exam answer whose item has a due cold task and a display between
  Next and Finish is applied primed, claims no task, and the sitting completes (default); without it, a test pins today's
  refusal and the ledger row names it.
- **LS6-11** the copy: a late refusal's words never say "shown", and each surface keeps the answer's text (default +
  frontend); §6.4's practice line on an attempt primed by an unopened lesson row (frontend).

**LS6a size.** One new module (`attempts/cold_outcomes.py`), a typed refusal and a door/application distinction in
`attempts/attempts.py`, the wrapper at about six grading doors, the admission write at the door, the disposition beside
`record_attempt_knowledge`, the debts (a lock file, a table, a waiter job, drains at admission and boundary), the drain of
due checks at admission, one transaction in `record_eliciting_response`, the exam-Finish guard (if Q23), report queries,
two frontend lines; eleven invariants, four with subprocess cases. About LS3's size.

**LS6b (Option B, chosen 2026-12-10; revision 9, draft): two landings.** Revision 8's LS6b invariants (LS6-B1 to
LS6-B12) and Option A's line are kept in the record's appendix E; the numbering below replaces them.

**LS6b-1: records and order (migration 285, no tag, no decision changes; revision 9.3).** Built, reviewed "rework",
redesigned and shrunk, verified "rework" and bounded (record, "LS6b-1: built", "Review and redesign", "Verification
and limits"). Its parts:

1. **Migration 285** (B12): the four `evidence_seq` columns and indexes; the three record tables, their guards and
   fence triggers (help rows with ordinals, every unique identity guarded, a place given once); the admission's
   nullable foreign key. Roles, both AD registries, the
   fence registry, the head fixture, the earlier upgrade diffs, the references.
2. **The order** (`db/evidence_order.py`): `NEXT`, `CUTOFF`, `cutoff`, `hide`; the four stores place their rows; every
   reader that selects every column of an ordered table hides the place (the stores' readers, adaptive difficulty's
   `MaterialView.rows` and `lookup`, attempt facts' `_select`, the reading-exposure collectors' `_Rows.rows`,
   `scripts/reveal_stored_collect.rows`); the dataset export exports it on purpose.
3. **The capture** (B16): own transaction only and legacy transaction control only, fence by a clear yes, the whole
   item in the identity, provenance, bounded anchors, the system clock, no freeze reuse; at the practice door, the
   freeze, teach-back's close and a lesson's check and probe answers. LS6a's admission names the record only when it
   creates the row.
4. **The census and the gate** (B11, with readers of run-time tables, composed and quoted SQL and `scripts/`).

**LS6b-1 invariants** (revision 9.3):

- **LS6-B1** the order: commit order across processes, consecutive places within a transaction, rollback, deletion
  floors, six index endpoint reads, backups and the export (subprocess, default).
- **LS6-B2** one capture unit, under one lock; another process's display lands wholly after it (subprocess).
- **LS6-B3** identity: revisions over payload and the whole item (an inherited default rubric's change, two error hunts
  alike but for their worked solution and a changed trace contract are each a new revision), the resend lookup one
  probe of the unique index, unkeyed identities, lesson-scoped keys, a resend to an applied key captures nothing, a
  self-grade final its own record beside its freeze's, a simulated teach-back capturing nothing, the preflight
  captures nothing, admissions name a record only on creation (default).
- **LS6-B4** the sources: each capturing source leaves a record; exam Next, the CLI's exam answer, the eliciting answer,
  every historical writer and every application leave none (default, static).
- **LS6-B5** inertness: every journey (cold answered; refused then unkeyed; a lesson's check and probe; the freeze and
  its final; teach-back; a hinted answer; the workbench with carried help; a pad; an inline check; an empty stuck
  answer; the CLI; the TUI; a generated delayed check; and, capturing nothing, the exam sitting, the eliciting answer,
  exam seeding, an observation import, a rung self-report, a recall calibration) run in a fresh process with capture
  landed and stubbed returns equal values (not keys), the same next authoritative id and every pre-285 table equal,
  and the same journeys on the branch's base are equal too; a full database, an interrupt and a busy database met
  inside a capture leave the whole answer that follows on the same borrowed connection as the stub leaves it; a
  connection with Python's `autocommit` set to `True` or `False` captures nothing and leaves the answer as without a
  capture; an interrupted fence check and a stale process skip without a refusal; a capture never joins an open
  transaction; a caller's advancing clock is never read; no source sets a transaction-scoped pragma; three mutation
  self-tests (subprocess, default).
- **LS6-B6** preservation and export; the fixture; every guard, the ordinal bound, both help identities against
  `INSERT OR REPLACE` and a place given once included, and the cost of a help
  row's guard independent of its record's size; the anchors' plans (default).
- **LS6-B7** the census and the gate, with detector self-tests for module constants, imported constants, a kept
  place, a decision on the record id, an unclassified capture caller, a quoted and a composed `SELECT *` and a reader
  of a run-time table (static).

**LS6b-2: decisions as of Submit (no migration, one tag).** In this order:

0. **Step 0:** the census test re-run (every `READERS` entry has its case); read `mark_released` on an in-flight
   administration and whether an attempt applies on an item a generated check's withdrawal closed (B9); the owner's
   answers to Q23 and Q28 to Q34 recorded.
1. **The window** (`attempts/evidence_window.py`): the frozen window's Python and SQL forms (§6.1B B6) and
   `for_attempt`.
2. **`submit_order` capture** at or above the tag (the fence's binding), with the captures LS6b-1 deferred (exam Next and
   the CLI's exam answer, the eliciting answer, the historical writers, inside their own transactions, failing with
   them) and every application link (inside the application's transaction); the door's fold computed inside the capture;
   `stamp_watermark` returns the record's watermark; the freeze and teach-back's close take the submit decision on
   their window and write LS6a's admission when it names a measurement (Q30).
3. **SUB readers** (R1, R2, R3, R6, R7): the door's and the application's decisions read the window; no late refusal.
4. **HELP** (R4, R5): the frozen fold, the attach restricted to it, the carried help and the question rule (B7).
5. **OWN and HIST readers** (R8 to R18, R18 per Q33), each by `for_attempt` or the owner's record.
6. **Lifecycle** (B9): the hold in `withdraw_cold_measurement`; the retime binding at application; the delayed check's
   writers reading inside their transaction with causes stored, its entitlement in `answer_exposure` and its state
   readers; Check once's settlement.
7. **The probe overlap row** moved before the probe answer's capture (B10).
8. **Verdict filters** (B8).
9. **The exam-Finish fix** (Q23), if the owner places it here.
10. **The tag:** the constant in `algorithm_versions.py`, the upgrade row, its test row, `EXPECTED_ACTIVATIONS`, the
    golden; the rebuild-equivalence fixture; the required shadow rebuild inspected.
11. **The gate** (§6.1B B11) and the mutation self-tests; then the landing gate.

**LS6b-2 invariants:**

- **LS6-B8** exposure as of Submit: a display committed by another process during grading neither primes nor refuses a
  `submit_order` answer; its cold task is consumed cold; the display primes the next submission (subprocess).
- **LS6-B9** the window and compatibility: every row of B6's matrix, the review's five cases, an exam answer finalized
  at 10 applied after a practice answer at 11, equal cutoffs, overlapping submissions, a backdated historical import
  that does not raise the frontier, live and after a rebuild (default).
- **LS6-B10** help: requested before and shown after Submit (excluded, carried); a question during grading (excluded,
  carried); held and worked help frozen; an authored hint (default).
- **LS6-B11** precedence: the worker's, the door's and a serve's `exposed`, a serving build's withdrawal and retime, an
  assisted retry and another lesson's check each racing an entitled answer: the hold, the retime binding, the
  entitlement after a recorded `exposed`, release on refusal and on expiry, no hold without `expires_at`, the screen's
  verdict still winning, two entitled answers (default, a subprocess case for the worker).
- **LS6-B12** recovery and straddling: a `submit_order` answer recovered after a display applies as of its capture
  (subprocess); a `legacy` capture recovered after activation applies `legacy`; an exam staged before the tag, a legacy
  freeze, a regrade (default).
- **LS6-B13** the probe overlap row lies inside the probe answer's window (default).
- **LS6-B14** verdicts: both filters; a tutor display split by a capture decided by its count (default).
- **LS6-B15** the behavioural gate and its mutation self-tests (default).
- **LS6-B16** the upgrade: the row, an idempotent re-run, no `submit_order` record below the tag, rebuild equivalence
  on a fixture holding legacy, historical and `submit_order` attempts with reversed completion and task transitions
  (`tests/test_upgrades.py`, default).

**LS6b-2 size:** about twice LS6a: some 40 reader functions in five classes, four lifecycle writers and three check
readers, the help fold, the probe move, the upgrade machinery and two fixtures.

Withdrawn: revision 5's LS6-1, LS6-2, LS6-3, LS6-7; revision 6's LS6-2 and LS6-3; revision 7's LS6-7 (one table mixing
disposition and overlap, no admission record); revision 8's LS6-B1 to LS6-B12 and its Option A line (appendix E). Cost:
§6.4. Review focus: LS6b-1's inertness and the capture at every source; LS6b-2's window at every class, the holds and
entitlement, help, and the matrix.

### 13.9 LS7: background execution

Scope: §10, with the minimum desktop wiring (§10.1). Persisted: nothing new; no migration, no tag. Invariants: LS7-1
`rpc.ping`, a Today read and `lesson.list` answer through `serve()` while the teacher is blocked; the Rust mutex is free
between polls (default; Rust unit test); LS7-2 forced `jobs_busy` and thread-start failure leave no registry entry, the
lock free, the outbox row `returned` with its words or absent (default); LS7-3 a scripted lesson through `lesson.step` and
through `lesson.turn` writes equal ledgers, receipts and outbox states, ids and times aside (default); LS7-4 a Close whose
resolver blocks leaves the loop free (default); LS7-5 after-hooks run once, and not after a vault switch (default); LS7-6 a
loop refresh of the vault during a step raises nothing in the job (durability); LS7-7 a sidecar killed mid-request: lock
free, outbox and receipt as reached, nothing resent (subprocess); LS7-8 the desktop sends a reply through `lesson.step`
and shows it when the poll finds it done (frontend). Cost: a vault load per step off the loop (measured). Review focus:
admission failure paths; hook binding; app exit.

### 13.10 LS8: the screen

Scope: §12. Persisted: nothing. Invariants (frontend, harness): LS8-1 words cleared only on their own id's terminal state;
LS8-2 leaving and returning attaches without a request; LS8-3 each state renders with its words and focus; LS8-4 nothing
auto-sends; LS8-5 no copy calls unseen material shown. Walk (owner or orchestrator): send, leave, practise (answers are
taken while the teacher writes), return to a finished reply; kill the app mid-step; see the unknown state and unsent words.

### 13.11 LS9: true Cancel (if the owner wants it)

Scope: §11. Persisted: nothing; no migration, no tag. Invariants: LS9-1 a cancel racing `admit` either refuses with no
reservation and no receipt or reports the request admitted and keeps it (default, a barrier in the double); LS9-2 each row
of §11's table (default); LS9-3 a cancelled grade writes no run row (default). Review focus: the admission boundary.

### 13.12 LP: presentation-gated exposure (optional, later; not designed further)

The remedy if §6.4's counter shows the cost growing. Revision 1 designed it; review 3 found the following, recorded
verbatim as its entry requirements (scenario and smallest change, as the review wrote them):

1. **Generated views are not actual presentation.** "`_teach` returns `view(...)` inside the worker. LS6 enforces
   presentation in that builder; LS7 runs the handler body unchanged. Consequently a completed job can write presentations
   while the learner is away, before any poll. Even when moved to polling, an RPC can commit its presentation and then be
   discarded because the desk window paused, navigation occurred, or the connection died. Evidence still depends on
   delivery timing." Change: "Separate non-presenting job completion/state reads from delivery. Define an explicit surface
   presentation protocol and its ordering with check admission. Record what is actually observable—delivery authorization,
   render acknowledgment, or uncertain delivery—and specify uncertain-delivery treatment. Do not claim that any of these
   proves the learner read the text."
2. **Historical display ordering.** "An answer commits at 12:00:00, followed by a presentation later in that same second.
   `utc_now_iso` truncates microseconds. Historical readers using `<= attempt.created_at` can subsequently include the new
   reveal, although the original decision could not. The mvp-0.86 watermark limits **verdicts**, not raw reveal rows.
   Intervention outcomes and coldness reads are affected; lesson weight also reads reveal rows, contrary to §6.3's 'not
   displays.'" Change: "Freeze display knowledge as well as verdict knowledge, using durable commit ordering or an
   equivalent recorded exposure set. Require all historical readers to use it. Include both same-second orderings in the
   replay requirements; preserving ledger tables alone is insufficient."
3. **Generated facts still enter evidence readers.** "A background help reply withdraws another lesson's check before
   anyone sees the help. `topic_exposure` treats **any** later `lesson_checks` row, including that withdrawal, as
   `retaught_since`; an answer to the delayed check becomes primed despite no shown teaching. Separately, probe answering
   can synthesize reveals from `_taught(state)`, which reads generated text." Change: "Split protection decisions from
   evidence decisions at these readers. Bind re-teaching and probe backfill exposure to presented content and its
   historical cutoff. Keep generated-content withdrawal available without treating it as proof of shown teaching."
4. **AD opportunities and protection identities.** "An unpresented turn lands a node through its retention forecast; a
   boundary or close records it, and AD counts a lesson opportunity even if the reply is never delivered. Also, keeping
   frozen identities only at generation misses revisions first encountered at presentation and replaced before close.
   `_receipt_exposure` currently obtains reveals from the reveal ledger, so its advertised 'all generated' meaning would
   itself change." Change: "Explicitly distinguish generated node completion from delivered teaching opportunities.
   Specify what an abandoned, never-presented node contributes. Preserve presentation-time protection identities as well as
   generation-time identities, and define receipt protection exposure independently of evidence reveal rows."
5. **The settled-prefix boundary.** "A turn lands a forecast and then blocks in a read/visual before `turn_executed`. The
   proposed prefix excludes it, but the existing receipt writer independently reads all checks, forecasts, partial
   allocations, and reveals. Merely truncating `state.turns` does not define all those reads. Presentation rows and
   foreground intervals also have no journal-sequence membership rule; a newly opened, never-presented lesson may have no
   qualifying learner row at all." Change: "Define one transactional boundary snapshot, including the cutoff for every
   dependent collection, activity membership, and opening-time fallback. Persist enough cutoff information to reproduce
   the receipt's interpretation. Preserve the existing legitimate retry behavior for a boundary write that fails."
6. **Publication liveness.** "§6.5's argument assumes presentations are separated by 30–83 seconds. Views can deliver an
   accumulated sequence of already-generated rows, including feedback and visuals, from multiple processes. Its own
   'unless the screen job takes longer' exception also defeats the claimed bound. Counting refusals detects starvation but
   does not prevent it." Change: "Replace the timing argument with a specified publication opportunity: for example, a
   screen-and-claim critical section or a priority drain before admitting further presentation. Define the crash/restart
   and claim-to-file behavior without relying on teacher latency."
7. **Below-tag lessons.** "Q14 allows a lesson opened below LS6's tag to run in the background while retaining
   acceptance-time reveals. The learner leaves, practices, and receives warm/withdrawn evidence because an unseen reply
   finished. This is exactly the timing-dependent evidence blocker LS6 is meant to remove." Change: "Keep below-tag lessons
   synchronous until closed, or specify a durable, tagged transition for their remaining turns. Do not enable background
   execution for the legacy exposure path."
8. **Learner-visible explanations** (minor). "A generated but never-presented reply can legitimately withdraw a check
   under the chosen protection policy. Existing copy says 'the lesson had already shown the answer,' and §11's
   presentation-withheld copy attributes every refusal to an exam even though key/inventory guards can fail for other
   reasons." Change: "Separate generated-content conflict, demonstrated presentation, and unavailable accounting in reason
   codes and copy. Never tell the learner that unseen material was shown." (LS0 and LS8 already apply this to LS6.)

Section numbers quoted above (§6.3, §6.5, §11, Q14) are revision 1's. LP would need its own migration and tag, and would
replace §6.1's rule (answers decided at their own commit against accepted displays) explicitly.

## 14. Stage order and dependencies

| Stage | Depends on | Migration | Tag |
|---|---|---|---|
| LS0 screen defects | — | no | no |
| LS1 sidecar defects | — | no | no |
| LS1b `lesson.goal` job | LS1 (a) | no | no |
| LS2 ownership | LS1 | no | no |
| LS3 durable input | LS2, UX-115 | **yes** (`lesson_inputs`) | no |
| LS4 paid results | LS0, LS2 | no | no |
| LS5 a complete inventory (revision 5: refresh at each display) | LS2 | no | no |
| LS6a boundaries, the drain, the census, the measurement protocol (revision 8; landed) | LS2 | **yes** (`lesson_boundary_debts`, `cold_submission_admissions`, `cold_submission_dispositions`) | no |
| LS6b-1 records and order (revision 9) | LS6a | **yes** (migration 285: `evidence_seq` on four tables, `evidence_submissions`, `evidence_submission_help`, `evidence_submission_applications`, `cold_submission_admissions.evidence_submission_id`; §6.1B B12) | no (decision-inert, LS6-B5) |
| LS6b-2 decisions as of Submit (revision 9) | LS6b-1, the owner's answers to Q23 and Q28 to Q34 | no | **yes** (`idempotent_projection`; the exam-Finish fix with it if Q23 says so) |
| LS7 background execution (with minimum desktop wiring) | LS1, LS3, LS4, LS5, LS6a, LS6b-1, LS6b-2 | no | no |
| LS8 the screen | LS7 | no | no |
| LS9 true Cancel | LS7, owner yes | no | no |
| LP presentation-gated exposure | LS7, the counters' evidence, owner yes | yes | yes |

Built in this order, with an adversarial review after each stage. LS0, LS1, LS1b may run at once; LS3, LS4, LS5 and LS6
beside each other after LS2. LS5 and LS6 are each useful alone on the synchronous path (LS5 closes main's stale-snapshot
gap for items written before a display, by any thread or process; LS6a makes boundaries and publication safe beside a
running step and counts cold submissions honestly; LS6b keeps an answer sent during a step from being thrown away, and
LS7 must not land without it, since background steps make a display committing during a grading ordinary). LS6's
drain uses LS5's admission snapshot; if LS6 lands first, its drain uses a settled load until LS5 lands. The two lock files (`lesson-step.lock`,
`lesson-admission.lock`) are files beside the database, not migrations.

## 15. Persisted meaning, in one place

**Up to LS9 only LS6b-2 may change persisted meaning** (and the exam-Finish fix, with it or by the owner's recorded
defect exception, Q23). LS5 keeps the inventory an unchanged rule reads current at each display; LS6a refuses nothing and
moves when owed work runs, while exposure, receipts and publication keep main's meanings. LS6b-1 captures records and
places that no decision reads (LS6-B5). LS6b-2 decides a `submit_order` submission's exposure as of its capture (one
tag, `idempotent_projection`, §6.1B B13); `legacy` and `historical` evidence keeps its meaning. LS3's and LS6a's
tables, LS6b-1's records before LS6b-2's tag, and LS4's receipt keys are workflow and audit state no rule reads. No stage backdates a row
or writes a reveal row later than the display it accounts. Replay reads ledgers and recomputes none; no `DERIVED` table is
added. Besides LS6b, only LP, if ever built, would take a tag.

## 16. Parameters

| Name | Value | Why |
|---|---|---|
| `admission_wait` | the connection's `busy_timeout` | other holders hold the lock briefly (one transaction) |
| `capture_window` | from `busy_timeout` and the longest legitimate writer (an activation, a backup), measured in LS4 | decides only when the learner is told; nothing is resent |
| `slow_notice_after` | the step's own request deadline (provider timeout plus a correction's remainder, `S:1921-1925`) | before it, a slow reply is normal |

## 17. Owner questions

1. **Answers during a step** (restated in revision 7): no vault-wide hold; answers outside a lesson are accepted while a
   step runs? *Recommended: yes* (revision 6's review agreed). The hold refused every answer for 30 to 83 seconds per step
   and a lesson's Send while an answer graded; what it protected (an answer already being graded) is Q16's.
2. **Item writes during a step** (revision 5): no additional item-writer exclusion; the step reconciles at each display
   instead (§9), and existing lesson-row locking stays? *Recommended: yes* (the reviewer's wording). Cost: one inventory
   refresh per boundary (measured on synthetic files; real vault: measure-later item 10) and §9.8's residual. Revision 4's
   answer would refuse, while a teacher writes, a teach-back's start, a calibration session or turn, a Reader question
   and a remint, and still not account a held-back write against the display it overlapped.
3. **One lesson step per vault** (a second lesson or window waits)? *Recommended: yes.*
4. **Answering before reading the reply:** accept §6.4's cost with the read-it-first prompt and the counters, and build LP
   only if they grow? *Recommended: yes.* (Revision 7: the counters read `cold_submission_outcomes`, refusals with no attempt
   included, with a denominator, §6.4.)
5. **The read-it-first prompt** on Today and practice entry points (*Read it* / *Practise anyway*)? *Recommended: yes.*
6. **Items written or edited after a display's refresh read them** are accounted only by later displays that account
   relevant text, never against that display, and nothing is backfilled: ledger it? *Recommended: ledger*, with the
   enumeration and read-to-commit races included and no time bound promised. Closing it would need reveal rows written
   later than their display (R4 B2's same-second problem) or a database-ordered item epoch every writer commits.
7. **Tombstones kept indefinitely** (about a hundred bytes per lesson input)? *Recommended: yes.*
8. **Exclude `lesson_answer_submission` checkpoints from the dataset JSONL?** *Recommended: yes, a small step beside LS3*
   (the export's collection version moves).
9. **Build true Cancel (LS9)?** *Recommended: not until "stop waiting" has been used.*
10. **Cancelling Stop before its recap** leaves the lesson open awaiting the recap? *Recommended: yes.*
11. **Without cross-process locking** (Windows): keep lessons synchronous with the duplicate-call risk stated, or refuse
    lesson mutations there? *Recommended: synchronous, stated;* the app targets POSIX hosts.
12. **A keyboard shortcut for Stop waiting?** *Recommended: none.*
13. **A file that keeps changing at a refresh during a step** (revision 5): carry on with its previous revision (a new
    file stays out until read whole), or end the step? *Recommended: carry on* after genuine read uncertainty (bytes that
    changed between reads). Not a claim about completion: a valid prefix written by an outside tool parses and is taken
    as the item (UX-126); LearnLoop's own item writes are atomic, so they never produce one.
14. **An admission whose item read stays incomplete** (revision 5): refuse it (`vault_unsettled`, *One of your files is being
    saved; try again in a moment*), the same for every admission? *Recommended: refuse*, bounded once by
    `admission_wait`, naming the file, keeping the words and the outbox state (no row on the synchronous path; LS7's row
    `returned`). Cost: one press normally; a file something keeps rewriting can refuse successive admissions until it stops.
15. **Option A only: the publication repair.** *Withdrawn with Option A (the owner, 2026-12-10).* Revision 8's text:
    the record's appendix E.
16. **Option A or Option B.** *Decided (the owner, 2026-12-10): Option B*, two landings (§6.1B, §13.8).
17. **Option A only: its tag.** *Withdrawn with Option A.*
18. **An exam answer's exposure at its Next**, with the answer and both watermarks bound in its record. *Decided: Next.*
19. **Recovery and resend:** the same accepted answer resent keeps its cutoff; an edited one gets a new one. *Decided:
    yes* (§6.1B B3: the revision is source, key and payload).
20. **Both: LS6a's measurement protocol** (6.1.4: admission and disposition records, overlap facts apart, the denominator)?
    *Recommended: yes.* Cost: one short write per cold submission at the door and one with its decision.
21. **Both: the eliciting repair answer decided in one transaction** with its insert? *Recommended: yes*; model-free.
22. **Both: LS6a now; LS6b (B: two landings) before LS7** (§14)? *Recommended: yes.*
23. **The exam-Finish defect** (6.1.7, UX-186; restated in revision 9). An exam answer whose item has a due cold task
    and exposure before its Next makes Finish raise on every retry, so the sitting cannot complete until the task
    expires or a serve withdraws it. Under Option B a display between Next and Finish no longer counts (the answer is
    decided as of Next), but exposure before Next still triggers it. The fix: the cold-task refusal does not apply to
    `exam_attempt` and `exam_evidence` (they never answer a cold measurement); such an answer is admitted, primed as
    the ledger says, and claims no task. *Recommended: fix in LS6b-2, under its tag* (the third review's placement; no
    exception needed). The alternative is the owner's recorded defect exception now (a playbook entry; no history
    changes, since no sitting with such an answer could complete before). Cost of waiting: the defect stays until
    LS6b-2 lands. **Not answered yet.**
24. **An accepted answer against a later change to its measurement.** *Decided: yes* (Q24 as asked; §6.1B B9 gives the
    lifecycle: a hold for a cold task, the retime binding, a generated check closed at once with the answer's
    entitlement kept; unrelated invalidations still win).
25. **Option A only: the replacement cold check.** *Withdrawn with Option A.*
26. **Routine displays and help after Submit** excluded from the accepted answer. *Decided: yes* (§6.1B B6, B7).
27. **The dataset export** of the measurement records. *Decided: exported, and the export may carry learner text*: LS6a's
    two outcome tables (no words) and LS6b-1's three record tables (the payload's words) in the JSONL; the debts not.
28. **Attempt-driven withdrawals** (a cold task practised since it was scheduled; the assisted retry's withdrawal) held
    for an accepted answer exactly as exposure-driven ones (§6.1B B9)? *Recommended: yes*: the other attempt came after
    the accepted answer's Submit, as a late display does. Cost: when an assisted attempt and an entitled answer overlap
    and the entitled one is then refused for another reason, the assisted path's replacement check is not scheduled.
29. **Help shown after Submit carried to the next answer** on the item (§6.1B B7), rather than attached to the accepted
    answer (today) or dropped? *Recommended: carry.* Cost: a change to the fold's windows; an authored hint revealed
    after Submit counts on the next answer.
30. **The self-grade freeze and teach-back's close take the submit decision** on their frozen window and, when it names
    a measurement, write LS6a's admission, so they hold entitlement (LS6a's deviation 2 ends under the tag)? *Recommended:
    yes*: under Option B these are the moments the evidence becomes final. Cost: one decision at the freeze and at the
    close.
31. **An edited answer resent under a key that already has an attempt**: keep today's answer (the earlier result, no
    record, §6.1B B3), or tell the learner the earlier answer stands? *Recommended: keep today's answer.* Cost: a surface
    may appear to have accepted the edit; telling them is a copy and client change on every surface.
32. **Check once under Option B:** its settlement reads the attempt's frozen window (a reveal during grading no longer
    keeps the attempt from satisfying it), and LS6a's admission and disposition records are not extended to it now?
    *Recommended: yes, records later.* Cost: no counters for Check once until a follow-up.
33. **Historical timelines** (recognition, the router outcome's coldness covariates, the grader's and diagnoser's
    context, AD's per-attempt help features) read a tagged attempt as of its cutoff? *Recommended: yes.* Cost: four more
    readers switch, and AD registers the record and link tables as protected (`protected_tables.ROLES`, by item).
34. **Main's question-hint gap** (record, census table 3: a hint-equivalent question asked between a submission's door
    read and its application is counted by neither it nor the next answer, while the post hoc count gives it to the
    first): closed for tagged answers by §6.1B B7; below the tag ledgered, not fixed? *Recommended: ledger.* Cost: old
    attempts keep the gap; a fix below the tag would change admitted evidence and need its own tag or exception.
## 18. Traceability: every blocker and major of all five reviews, and revision 5

R1 = design D's review, R2 = design v2's, R3 = this spec's revision 1, R4 = revision 2, R5 = revision 3.

| Finding | Resolved by |
|---|---|
| R1 B: a published check missing from the job's exposure inventory; `reserved_digests` | §9 (revision 5) a complete admission snapshot and a refresh before every display, a writing view's included, LS5-2, LS5-4 |
| R1 B: two instances buy one turn twice; separate spend readings | §7 exclusive lock, `_spent_usd` under it, LS2-1 |
| R1 B: submission step id lost through grading; non-atomic replacement | §5.3 acknowledgment on the outbox in the answer row's transaction, the submission's `request_id`, LS3; LS1 (b) |
| R1 B: busy database or fence discards a paid result | §8.1, LS4 |
| R1 B: restart repeats an uncertain paid request | §8.3, LS0 + LS4 |
| R1 B: command inputs volatile | §5, LS3 |
| R1 B: admission failure leaves a lock with no job | §10.2, LS1 (a) + LS7-2 |
| R1 M: cancel/send boundary not atomic; "nothing written after accept" false | §11, LS9 |
| R1 M: the read-only view writes through `finish_recorded` | §7.4, LS2-3 |
| R1 M: skipped boundaries never delivered; the day latch | §6.2 durable debts, LS6-5 |
| R1 M: Close not reliably model-free | §10.1, LS7-4 |
| R1 notes: context drop; wedged worker; `refs.step`; app exit | LS2-2, LS7-7; §10.4; no lesson-row key (§5.3); §10.4 |
| R2 B1 (UX-118): automatic repayment; completed before saved; failed may be paid; unlinked owners | §8.1, §8.3, LS0 + LS4 |
| R2 B2, B3: volatile sent text; acknowledgment by a later row | §5, §5.3, LS3 |
| R2 B4: unseen background replies change evidence; one admission rule | §6.1 (revision 7): no vault-wide hold, one rule for every workflow and host, chosen between §6.1A (application time, a late exposure kept as practice, the same-second order repaired at publication) and §6.1B (as of Submit, ordered by sequence); §6.4 cost stated, mitigated, counted. (Revision 5 held every answer during a step; revision 6 decided each at its commit; both in `docs/reviews/lessons-ls6.md`) |
| R2 B5 (UX-117): write-capable views bypass inventory | §9 (revision 5) a writing view holds the exclusive lock and refreshes before its serve's accounting, LS5-4 |
| R2 B6 (UX-116): items created during a turn | §9 (revision 5) items written before a display, by anyone, are in its guards and reveal rows, LS5-1..3; written after a display's refresh: pre-existing, ledgered (§9.5, Q6) |
| R2 B7: generated checks starve | §6.3 vault-wide priority drain at every exclusive admission, LS6-6 |
| R2 B8: deferred boundaries cannot reproduce their cutoff | §6.2 main's meaning kept, nothing reproduced or backdated |
| R2 B9 (UX-115): Close hides a saved answer | dependency; §5.3 acknowledges its conversion |
| R2 M: probe-worker commits outside the census | §7.5 the worker is a waiting shared holder, LS2-4 |
| R2 M: capture failures lose their classification | §8.2, LS1 (d) + LS4-5 |
| R2 M: failed admission not rolled back | §10.2, LS1 (a) |
| R2 notes: lock order; shallow copy; cross-machine; hooks | §7.3; §10.3; §7.6; §10.4 |
| R3 M (LS2): owed probe commits incomplete | §7.5 nothing owed: item, `READY`/`REFUSED` and terminal job state commit together |
| R3 M (LS2): unsupported locking called fail-closed | §7.6 scoped, Q11 |
| R3 B (LS3): acknowledgments pruned; cross-window binding; orphan openings; returned words released | §5.4 tombstones; §5.2 exact references and revisions; §5.5 vault-wide pending openings; §5.4 release rules |
| R3 M (LS3): incomplete acknowledgment matrix; R3 m: export wording | §5.3; §5.1, §5.4 |
| R3 M (LS4): capture contract; typed failures; uncertainty coverage | §8.1, §8.2, §8.3 |
| R3 B (LS5): registration and revision gaps | §9 (revision 5): no registry; the refresh re-reads changed files by content hash, so the revision each display reads is current, LS5-3, LS5-8 |
| R3 B (LS5): activation fencing | moot: LS5 changes no meaning and takes no tag; activation reuse handled in §8.1 |
| R3 B/M (LS6/LS7/LS8): presentation, historical ordering, generated facts, AD, settled prefix, publication liveness, below-tag, explanations | LS6 (no presentation rule), §6.2, §6.3, §6.5, §12; recorded verbatim as LP's entry requirements (§13.12) |
| R4 B1 (LS5): no route into the registry for existing items | moot: no registry (§9) |
| R4 B2 (LS5/LS6): registration-time reveal rows in the same second as an attempt | moot: no reveal row is written after its display (§9); the pre-existing same-second case is ledgered (§9) |
| R4 M3: publication guaranteed only for the stepping lesson | §6.3 all due written checks on the vault, at every exclusive admission; unfinished generation distinguished, LS6-6 |
| R4 M4: owed boundaries not guaranteed; delay unbounded | §6.2 durable debts, a waiter independent of requests, the admission drain; crash fallback named, LS6-5 |
| R4 M5: staged answer paths | moot in revision 6: no answer path is held (§6.1); revision 5's per-workflow table is kept in `docs/reviews/lessons-ls6.md` |
| R4 M6: a returned input cannot be resent under the same id | §5.5 same id only for `pending`; a new id with `replaces` otherwise |
| R4 M7: an old `started` receipt keeps a recovered lesson unknown | §8.3 unknown belongs to unresolved logical work, LS4-6 |
| R4 M8: reuse across activation overclaimed; dependency graph | §8.1 the two cases, LS4-7; LS5 no longer depends on LS4 (no fencing) |
| R4 m: the counter | §6.4 a proxy, plus withdrawals |
| R4 m: `completion_lock` across normalization | §7.3 kept, stated |
| R4 note: LS7 needs desktop wiring | §10.1, LS7-8 |
| R5 M1: drains ran before a complete snapshot; unreadable items omitted; internal reloads mid-step | §9 (revision 5): exclusivity, a complete snapshot (a fresh load that stays unsettled is refused), drains on it, refreshes and explicit additions replacing internal reloads, LS5-7, LS5-9 |
| R5 M2: adoption on request threads would block | moot in revision 5: adoption is not gated, nothing waits (§9.6); the step reads the disk itself at each refresh |
| R5 M3: publication at admission had no retryable-failure outcome | §6.3 once per drain, screening rejection versus operational failure, durable retry state, admission continues, isolation, the exact guarantee, LS6-6 |
| R5 M4: no handshake between a failed boundary attempt and an exclusive admission | §6.2 `lesson-admission.lock` and its invariant, never held across model work, LS6-5 |
| R5 m: "dated from the blocking step's end" | deleted; each lesson keeps TE8a's last-activity dating at drain time (§6.2) |
| LS5 step 0 (revision 5's trigger): writers inside a transaction or under the completion lock (FG1 off); request-thread writers in flows §6.1 leaves unheld; vault opens; exclusion leaves a held-back write unaccounted against the display it overlapped | §9 revision 5: reconciliation at each display, no writer excluded (§9.2, §9.6); the residual stated (§9.5); Q2, Q6, Q13, Q14 |
| Design review of revision 5 (2026-12-08, "build after these changes"): (1) hashes detached from the parsed revision; (2) mid-save not detectable by parse failure, completeness unequal between admissions; (3) no inventory model for deletion, ids, duplicates; (4) a served probe's changed question redisplayed unaccounted; (5) transitive loads and state syncs; (6) exactness and the mtime shortcut; (7) the admission refusal's outbox outcome; (8) the harm overstated | (1) the step-owned inventory with entries parsed from their own bytes, §9.3; (2) per-entry settlement, one bound, atomic item writes, UX-126, §9.3, §9.8; (3) path ownership, retained revisions, the loader's duplicate rule, §9.3; (4) the pinned question, §9.7; (5) §9.6; (6) exactness per file, no shortcut, §9.3, §9.8; (7) §9.3 and LS5-7; (8) §9.1 |
| LS6 step 0 (revision 6's trigger): the hold refuses every answer during a step, yet a refused answer sent again after the step is primed by the same display; main already decides exposure in the answer's transaction, ordered against the display's by SQLite; the one false-cold path is a same-second pair; §6.2, §6.3, §6.4 serve other ends | revision 6 (superseded by revision 7's §6.1, §6.1A, §6.1B); §6.2 to §6.4 kept; Q1 |
| Design review of revision 6 (2026-12-09, "build after these changes"): (1) a cold answer exposed during grading is refused at application, not recorded as primed, and the hold had protected an answer already grading; (2) a retry inside the reveal writer is not a transaction boundary; (3) the wait is unbounded and reaches synchronous views; (4) the collision domain is learning-object-wide; (5) the factual claim needs narrowing and an evidence-door census; (6) the counters miss refusals with no attempt | (1) §6.1A A1 (the disposition) or §6.1B (as of Submit), LS6-A1, LS6-B1; (2) §6.1A A2's outermost publication boundary, LS6-A2; (3) A2's deadline, `publication_deferred` and nonblocking views, or B's sequence (nothing waits); (4) A2's vault-wide domain, or B's sequence in every attempt-relative reader (LS6-B7); (5) §6.1's census, LS6-3, LS6-4; (6) `cold_submission_outcomes`, LS6-7; Q15 to Q22 |
| Second design review (2026-12-09, of revision 7): (1) LS6a's measurement path incomplete; (2) export and preservation contract missing; (3) B's cutoff not bound to immutable evidence (self-grade); (4) two watermarks not one snapshot; (5) no precedence over later task transitions; (6) cutoffs not monotone in application order; (7) Q19 recreates the paid-answer loss; (8) retrospective writers; (9) the census must be behavioural; (10) A-ii not equivalent to today's history; (11) A's deferral contract | (1) 6.1.4, LS6-7; (2) 6.1.5, 6.1.6, LS6-5, LS6-9; (3) §6.1B B3, LS6-B3; (4) B3's one transaction, LS6-B2; (5) B4, LS6-B5, Q24; (6) B5, LS6-B6; (7) B3, Q19 restated, LS6-B7; (8) B6, LS6-B8; (9) B9, LS6-B11; (10) §6.1A, Q17, Q25; (11) §6.1A, Q15 |
| Third design review (2026-12-10, of revision 8's Option B; Option B chosen by the owner the same day): (1) LS6b-1 and activation contradict; (2) no authoritative record identity or replay contract, relation to the admission; (3) help not covered by three ordered stores; (4) pending transitions without lifecycle or provenance; (5) no compatibility matrix; (6) the allocator's operational contract; (7) classification and export of the completed schema; (8) no completeness check or distinct expected decisions in the reader census | (1) §6.1B B5, LS6-B5, LS6-B12, LS6-B16; (2) B3, B4, B12, LS6-B3, LS6-B4; (3) B7, LS6-B10; (4) B9, LS6-B11; (5) B6, LS6-B9; (6) B2, LS6-B1, LS6-B2; (7) B12, LS6-B6; (8) B11, LS6-B7, LS6-B15; LS6b's census (record); Q23, Q28 to Q34 |
| Pre-existing: restored words; empty saved fields; `lesson.goal` on the loop; close reads before its transaction | LS0; LS0; LS1b; LS1 (c) |

## 19. Checked, and not checked

**Checked in code at `253a0f832a`:** the serial loop; polled jobs' registration before spawn; `take_turn`'s order, the close
path, `_learner_action` (the prediction attaches to the open one), `_topic_decision`, `_answer_check`, `_answer_probe`,
`_teach` and `_teach_loop` (the broad handler and Stop's fallback close), `_call_teacher`'s one transaction with reveals,
`_close` reading partials before its transaction, `write_partial_receipt`, `last_activity`; `probes.record_ready`,
`record_refused`, `serve`, `finish_recorded`; `followup_run/lesson_probe.py` (the item persisted before `record_ready`);
`followup_generation_jobs`' columns; `record_lesson_display`; `delayed_check_exposure`; `production_admissibility`;
`publish_due`, `_publish`; `delayed_generated.screen_at_serve` (model-free, one transaction); `completion_lock`,
`vault_lock`, the writer fence and its `GUARDED` list (no `lesson_turns`, `reveal_events`, receipts or checkpoints);
`Repository.atomic` (`BEGIN IMMEDIATE`); `model_call`, `_record_finish`; `finish_receipt`'s `receipt_checkpoint`;
`attempts/paid_results.py`'s states; `teacher/checks.py`'s `grade_answer`; table roles; the dataset export's tables; the
lesson handler; `LV:110`, `LV:342`.

**Checked in code at `80f0f511cd` for revision 6** (`docs/reviews/lessons-ls6.md` §1): every live write of
`practice_attempts` goes through `_persist_attempt_application` from `_apply_attempt_in_transaction` inside
`apply_attempt`'s `BEGIN IMMEDIATE`, with `auto_primed_draft` and `delayed_check_exposure.primed_if_exposed` before it; the
callers of `apply_attempt` (practice and its doors, the inline check, pads, the workbench, the exam's Finish, teach-back,
the lesson's check and probe, seeding, sims); the pre-grading refusal on a cold task; the consume gate for primed attempts;
`submit_exposure`'s strict window, `production_admissibility`'s and the final coldness receipt's inclusive ones,
`shown_before_sql`'s strict one; `utc_now_iso`'s precision; the exam's Next and Finish; every lesson display's reveal rows
in its own transaction. Not traced: the other readers of the reveal ledger (about 30 modules).

**Checked in code at `80f0f511cd` for revision 7** (`docs/reviews/lessons-ls6.md`, "Revision 7"): the second eligibility
check inside application (`compute_attempt_application` → `_compute_resolved_grade_application` → `_resolve_attempt_target`
→ `submit_decision`) and the agent-fallback door's self-grade attempt after it; the handler's `validation_error`; the paid
result kept `retained`; nested `atomic()` as savepoints; `_append`'s memory change; `probes.record_answer`'s own attempt
before its feedback, with no `attempt_id`; `probes.serve`'s claim before its transaction; `view_lesson`'s synchronous
writes; `auto_primed_draft`'s early return for a primed draft and its fail-open read; `stamp_watermark` at the door;
`record_eliciting_response`'s read then insert; the exam's per-answer instants; `reveal_verdicts.seq` (assigned in the
inserting transaction) and `reveal_watermarks` as the precedent for B; Reader CA2's tag (`mvp-0.35`) and KX4's exception
in the playbook.

**Checked in code at `80f0f511cd` for revision 8** (`docs/reviews/lessons-ls6.md`, "Revision 8"): the export's role filter
(`substrate/dataset._export_snapshot`: `RAW_LEDGER` and `RECEIPT` exported, `WORKFLOW` only if captured, minus
`CAPTURE_EXCLUDED_TABLES`); `reveal_ledger.serving_draft` (an edited frozen draft loses the exemption); `queue_exam_answer`
(replacement refused) and its missing watermark; `probes.record_answer`'s overlap row after grading; the delayed-check
worker's terminal `exposed` and `answer_exposure`'s trust in it; `topic_exposure`'s `lesson_checks` read; `gather`'s last
attempt by time; the routine branch of `_decide_cold_check` (retime) and its unexpired-task scope; `remediation`'s assisted
reschedule needing the active task; `submit_attempt_on` returning a committed attempt before deciding; the door order
(eligibility before the paid grade's restoration).

**Checked in code at `c2af235499` for revision 9** (`docs/reviews/lessons-ls6.md`, "LS6b: census" and "Revision 9"):
every writer of `reveal_events`, `reveal_judgment_inputs`, `lesson_checks`, `help_assists`, `question_events` and
`source_exposure_events` and its transaction (including the tutor display's three commits and the forward stamp of a
workbench comparison); `delete_source_artifact` deleting exposure rows; the acceptance surfaces of LS6a's door list and
their keys (`answering_key`, `_cached_submission` comparing no text, migration 053's index, the exam's refusal of
replacement text, the freeze in the checkpoint, the teach-back conversation key); the help fold and refold
(`hint_fold.refolded_draft`, `help_assists.mark_shown`); `check_once_at_attempt` and its callers; the lifecycle writers
(`withdraw_cold_measurement`, `defer_followup_task`, `due_followup_tasks`, the worker, the door and the serve path of a
generated check); the cold tasks' `expires_at` at their three creation sites; `require_owned_session` at acceptance;
`reveal_verdicts.seq` and `attempt_application_order` as counter-free orders; `column_classes.py` and
`protected_tables.ROLES`; the export's role filter. Classified from their window arguments rather than every downstream
consumer: the rows marked *(by window)* in the census.

**From the reviews, not re-read by me:** the Rust client's lines; `vault/writer.py:265` and `item_authoring.py:140`;
`intervention_outcomes.py:159`, `:178`, `lesson_weight.py:1170`; `teacher/topics.py:155`; `goals/exam_session.py:329`,
`:551`; `attempts/post_attempt.py:126`; `followup_run/lesson_delayed.py:261`.

**Could not determine:** the lock order over indirect callers (LS2 proves it); whether every item writer and every
adoption path can take the shared lock before its other locks (LS5 step 0 answered it: not all can, which led to
revision 5's reconciliation instead of a registry); every answer workflow's correct place in §6.1's table (LS6's census); whether any identity
pin hashes `budget_json` (LS4 step 0); an exact staleness test for the synchronous path (revision 5: the content-hash refresh, §9.3); the costs of a vault
load per step, the drains and the capture window on a large vault. Full loads and vault-wide scans also add to synchronous
`lesson.turn` and to a writing `lesson.view`: each stage that adds one measures it there, and "bounded by the number of due
checks" is not a latency bound. Lease behaviour of background jobs during exceptionally long waits. No test was run and no
model was called.
