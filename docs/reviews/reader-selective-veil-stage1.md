# Reader selective veil, stage 1: the desktop's door over the book, pads, search and comparison cells

Branch `reader/selective-veil-build`, from `origin/main` `c3ad65eb33` (`mvp-0.85`, migration head 280). The design
and its revisions are `reader-selective-veil-design.md` §8 (Q1 the hybrid, Q2 no: the overlap rule stays on the check
path, Q3 yes, Q4 to Q7 the defaults, Q8 overridden). No tag, no migration, no config key, no new constant, no model
call.

**History.** Round 1 closed every surface but the book on every device; round 2 narrowed the door to the owning
device and to reads of desk content; round 3 (this text, the orchestrator's ruling on the second review) shrinks it to
four surfaces, keeps the held book passages exactly main's, holds pad words by content against a row marker, and
writes the release once.

## What the door covers

**Device.** Only requests with no remote origin: the desktop sidecar, where inline checks are begun (their RPCs are
desktop-only). The phone host and any other remote origin answer exactly as on main; only the check's existing
conflict rules for its own candidate items apply there. The CLI, the TUI and MCP do not dispatch through the
sidecar's registry and are not covered (MCP keeps its own withholding policy).

**Surfaces, server-side** (`learnloop_sidecar.check_door`; the census by class, all 557 registered methods):

| Class | Count | Methods | While a check is cold, on the desktop |
|---|---|---|---|
| book | 6 | `reader.render_view`, `passage.content`, `reader.follow_along`, `reader.pdf_view`, `search.everything`, `search.job` | a held passage is a `checkHidden` placeholder (place and ids kept; no words, math or assets) unless opened; a search row of the learner's own keeps every field and sends no words unless an opening measured exactly them |
| granted | 1 | `pad.get` | a block's words are held if those words were already in a pad when the check began, unless an opening measured exactly them; words written since show |
| compare | 4 | `pad.compare_table.create_from_compare`, `.add_source`, `.add_row`, `.refresh_cell` | a cell quoting a held passage is veiled by the table's own rule, from the check's held set (not from what the desks reported: RD7-75) |
| closed | 1 | `pad.export_markdown` (no client calls it) | refused, `check_open` |
| open | 545 | everything else (`check_door_open`) | as on main |

A method in no class answers as always at runtime; the census fails until it is classified.

**What stays on the client's hold, as on main** (open on the server; they move behind the door in the client rework):
threads and the companion's exchanges and history, lessons and lesson lists, notes and margin notes, the union read,
chapter lists, library answers and kept comparisons, figures and their explanations, ink lists and transcriptions,
source objects (`reader.source_objects`), vault files, and every job poll (companion ask, ink transcription, Show me,
library). The four job-start refusals main already had (companion ask, ink transcription, Show me, a lesson's turn)
are unchanged.

**The held book passages are exactly main's** (`check_view.GiveAway`, used by both the door and
`inline_administration.protection`): the commitment's anchors, the sections judged to treat the check's learning
objects and their host sections, and any passage the section map cannot place; an LO with no coverage judgment holds
its host readings whole, and unreadable coverage or no host holds every reading. An item's recorded provenance and a
book's recorded solution are not in it: they wait for the Decider's verdicts (a later stage).

**Pads by content.** Begin writes, in its own transaction, a `begun` event on the administration with the last pad
block version row that existed (`check_view.pad_versions_now`: a monotonic row number, never a time). While cold,
`pad.get` (and a pad search row) holds a block whose body some version up to that row already had, in any pad; new
words show whichever write made them. A move, a copy, a "keep both" or a replayed receipt of words that were already
there is held; an edit after a grant is new words and shows. Round 2's authorship tracking is deleted.

**Release, written once.** The first time no candidate of the check can be served cold (the scope the Check once
decision uses: a reveal on the item or its learning object, a hold, standing exposure, the check settled), a
`released` event is written on the administration (`inline_administration.mark_released`), both at the moment that
causes it (after every charged opening, including leaving the desks) and by the door when a read finds the view no
longer cold. `check_view.released` reads it first; the same administration is never cold again, even when the hold
that caused it lapses. A new begin is a new administration. No migration: `exposure_json` carries both events.

**Openings** cost exactly what they cost on main (`revealed()`, the existing cutoff); a measured one records a grant
of what the server measured.

## Tests

- `tests/test_check_open_door_census.py`: every registered method is in exactly one explicit class (compared with the
  registry, not with a default); what must stay usable is open (Today, practice, drafts, submits, sessions,
  cancellations, every job poll, and the reads the client hold covers); each covered method carries its class and an
  unclassified one is returned unwrapped; a spy proves the closed handler never runs while cold and does run off the
  desktop; with no check or once released the door does nothing; the reply sweep over every covered read (planted
  strings in a covered passage, an anchored passage, a covered caption, a pad block and a compare cell) finds none.
- `tests/test_check_door_scope.py`: another origin reads as on main while a desktop check is cold, also with the
  desktop gone; on the desktop, drafts, sessions, plans, job lists and cancellations answer; an abandoned check is
  reachable after a restart and resolves; a release survives the hold's lapse, and so does one caused by a sibling
  candidate under the same learning object (the administered item scored nothing).
- `tests/test_check_view_veil.py`: the book veiled per passage; pads by content (typed words and a late
  transcription shown; a moved block and a copy of earlier words held; a granted block shown, then edited: shown);
  an imported exercise's book solution outside the held set reads in full and writes nothing; the export refused;
  threads, the companion's history, notes, the union read, pad lists, lessons and chapters answer as on main; search
  rows; the three outcomes of a measured opening; an unmeasured opening; "not now" and an answer close the view; the
  held-item door first; replay identity.

## Persisted meaning: no tag

Where the measuring happens moved; what it writes did not. `expose` writes the same reveal rows (same items, LOs,
amounts, basis, ids) from the same stored text with the same `revealed()` and cutoff; the exposure event gains a
`granted` list in `check_administrations.exposure_json`, a WORKFLOW row nothing derived reads. Reveal rows are raw
events written live; replay reads them and never measures again. Proof:
`test_what_an_opening_writes_is_todays_measure_of_the_stored_text_and_a_rebuild_changes_nothing` (the row's amount
equals `revealed(stored text, key)`; the reveal ledger, attempts, schedule state, commitment events and mastery are
equal after `rebuild_derived_state`), with the existing rebuild equality tests in `test_reader_rd7a_inline_checks.py`
unchanged and passing. The door refuses or substitutes replies; it writes nothing.


## Every case stricter than main

Only on the desktop, only while the check is cold and not released, and only where main's client hold already kept
the same content off the screen: none costs a cold check (a placeholder or a refusal writes nothing, and openings
cost what they did).

1. Held book passages are sent as placeholders (main sent their words and the client painted over them).
2. Pad words that were already there are sent empty (main sent them; the client held the pad window whole).
3. Search rows of the learner's own are sent without words (main sent them; the client held them).
4. Compare cells quoting held passages are veiled by the check's held set, not by what the desks reported (main
   veiled them by the reported set only).
5. `pad.export_markdown` is refused (no client calls it).

## Accepted residuals (ledger rows for the client rework)

- Words that first appear after begin show in `pad.get` whatever wrote them: an ink transcription or a queued "copy
  the reply" insertion landing after begin shows its text (RD7-94).
- The reads the client's hold covers stay open on the server, as on main: threads, lessons, notes, companion, polls,
  source objects and the rest listed above (RD7-93).
- Session checkpoints (`get_session`, adoption, `load_vault`) are open and sent as on main: another session's own
  draft and transcript are not this check's desk content.
- As before: content the desks loaded before begin stays in client memory under the hold, the original's page images
  and figure images come from host protocols (RD7-76 to RD7-79); two desktop apps on one vault both count as the
  owning device, as with main's hold.

## What the client does

- Pills say "hidden while you answer · show it" (a book's passage, a figure on one, a search row naming one) or
  "closed while you answer · open it"; the cost lines are unchanged.
- A read epoch moves on every recorded opening and on the check's close: cached reads are dropped, pads read again,
  source and video windows remount, and the mounted search panel searches again. (Known: the remount dropped typed text
  and the PDF pane's state, and could read a render cached before the change, RD7-96 and RD7-97; fixed after stage 2:
  the windows now read their veiled views again in place, `reader-selective-veil-stage2.md` "After stage 2".)
- Search rows the server holds render the check's words before any formatter.
- Round 2's closed line for a refused pad read is removed (`pad.get` is never refused).
- Still the client's, unchanged: `hold.ts`, the pills' dialogs, `visibleNow`, `veilSelector`, revisions,
  `check.protect_more`, the app gate.

## Stages

- **Client rework (next):** the desks read their windows again at begin; threads, lessons, notes, the companion, job
  polls and source objects move behind the door with closed lines that recover on the read epoch; `hold.ts`, prints,
  revisions, `check.protect_more` and `visible` go; the host's page and figure protocols ask the door.
- **Decider verdicts:** replace the overlap measure on the check path and widen the held set with judged passages
  (provenance, book solutions); a migration, a tag, an identity pin.
- **Owner's option:** Today's cold administrations under the same predicate.

## How the second review's findings were resolved

| Finding | Resolution |
|---|---|
| Blocker: book solutions and provenance held beyond main | fixed: removed from the held set in `check_view` and `protection`; test |
| Major: running jobs' polls stuck on `check_open` | moot by scope: every poll is open |
| Major: closed thread and lesson windows broken after opening or answering | moot by scope: their reads are open, the client hold covers them as on main |
| Major: authorship granted the wrong versions | fixed by replacement: pads by content against the begin's row marker; authorship deleted |
| Major: a sibling's charge re-arms the door after the hold | fixed: the release is written once, in the eligibility scope, and read first; test across the lapse |
| Major: `reader.source_objects` open | accepted for this stage (main returned it; the client hold covers it); RD7-93 |

## Assertions changed

- `test_reader_rd7a_inline_checks.py::test_rd7_5_…`: "nothing recorded" now leaves out the begin's `begun` marker,
  and "one opening" counts openings (the release the opening wrote is not one); a retry still returns the same record.
- `checks.test.tsx` "says before it opens that a note always makes the answer practice": the note's pill reads the
  closed words and is found by its ref; the cost assertions are unchanged.

## Not verified

- The desk harness (real webview) was not run; client changes are checked in vitest only.
- No owner copy was opened; the door's cost per covered read while cold was not measured on a large vault (with no
  check open it does two SQL reads; the pad rule adds one query per `pad.get`).

## Gate (round 3)

- Fail-first against the round-2 tip `cc733db71e` (its `src`, `migrations` and head fixture exported and first on the
  path): the book-solution test (the passage was a placeholder), the pads-by-content test (a late transcription's new
  words were held), the sibling-release test (`cold` after the hold's lapse, expected `practice`) and the
  reopened-reads test (`check_open`) failed, 4 of 4.
- Affected tests (`scripts/affected_tests.py --base c3ad65eb33`, the named gate files and every `test_mobile*` file:
  726 files in eight chunks at `-n 4`, memory-capped, behind the suite lock, `-m "not arc_close"`): 13,622 passed, 42
  skipped, 3 xfailed, 0 failed (identity pins, ratchets with nothing risen, architecture, the protection surface
  matrix unmoved, reveal-read identity and the mobile tests among them).
- `ruff check`, `lint-imports` (56 kept), the gate partition, the four vault validators: pass. References regenerated
  and committed; a second run changed nothing.
- Client: `npm run typecheck` clean; vitest 181 passed in the twelve check, store, shell, gate, source-window and
  search files.
