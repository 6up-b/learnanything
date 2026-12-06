# Reader selective veil, stage 2: what lands (a shrink)

Branch `reader/selective-veil-client`, from `origin/main` `7ad42d8871` (`mvp-0.85`, migration head 280). The design
is `reader-selective-veil-design.md` §5, §6 and §8; stage 1 is `reader-selective-veil-stage1.md`. No tag, no
migration, no config key, no new constant, flag or kill switch, no model call. Device scope and the door's default
(open; every method classified, the census unchanged from stage 1) are as stage 1 left them.

Stage 2 was meant to be the client rework. It was built, reviewed twice, and shrunk by the orchestrator's ruling: what
lands are the parts that stand alone; the client rework is deferred (below, "tried and withdrawn").

## What lands

**Late pad text by provenance** (RD7-94). While a check can be answered cold, new words in a pad show only if the
learner wrote them: the version's recorded provenance (`pad_block_versions.provenance`, already stored) is `learner` or
`learner_correction`. A transcription, a copied reply, a quote or LearnLoop's own write after the begin is held as
words already there are, in `pad.get` and in a pad's search row (`check_view.CheckView.block_shown`, `check_door`). A
synced copy sends its canonical block's words, so it is judged by the version that supplies them
(`canonical_head_version_id`), and the learner's edit of the canonical block during a check shows in both (RD7-101).
Opening a held block is measured, as any text block's opening, and its measured words then show; `pad.get`'s refresh
on the read epoch (stage 1) is what brings them back. Nothing else re-reads.

**The hold finds its elements by value** (RD7-79, its selector half). `veilSelector` built CSS attribute selectors from
ids the server named, escaping only quotes and backslashes: an id holding a newline made the selector throw, and the
hold's layout effect with it. `veilTargets` (and `byAttr`, `firstByAttr`) match each element's attribute value in code;
no selector is built from an id. The selector tests check where each veil lands in a page.

**Shell notices cleared when a check starts** (RD7-78). A notice or toast already in the shell may quote what the
check asks; `useNoticesClearedWhenACheckHolds` drops them once when a check starts holding; notices raised while the
check is open show.

**The desk harness** (RD7-95). Stage 1 changed the pills' words and the remount after the answer without running the
harness: the checks run's expected words are the current ones, and the veil walk plants its surfaces again after the
answer's remount. The checks run also drives a covered passage's pill (the cost said first, a `span` exposure, the
card's practice line, the book read again).

## Tried and withdrawn

Built in this stage and reverted to `7ad42d8871`'s behaviour, server and client:

- a *withheld* door class (`reader.ask_history`, `reader.source_objects`, `reader.source_annotations`, the chapters and
  follow-along's chapter titles), with each window's closed line;
- `reader.pdf_view` sending no file name (`originalClosed`) for a reading with a held passage, and the preparing
  window's handling of it;
- re-reading the windows at the begin, a read generation keyed into the cache, and in-place refreshes of every
  window's reads (`CheckReadsContext`).

Why (the two adversarial reviews of this stage): re-reading and withholding the learner's surfaces kept finding new
ways to lose or overwrite their writing, while those surfaces were already covered on screen by the client's hold, as
on main. The first review found the remount destroying typed text, cached and in-flight reads served across the
change, follow-along replies from before it, preparing originals that never recovered, and quotes kept in unanchored
selections. The second found, after the fixes: a stored note overwritten from an editor opened on a withheld (empty)
row; the PDF pane's remount still losing typed answers and the reading position; consumers left stale after the
release (Ask history, chapter suggestion polls). The client rework needs a per-surface draft-preservation design
before any surface's read withholds words (ledger RD7-76, RD7-77, RD7-93, RD7-96, RD7-97, all open).

Found on main by the second review and not fixed here: any click outside the Reader's intent box closes it and
discards its unsent text, so "check now" throws away a note or question being written (RD7-102, open, with the
smallest fix).

## Every case stricter than today

Only on the desktop, only while the check is cold and not released: new pad words a transcription or a copied reply
wrote after the begin are sent empty (stage 1 sent them; the client's hold covered the pad whole). Opening them costs
what any text block's opening costs. Nothing else changed.

## Persisted meaning: no tag

Nothing written changed: the door shapes `pad.get` replies and writes nothing. Replay identity and the rebuild
equality tests pass unchanged.

## Tests

- `tests/test_check_view_veil.py`: pads by provenance (a late transcription held, then opened, measured and shown; a
  copied reply held in the pad and in search, the learner's own line shown; a synced copy judged by its canonical
  writer).
- `checks.test.tsx`: where each veil lands, with ids holding quotes, brackets, backslashes and newlines.
- `app/checkGate.test.tsx`: the notice clearing.
- The desk harness's checks and veilsweep runs.

## Assertions changed (against `7ad42d8871`)

- `test_check_view_veil.py::test_while_cold_a_pad_shows_words_written_since_…`: a transcription landing after the
  begin was asserted shown; it is held until opened (RD7-94), and the test opens it and sees it.
- `checks.test.tsx`: the selector-string assertions became where-it-lands assertions (the selectors are deleted).
- The desk harness: the pills' words since stage 1, and the replant after the answer (RD7-95).

## Gate (what lands)

- Fail-first: against `7ad42d8871` the late-transcription and copied-reply tests fail (the words were sent); against
  the stage's earlier tip the synced-copy test failed (judged by the link's provenance); the selector test needs
  `veilTargets`, which `7ad42d8871` lacks.
- Targeted gate (`scripts/affected_tests.py --base 7ad42d8871`, the named gate files, the door files and every
  `test_mobile*` file: 539 files in six chunks at `-n 4`, memory-capped, behind the suite lock, `-m "not arc_close"`):
  10,272 passed, 38 skipped, 1 xfailed, 0 failed (identity pins, ratchets with nothing risen, architecture, the
  protection surface matrix and sets, reveal-read identity and the mobile tests among them).
- `ruff check`, `lint-imports` (56 kept), the gate partition (36,986 collected: landing 36,920 + arc_close 66), the
  four vault validators: pass. References regenerated after the last source commit; a second run changed nothing.
- Client: typecheck clean; frontend build built; vitest over `screens/desks`, `screens/reader` and `app` (278 files):
  2,869 passed, 0 failed.
- Desk harness (headless Chromium on 127.0.0.1, memory-capped, private HOME and profile): every runner 246 passed,
  0 failed.

## Not verified

- The real WebKitGTK app was not launched; the harness runs headless Chromium over the fixture sidecar, which does not
  implement the server's door.
- No owner copy was opened.
