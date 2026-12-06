# Reader selective veil, stage 1: the desktop's door and the book veil

Branch `reader/selective-veil-build`, from `origin/main` `c3ad65eb33` (`mvp-0.85`, migration head 280). The design
and its revision for the owner's answers of 2026-12-05 are `reader-selective-veil-design.md` §8 (Q1 the hybrid, Q2
no: the overlap rule stays on the check path, Q3 yes, Q4 to Q7 the defaults; Q8 overridden, below). No tag, no
migration, no config key, no new constant, no model call.

**Round 2 (the orchestrator's ruling on the adversarial review of `29ffd7cd90`): the door's scope is narrowed.**
Round 1's door refused about 495 methods on every device by default; that was far stricter than main, where only the
desks hid anything. Now the door acts only on the device that owns the check, only on reads of desk content, every
method is classified explicitly, a release is durable, and a pad block's words show by authorship, not by time.

## The door now

**Which device.** An inline check is begun only on the desktop (its RPCs are desktop-only), and only the desktop's
desks hid content on main. So the door acts only on requests with no remote origin (the desktop sidecar, which serves
the one desktop app; one desktop app per vault is the case main's client hold covered). The phone host and any other
remote origin answer exactly as on main: only the check's existing conflict rules for its own candidate items apply
there, and nothing new is refused or written. This overrides the design note's Q8 default (refuse other devices). The
CLI, the TUI and MCP do not dispatch through the sidecar's registry at all, so the door does not cover them; MCP keeps
its own withholding policy.

**Which methods** (`learnloop_sidecar.check_door`, `check_door_open`; every one of the 557 registered methods is in
exactly one class):

| Class | Count | While a check is cold, on the owning device |
|---|---|---|
| open | 487 | as on main: Today, practice on any item, drafts and submits, sessions and adoption and their checkpoints, settings, ingestion, jobs, polling, cancellation, the desks' layout, the goal band and lens (they mask the begun check themselves), the check's own protocol, the app's lifecycle |
| book | 6 | `reader.render_view`, `passage.content`, `reader.follow_along`, `reader.pdf_view`: a passage in the give-away set is a `checkHidden` placeholder that keeps its place and ids and sends no words, math or assets, unless opened; `search.everything`, `search.job`: a book's row as sent, a passage row as its passage, a learner's row (note, gap, pad, thread, exchange, lesson) with every field kept and every non-structural string empty, unless an opening measured exactly its words |
| granted | 1 | `pad.get`: blocks with ids, kinds and order; words only for a block whose body an opening measured (same digest) or a version the learner wrote through `pad.apply` during this check |
| closed | 63 | reads of desk content: pad lists, proposals, drains, carried questions, comparison tables, exports, lenses and salience; companion and Reader exchanges and transcripts; notes, the union read, other books' passages and correspondents, source flow, chapters, recaps, library answers and kept comparisons; lesson content; figures and their explanations; ink lists and transcriptions: refused, `check_open` |

A method in no class answers as always at runtime; the census fails until it is classified. The four job refusals
that were on main (companion ask, ink transcription, Show me, a lesson's turn) are unchanged.

**The predicate** (`learnloop.intent.check_view.view`): `none` (no open administration, or not the owning device),
`practice` (the administration is released, or no candidate can be served cold now), `cold` otherwise.
`released(admin)` reads the administration's own exposure record: its item opened as practice, an unmeasured opening,
leaving the desks, or a measured opening charged any amount on the administered item (today's rule makes that
practice or puts the check on its hold). It is durable: a hold that lapses does not make the same administration
cold again (round 1 re-armed). A new begin is a new administration. No migration: the release is derived from
`exposure_json`, which every opening already writes.

**The give-away set** (unchanged from round 1): the candidates' recorded provenance, the commitment's anchors, the
book's recorded solution to an imported exercise, the LO's covered and host sections, unplaced passages, computed per
read; `inline_administration.protection` uses the same set.

**Openings** cost exactly what they cost on main (today's `revealed()`, the existing cutoff). A measured one records a
grant of what the server measured (the passage; a block or exchange with the digest of its words).

**Authorship.** `pad.apply` on the owning device while cold records on the administration the (block, version) pairs
it wrote with the learner's own words (an accepted insert or edit carrying a body), as an `authored` exposure event
that charges nothing (`inline_administration.note_authored`). A move, an inherited payload, a transcription landing
late, any write of LearnLoop's own, or a granted block whose body changed another way is held. This replaces round 1's
timestamp rule (and its same-second false hold).

## The census

`tests/test_check_open_door_census.py`: every registered method is in exactly one explicit class (the expected set is
the registry itself, not a default); the methods that must stay usable while cold (Today, practice, drafts, submits,
sessions, cancellations, polls, the check's protocol) are open; each content read carries its class and an
unclassified method is returned unwrapped; with a cold view a spy proves no closed handler runs, and off the owning
device the same spy runs; with no check or once released the door does nothing; the reply sweep (planted strings in a
covered passage, an anchored passage, a covered caption, a pad block, a compare cell and a Reader exchange; every book
read, `pad.get`, search, and the open reads the desks make) finds none. Round 1's syntax-tree audit of open handlers
is gone: with the open class now the default for everything that is not desk content, the explicit classification is
the census.

`tests/test_check_door_scope.py`: another origin reads as on main while a desktop check is cold, also after the
desktop process is gone; on the owning device drafts, sessions, plans, job lists and cancellations answer while cold;
an abandoned check is reachable after a restart and resolves (an opening, "not now"); a released administration
stays released after its hold lapses.

`tests/test_check_view_veil.py`: per surface, as in round 1, plus the authorship rule (typed during: shown; a moved
granted block: shown, its words unchanged; a block rewritten outside the learner's edit: held; a moved block never
opened: held) and search (held rows keep every field; a measured opening of a row restores exactly its words; changed
since: held again).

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

## What each opening costs, against main

Unchanged in every case: passages and transcript passages, pad text blocks, named companion exchanges and search rows
naming one of those are measured (the same amounts); notes, figures, lessons, ink, thread windows, the history tab,
regions and leaving the desks are unmeasured (practice).

**Stricter than main** (every case, each on the owning device only, while the check is cold and not released):

1. The 63 closed content reads are refused. On main the desks' hold kept the same content off the screen, so the
   learner saw none of it either; a refused read writes nothing and costs no cold check. Reason: the server, not the
   client, now keeps it unsent.
2. The book reads send placeholders for held passages and `pad.get` sends held blocks without words. On main the
   client had the words and painted over them. Reason: as above; an opening (measured as before) brings them back.
3. Search rows of the learner's own are sent without words. On main the client held them. Reason: as above; a
   measured opening of a row restores exactly its words.

Nothing is stricter on any other device, and nothing that is not desk content is refused anywhere.

## Accepted residuals

- **Session checkpoints are open and sent as on main** (`get_session`, adoption, `load_vault`): another session's own
  draft and saved teach-back transcript are that session's state, not desk content of this check, and main returned
  them too. Proportionate: reading them needs the learner to resume another session mid-check.
- Content the desks loaded before begin (client memory, under the hold), the original's page images and figure
  images (host protocols), a learner-authored name in a window head: as in round 1, for stage 2 (RD7-76 to RD7-79) or
  accepted.
- Another device reading during a desktop check (the phone): as main, by the ruling; the check's own conflict rules
  for its candidates still apply there.

## What the client changed (and what it still does)

- Pills say "hidden while you answer · show it" (a book's passage, a figure on one, a search row naming one) or
  "closed while you answer · open it" (everything else); the cost lines are unchanged.
- A pad the server closes shows the closed line (`store.errorText`).
- A read epoch moves on every recorded opening and on the check's close: cached reads are dropped, pads read again,
  source and video windows remount, and the mounted search panel searches again (`readEpoch`).
- Search rows held by the server render the check's words before any formatter (`search/model.describeRow`).
- Still the client's, unchanged: `hold.ts`, the pills' dialogs, `visibleNow`, `veilSelector`, revisions,
  `check.protect_more`, the app gate.

## What remains, by stage (`reader-selective-veil-design.md` §8.2)

- **Stage 2 (the client simplified):** the desks read their windows again at begin (so nothing loaded before begin is
  in memory); placeholders and closed lines rendered by the windows themselves; `hold.ts`, the prints and revisions,
  `visibleNow`, `veilSelector`, `check.protect_more` and the `visible` input deleted; the host's original-page
  (`llpdf://`) and figure-image protocols ask the door; the harness's paint checks become DOM-absence checks. Closes
  the client halves of blockers 1, 2, 3 and 13, and blockers 6 (rest), 7 (client) and 14 (ledger RD7-76 to RD7-79).
  Blocker 4 stays accepted (a learner-authored name).
- **Stage 3:** Decider verdicts replace the overlap measure on the check path (a migration, a tag, an identity pin).
- **Owner's option:** Today's cold administrations under the same predicate.


## How each review finding was resolved

| Finding | Resolution |
|---|---|
| Blocker: an abandoned desktop check locks out the phone | moot by scope (the door acts only on the owning device); an abandoned check is reachable after a restart and resolves on the desktop (test) |
| Blocker: draft saves refused | fixed: open (with Today, practice, submits, sessions) |
| Major: held search rows crash the renderer | fixed: held rows keep every field, strings empty; the client renders held rows before its formatters (vitest through `SearchPanel`) |
| Major: a newer timestamp is not authorship | fixed: authorship recorded at `pad.apply`; moves, transcriptions and other writes are held |
| Major: session bookkeeping returns stored learning text | accepted with reason (above): open, as main |
| Major: cancellation blocked | fixed: open (every cancellation and poll) |
| Major: the lock re-arms when a hold lapses | fixed: durable release read from the administration's exposure record |
| Major: a measured search opening does not restore its words; the panel keeps stale rows | fixed: grants consulted per row; the panel re-searches on the read epoch |
| Not checked: an unclassified method passed the census | fixed: the census compares the explicit classes with the registry |
| Not checked: no spy | fixed: a spy proves closed handlers do not run, and do run off the owning device |
| Not checked: the "answer elsewhere" tests bypassed the registry | fixed: both restored to the branch point's text and pass through the real door |
| Not checked: hosts covered | corrected: the CLI, the TUI and MCP do not use the registry |

## Assertions changed

- `checks.test.tsx` "says before it opens that a note always makes the answer practice": the note's pill reads the
  closed words and is found by its ref; the cost assertions are unchanged.
- `test_reader_rd7a_inline_checks.py` and `test_sidecar_transport.py` are back to the branch point's text (round 1's
  changes to them are reverted).

## Not verified

- The desk harness (real webview) was not run (no GUI or browser launch from this worktree); the client changes were
  checked in vitest only.
- No owner copy was opened. The door's cost per content read while a check is cold was not measured on a large vault
  (with no check open it does two SQL reads).
- Two desktop apps on one vault (one sidecar each) would both count as the owning device; main's client hold had the
  same limit.

## Gate (round 2)

- Fail-first: the round-2 tests run against `29ffd7cd90`'s sources (exported, first on the path, with that commit's
  migrations): 13 failed (the census's four, the scope tests' three, the authorship, search-row and closed-surface
  tests, the two answer-elsewhere tests and the duplicate-registration test, both back to the branch point's text);
  the restart test passed there too (that behaviour was already right on the desktop).
- Affected tests (`scripts/affected_tests.py --base c3ad65eb33`, plus the named gate files and every `test_mobile*`
  file: 726 files in eight chunks at `-n 4`, memory-capped, behind the suite lock, `-m "not arc_close"`): 13,620
  passed, 42 skipped, 3 xfailed, 0 failed. Identity pins, structure ratchets (nothing rose), architecture, the
  protection surface matrix (unmoved), reveal-read identity, the retired-config, layout, defaults-golden and CLI-help
  tests are among them.
- `ruff check`, `lint-imports` (56 kept), the gate partition, the four vault validators: pass. References regenerated
  and committed; a second run changed nothing.
- Client: `npm run typecheck` clean; vitest 182 passed in the twelve check, store, shell, gate, source-window and
  search files.
