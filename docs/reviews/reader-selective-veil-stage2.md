# Reader selective veil, stage 2: the client rework (in part)

Branch `reader/selective-veil-client`, from `origin/main` `7ad42d8871` (`mvp-0.85`, migration head 280). The design
is `reader-selective-veil-design.md` §5, §6 and §8 (§8.7: the stage list as revised); stage 1 is
`reader-selective-veil-stage1.md`. No tag, no migration, no config key, no new constant, flag or kill switch, no model
call. Device scope unchanged (the desktop only; the phone and every other origin exactly as before); the door's
default stays open (every method classified explicitly; an unclassified one answers and fails the census).

## What changed

**A. The read epoch at the begin** (RD7-76). The check's store moves its read epoch when it adopts an administration
(the begin, or a restart that finds one open), not only after an opening and at the close. On every move the desks
drop cached reads, read every pad again, remount source and video windows, and now also re-ask thread windows and
follow-along (`VideoDesk.reread`). The originals parsed before the begin are dropped in render, before the remounted
panes fetch (an effect would abort their fetches). A notice or toast already in the shell when a check starts holding
goes (RD7-78).

**B. Surfaces moved behind the door**, one at a time, each with its client handling, into a new class, *withheld*:
always answered, never refused (so a window keeps its place and a poll keeps settling), every id, place and status
kept, no words.

| Surface | Methods | While cold | Opening it costs | Comes back | Its window |
|---|---|---|---|---|---|
| Threads | `reader.ask_history` | each exchange's ids, reading, place, mode and resolution; no question, answer, citations or quote | a thread window or the history: unmeasured (as before); a named companion exchange: measured (as before), and then that exchange's words show (its stored words digested at the opening) | on the epoch, everything once released | the thread window says "closed while you answer · back when you answer" in each held exchange's place and reads again when the epoch moves (also after a failed read); the book's rail of questions remounts with its window |
| Source objects | `reader.source_objects` | id, type, status, cited passages; no quote, content (sent as `{}`, so a reader still parses it), citation quote or model record | the window's other parts: unmeasured (as before) | on the window's remount | the Notes rail says a held result is closed |
| Notes on a book | `reader.source_annotations` | every annotation's id, kind, anchor and placement (a highlight still lands); no note's words; a segment's quote and the raw selection only when the passage they quote is not held | a note: unmeasured (as before) | on the window's remount | the Notes rail says a held note is closed and offers no edit (an edit would start blank) |
| A video's chapters | `chapters.list`, `chapters.job`, and follow-along's chapter in `reader.follow_along` | id, times, state; no title; topics by id only; the poll's status always | the window's other parts: unmeasured (as before) | on the video window's remount; follow-along asked again | a held chapter is named by its time and names no topic |

**C. The original's pages** (RD7-77). The host's `llpdf` protocol serves an original by its content-addressed file
name and by nothing else, and the desks learn that name only from `reader.pdf_view`. While cold, that read now sends no
file name (`originalClosed`) for a reading with a held passage anywhere (with page geometry or without, so a text-only
extraction is covered) or one the server cannot place yet. The pages are not fetched; the window says "the original's
pages are closed while you answer · back when you answer"; the remount on the epoch fetches them once released. The
Rust protocol is unchanged (no `cargo check` needed): the door decides before the name is sent, and the parsed
originals from before the begin were dropped (A). A book's own figure images ride in its passages' assets, veiled with
the passage. The shell's notice strings: A.

**D. Deleted from the client.** The CSS selectors built from ids the server named (`veilSelector`, and the hold's
`attr`/region lookups): an id holding a newline made the selector throw, and the hold's layout effect with it.
`veilTargets` matches each element's attribute value in code (`byAttr`, `firstByAttr`); the selector tests now check
where each veil lands in a page (RD7-79's selector half). **Not deleted:** `hold.ts`, `VeilLayer`'s pills and prints,
`visibleNow`, revisions and standing, `check.protect_more` and its pinned RPC entries. The hold is an allowlist over the
whole page, and these surfaces are still covered only by it: the companion (its thread, history and ask poll), lessons
and lesson lists, the notes panel's own notes (`notes.*`), Show me figures and their polls, ink lists and transcription
polls, library answers and their poll, kept comparisons, the union read and vault files. Each needs its own closed
state and re-read before its server read can withhold words (the companion's thread lives in client memory built from
ask polls; lessons have several loaders and a turn protocol), so they stay open on the server and on the client hold,
as the brief allows. With the hold mounted, its paint checks in the harness stay too.

**E. Late text in a pad** (RD7-94). Fixed by one rule on the version's recorded provenance
(`pad_block_versions.provenance`, already stored): while cold, new words show only if the learner wrote them
(`learner`, `learner_correction`); a transcription, a copied reply, a quote or LearnLoop's own write after the begin
is held as words already there are, in `pad.get` and in a pad's search row. Opening such a block is measured, as any
text block's opening, and its measured words then show.

## Every case stricter than today

Only on the desktop, only while the check is cold and not released, and only where the client's hold already kept the
same content off the screen (none costs a cold check: a withheld reply writes nothing, and every opening costs what it
did):

1. Thread exchanges, source objects, notes' words, held passages' quotes in highlights, chapter titles and topics are
   sent without words (main sent them; the hold covered them).
2. The original's file name is not sent for a reading with a held passage (main sent it; the hold left the pages'
   canvas unpainted).
3. New pad words a transcription or a copied reply wrote after the begin are sent empty (stage 1 sent them; the hold
   covered the pad whole).
4. A held note in the Notes rail offers no edit until released (under the hold nothing in the rail took input).

No surface is refused that was not refused before; no poll or cancellation is refused; "Not right now", drafts,
sessions and Today are untouched; TE6 exam-class items and delayed checks refuse all help as before.

## Persisted meaning: no tag

Nothing written changed: the door shapes replies and writes nothing; `expose` writes the same reveal rows. Replay
identity (`test_what_an_opening_writes_is_todays_measure_of_the_stored_text_and_a_rebuild_changes_nothing`) and the
existing rebuild equality tests pass unchanged.

## Tests

- `tests/test_check_door_withheld.py` (new): per moved surface, cold (places, no words), the opening's cost as before,
  released or answered or "not now" (everything), another origin (as before) and a restarted desktop (still withheld);
  the chapter poll always settles; the original closed through the handler and in a unit test.
- `tests/test_check_open_door_census.py`: the withheld class in the census; a spy proves every withheld handler runs
  while cold (never refused); the reply sweep now plants a source object, a note, a highlight on a held passage and a
  chapter, and reads `reader.ask_history`, `reader.source_objects`, `reader.source_annotations` and `chapters.list`.
- `tests/test_check_view_veil.py`: pads by provenance (a late transcription held, then opened and shown; a copied
  reply held in the pad and in search; the learner's own line shown).
- Vitest with server-shaped replies: the thread window (closed line, re-read on the epoch, after a failure, no retry on
  its own), the Notes rail (a held result and a held note), the requests hook (a held source object parses), the PDF
  surface (closed, no pane, no error; shown after a re-read), the chapters panel and follow-along re-ask, the store's
  read epoch, where a veil lands (ids with quotes, brackets, backslashes, newlines).

## Assertions changed

- `test_check_view_veil.py::test_while_cold_pads_send_structure_…`: `reader.ask_history` was asserted to answer with
  its words while cold (as main); it now answers with places and no words (moved behind the door).
- `test_check_view_veil.py::test_while_cold_a_pad_shows_words_written_since_…`: a transcription landing after the
  begin was asserted shown; it is now held until opened (RD7-94), and the test opens it and sees it.
- `test_check_open_door_census.py`: `reader.ask_history`, `reader.source_annotations`, `reader.source_objects` and
  `chapters.list` left the must-stay-open list (they must always answer instead, which the new withheld test proves).
- `checks.test.tsx`: the selector-string assertions became where-it-lands assertions (the selectors are deleted).
- The desk harness: the pills' words since stage 1, and the veil walk plants again after the answer's remount (RD7-95).

## The desk harness (headless Chromium on 127.0.0.1, memory-capped, private HOME and profile)

Built with `vite.desks.config.mjs` and driven by `scripts/desk_harness/run.py` over the fixture sidecar (project-authored
fixtures, no learner data), in a 5 GB scope with a private HOME under the implementer's cache directory; screenshots
kept there (`checks-marker`, `checks-open`, `checks-companion`, `checks-measured-practice`, `checks-answered`,
`checks-overlay`, `sweep-*`).

- `--only checks,veilsweep`: 58 passed, 0 failed (before the two harness fixes: 55 passed, 3 failed, RD7-95).
- Every runner: 247 passed, 0 failed.
- What the check flows showed: the begin reads the book's view and every pad again; the begun card sits at its host
  with the covered passages placeholder-veiled ("hidden while you answer · show it") and the uncovered ones readable,
  every other window closed; a covered passage's pill says the cost first, records a `span` exposure, the card says
  "you looked at source passages first · this answer counts as practice", and the book reads its view again; the
  unmeasured companion opening, the answer (practice reason), the restart's card centred near the top with its veils,
  and "not now" (twice) behave as before. The veil walk over every window kind finds nothing held showing.
- Seen in the screenshots, not changed here: a region's "closed while you answer · open it" pill can sit over readable
  book text near a window's top (where the hold places a region's pill).

## Gate

- Fail-first against the branch point (`7ad42d8871`'s `src`, `migrations` and head fixture first on pytest's path):
  15 of the 32 tests in the three door files failed (the withheld class, the closed original, threads, source objects,
  notes, chapters, the late transcription and copied reply, the census and the sweep); vitest's read-epoch test failed
  with the controller change removed.
- Targeted gate (`scripts/affected_tests.py --base 7ad42d8871`, the named gate files, the door files and every
  `test_mobile*` file: 539 files in six chunks at `-n 4`, memory-capped, behind the suite lock,
  `-m "not arc_close"`): 10,290 passed, 38 skipped, 1 xfailed, 0 failed (identity pins, ratchets with nothing risen,
  architecture, the protection surface matrix and sets, reveal-read identity, the mobile tests among them).
- `ruff check`, `lint-imports` (56 kept), the gate partition (36,996 collected: landing 36,930 + arc_close 66), the
  four vault validators: pass. References regenerated and committed; a second run changed nothing.
- Client: `npm run typecheck` clean; `npm run frontend:build` built; vitest over every file under `screens/desks`,
  `screens/reader` and `app` (279 files with tests): 2,877 passed, 0 failed. No Rust changed (no `cargo check`).

## Not verified

- The real WebKitGTK app was not launched; the harness runs headless Chromium over the fixture sidecar, which does not
  implement the server's door (its replies are not placeholders). The door's replies are tested in pytest.
- A measured opening that costs nothing was not driven in the harness (the fixture's pad stack is not in view on the
  check's desk); it is covered in pytest (`test_a_named_exchange_opened_…`, the pad and passage tests).
- No owner copy was opened; the door's added cost per withheld read on a large vault was not measured (one extra
  query for exchanges with grants; the original's check reads the reading's span list once).
