# Reader selective veil, stage 1: the server door and the book veil

Branch `reader/selective-veil-build`, from `origin/main` `c3ad65eb33` (`mvp-0.85`, migration head 280). The design
and its revision for the owner's answers of 2026-12-05 are `reader-selective-veil-design.md` §8 (Q1 the hybrid, Q2
no: the overlap rule stays on the check path, Q3 yes, Q4 to Q8 the defaults). No tag, no migration, no config key, no
new constant, no model call.

## What was built

**One predicate**, `learnloop.intent.check_view.view(vault, repository, covered=…)`:

- `none`: no inline administration is open (or the vault is below `mvp-0.69`);
- `cold`: one is open and some current candidate of its check can be served cold now (`CheckState.eligible`);
- `practice`: one is open and none can (an opening reached the cutoff, a measured opening with a positive cost put the
  check on its hold, an unmeasured opening, the item opened as practice, or the check is no longer pending).

While `cold` it answers `passage_hidden(extraction, span)` from the **give-away set** (`GiveAway`, computed per read
from the check's current candidates and the ones its administration froze): the candidates' recorded provenance
(`source_refs[].span_ids`), the commitment's anchors, the book's recorded solution to an imported exercise
(`source_exercise_imports.verification.book_solution.span_ids`), the sections judged to treat the check's LOs and their
host sections, and any passage the section map cannot place; an LO with no coverage holds its host readings whole,
and unreadable coverage or no host holds every reading (fail closed, as before). `inline_administration.protection`
now uses the same `GiveAway`, so the client's veils and the server's placeholders come from one rule (the client's
veil set gains the provenance and book-solution passages it lacked).

**The door** (`learnloop_sidecar.check_door`), run by `registry.method` around every registered method, inside the
held-item door (a held item is refused in its own words first, as before):

| Class | Methods | While cold |
|---|---|---|
| open (55) | the check's protocol, the app's lifecycle and settings, session bookkeeping, "Not right now" (`practice.defer_not_now`), the desks' layout, the goal band, lens and choices (they mask the begun check themselves), the library's book names, `reader.saved_place`, writes of the learner's own words and strokes (`pad.apply`, `ink.save`, `ink.erase`), `reader.log_activity` | as always |
| book (6) | `reader.render_view`, `passage.content`, `reader.follow_along`, `reader.pdf_view`, `search.everything`, `search.job` | a passage in the give-away set is a placeholder that keeps its place and ids (`checkHidden`, no words, math or assets) unless opened; a search row that is not a book's passage keeps where it opens and no words |
| granted (1) | `pad.get` | the pad's blocks with their ids, kinds and order; words only for a block an opening measured (same digest) or one the learner wrote during the check |
| closed (495) | every other method, and any method added later | refused, `check_open`, `{administrationToken, closed: true}` |

**Openings** (`inline_administration.expose`): unchanged in what they cost. A measured opening is still charged
`revealed(text, key)` on every candidate, with `text` the server's stored text of the ref (`_text_of`, as before);
it now also records a **grant** in its exposure event (`granted: {spans, blocks, exchanges}`: the passage, or the block
or exchange with the digest of the words measured). An unmeasured opening is still charged at the cutoff. Nothing
else in `expose` changed. Once the view is `practice`, every read returns everything.

**RD7-75 fixed**: while cold no compare cell is sent (`pad.get` sends a compare table as a block with no payload; the
compare RPCs and `pad.export_markdown` are closed), whatever the desks reported.

## The census

`tests/test_check_open_door_census.py`:

- every registered method is in exactly one class; every listed name is registered; the closed class is the rest;
- every method but the open ones is behind the door (the registered handler carries its class);
- with a cold view, every one of the 495 closed methods is refused before its handler runs (called with parameters no
  handler could read);
- with no check open, or once the answer is practice, the door does nothing;
- an open method's handler reads none of the text readers a check holds (document blocks or IR, the render payload,
  pad views, companion or ask history, the union read, passage content, question events, annotations, notes, pad
  bodies, compare tables, search): a later edit that makes one read them fails here (this is how `reader.pdf_view`,
  first listed open, was found to carry each block's extraction text: it is a book read now);
- **the reply sweep**: a vault with planted strings in a covered passage, the commitment's anchored passage, a video's
  covered caption, a pad text block, a compare cell and a Reader exchange; a check begun; every book and granted read
  and the open reads the desks make called; no planted string in any reply, and the ordinary passage reads.

`tests/test_check_view_veil.py` (per surface): the book veiled per passage keeping its place, a video's transcript
the same; pads with structure only; threads, history, notes, the union read, pad export and Today closed; search rows
without words; a measured opening that costs nothing shows only what it measured (a passage, a pad text block) and
leaves the rest held; a measured opening at the cutoff (the whole key) and one under it (a hold) bring everything
back; an unmeasured opening (a note) brings everything back; the learner's own words typed during the check show;
"not now" and an answer close the view and charge nothing more; the held-item door runs first; replay identity.

## Persisted meaning: no tag

Where the measuring happens moved; what it writes did not. `expose` writes the same reveal rows (same items, LOs,
amounts, basis, ids) from the same stored text with the same `revealed()` and cutoff; the exposure event gains a
`granted` list in `check_administrations.exposure_json`, a WORKFLOW row nothing derived reads. Reveal rows are raw
events written live; replay reads them and never measures again. Proof:
`test_what_an_opening_writes_is_todays_measure_of_the_stored_text_and_a_rebuild_changes_nothing` (the row's amount
equals `revealed(stored text, key)`; the reveal ledger, attempts, schedule state, commitment events and mastery are
equal after `rebuild_derived_state`), with the existing rebuild equality tests in `test_reader_rd7a_inline_checks.py`
unchanged and passing. The door refuses or substitutes replies; it writes nothing.

## What each opening costs now, against before

| Opening | Before | Now |
|---|---|---|
| a book passage, a transcript passage | measured | measured (same amounts) |
| a pad window with text blocks | measured over the blocks the client listed | the same; a pad read after begin now lists its block ids with no words, so the client can still name them |
| a companion exchange named on the tutor tab | measured | measured |
| a search row naming a passage, block or exchange | measured | measured (rows are sent without words) |
| a note, a figure, a lesson, ink, a thread window, the history tab, a region, leaving the desks | unmeasured (practice) | unmeasured (practice) |

**Stricter than today** (every case found):

1. Another surface or device reaching any closed method while a check is cold is refused (Q8's default), Today on the
   phone included. Refusal writes nothing, so no cold check is lost; the phone cannot practise while a desktop check
   is cold.
2. A pad block written in the same second the check opened is held (stamps compare to the second); opening it is a
   measured opening (zero cost unless it states the answer).
3. The job refusals (companion ask, ink transcription, Show me, a lesson's turn) still hold until the check closes, as
   before, even once the answer is practice; reads return at practice, these jobs do not yet (not stricter than
   before, but stricter than Q3 read literally).

## What the client changed (and what it still does)

- The pills say "hidden while you answer · show it" on a book's passage, a figure on one or a search row naming one,
  and "closed while you answer · open it" on everything else (`model.labelOf`). The cost lines before an opening are
  unchanged: a measured surface says it may count as practice only if it shows the answer; an unmeasured one says it
  does.
- A pad the server closes shows "closed while you answer · open it" instead of an error (`store.errorText`).
- The controller moves a read epoch on every opening the server recorded and on the check's close; the desks then
  drop cached reads (`invalidateAll`), read every loaded pad again (`refreshPad`) and remount source and video windows
  (their key carries the epoch), so a placeholder read while cold is replaced by what the server now sends.
- Still the client's, unchanged: `hold.ts` (the DOM hold, prints, regions), `VeilLayer.tsx`'s pills and dialogs,
  `visibleNow`, `veilSelector`, the revisions and `check.protect_more`, the app gate. Content the desks loaded before
  begin stays in client memory under the hold.

## What remains, by stage (`reader-selective-veil-design.md` §8.2)

- **Stage 2 (the client simplified):** the desks read their windows again at begin (so nothing loaded before begin is
  in memory); placeholders and closed lines rendered by the windows themselves; `hold.ts`, the prints and revisions,
  `visibleNow`, `veilSelector`, `check.protect_more` and the `visible` input deleted; the host's original-page
  (`llpdf://`) and figure-image protocols ask the door; the harness's paint checks become DOM-absence checks. Closes
  the client halves of blockers 1, 2, 3 and 13, and blockers 6 (rest), 7 (client) and 14 (ledger RD7-76 to RD7-79).
  Blocker 4 stays accepted (a learner-authored name).
- **Stage 3:** Decider verdicts replace the overlap measure on the check path (a migration, a tag, an identity pin).
- **Owner's option:** Today's cold administrations under the same predicate.

## Assertions changed

- `test_reader_rd7a_inline_checks.py::test_an_answer_on_another_surface_while_the_reader_holds_the_check_answers_nothing`:
  Today's answer through the sidecar is now refused `check_open` and records nothing (asserted); the rest of the test
  submits that answer through the attempt service's handler directly (behind the door) and keeps every assertion.
- `test_reader_rd7a_inline_checks.py::test_rd7_15_a_card_moved_by_an_answer_elsewhere_is_superseded_on_recovery`:
  the answer elsewhere is submitted behind the door (same reason); assertions unchanged.
- `test_sidecar_transport.py::test_duplicate_method_registration_fails_loudly`: the registry now wraps every handler
  in its doors, so the kept handler is compared through `inspect.unwrap` (still the first, never the replacement).
- `checks.test.tsx` "says before it opens that a note always makes the answer practice": the note's pill now reads the
  closed words, so it is found by its ref; the cost assertions are unchanged.

## Not verified

- The desk harness (real webview) was not run: the rules allow no GUI or browser launch from this worktree. The remount
  on a read epoch and the rendered placeholders were checked only in vitest.
- No owner copy was opened: whether a real vault's coverage makes the veil as selective as the fixture's.
- The door's cost per read while a check is open (it builds the serving view and the give-away set on every non-open
  call) was not measured on a large vault.

## Gate

- Affected tests (`scripts/affected_tests.py --base c3ad65eb33`, 705 files, plus the named gate files, 712 in eight
  chunks at `-n 4`, memory-capped, behind the suite lock, `-m "not arc_close"`): 13,471 passed, 42 skipped, 3 xfailed,
  2 failed. The two failures were fixed in `77ac16dc9e`: the duplicate-registration test (above), and the structure
  ratchet (the import-cycle count had risen by 4, `check_view` and `inline_administration`, `check_door` and the
  registry; both cycles cut; and one `inspect.getsource` assertion, replaced by a syntax-tree read). After the fix:
  the inline-check, identity and census files again, 1,276 passed; the ratchet, architecture and transport files,
  103 passed.
- Identity pins, `test_reveal_read_identity.py`, the protection surface matrix (unmoved: the door adds a refusal layer
  and no surface row changed), the retired-config, layout, defaults-golden and CLI-help tests: pass.
- `ruff check`, `lint-imports` (56 kept), the gate partition, the four vault validators: pass. References regenerated
  and committed; a second run changes nothing.
- Client: `npm run typecheck` clean; vitest 171 passed in the ten check, store, shell, gate and source-window files.
