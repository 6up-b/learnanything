# Reader: a selective veil or a check mode (design, before code)

Branch `reader/selective-veil`, from `origin/main` `27164f16ad` (latest tag `mvp-0.81`, migration head 279). A design
note only: nothing here is built.

**Status (2026-12-06):** revised for the owner's answers (§8); its stage 1, the server door and the book veil, is built
(`reader-selective-veil-stage1.md`). Stage 2 landed only its independent parts (`reader-selective-veil-stage2.md`:
late pad text by provenance, the hold's selectors, the shell's notices); the client rework itself is deferred (§8.8).

**The owner's decision (2026-12-03), verbatim:** "For check mode, I would add a veil only over passages that give it
away, but if thats too difficult I'm fine also with a check mode."

The standing rules this note is held to: proportionate protection (block realistic learner-visible harm or wrong
evidence, not every conceivable path); no hand-set thresholds (the 0.35 overlap cutoff is being retired; the Decider,
not token overlap, is to judge what gives an answer away, per rubric criterion with the quote, and that judgment is
not built); frictionless by default; a stuck fix loop gets a simpler design, not another patch round.

## 1. What ships today

**Where a veil exists.** Only on the Reader desks, for an inline check: a due "Check once" commitment begun from the
desk marker ("check now"), under `mvp-0.69` (`learnloop.intent.inline_administration`, RPCs in
`learnloop_sidecar.handlers.inline_checks`). Every other cold administration has no veil over the books:

- a check, delayed check, cold retry or certification probe answered in Today: Today hides the check's locators and,
  for a held item, every help door (TE6: `exam_material.held_items`, `assessment_doors.refuse_held_item`, the
  `HeldNotice` sentence), but the Reader and the desks stay one click away, and ordinary reading never makes the
  answer practice (`serve_eligibility._decide_check_once` reads only the reveal ledger; `reader-rd7a.md` §1.1);
- an exam sitting: `ExamScreen` takes over the app's body (`App.tsx`), and exam material is withheld by
  `exam_material.SURFACE_SETS`, not by a veil.

**The server's rule** (`inline_administration.protection`), computed from what the client reports on screen
(`visible`, sent at begin and on every view change through `check.protect_more`) and appended to `check_veil_sets`:

- in a source or video window, a passage is veiled when it lies in a section that judged coverage says treats the
  check's learning object (`section_coverage.standing`, treatments in `ABOUT`; a stored model judgment about topic),
  in a host section (`host_places`: the LO's primary passage and goal-path sections), among the commitment's
  `anchor_span_ids`, or in no section the map can place; with no coverage for the LO its host readings are veiled
  whole, with no host either every source is (fail closed);
- figures on veiled passages, and every margin note;
- every other window whole (pads of every kind, lessons, threads, history, panels), the companion, previews of veiled
  windows, search rows.

The item's own recorded source spans (`provenance.source_refs[].span_ids`, read by
`coldness_receipt._item_source_spans`) are **not** in this rule today; they usually fall inside a covered section.

**Where it is enforced.** Almost entirely in the client. `checks/hold.ts` holds everything on the page that is not on a
safe list (an allowlist over the DOM: transparent text, blur, `inert`, `aria-hidden`, labels removed, canvases and
players unpainted, a mutation observer for anything new), `VeilLayer.tsx` draws the pills and "show it anyway?", and
`app/checkGate.tsx` replaces every other place in the app. The server refuses only four job-accepting entry points
while a check is open (`check_hold.refuse_while_check_open`: companion ask, ink transcription, figures, a lesson's
opening) and veils compare-table cells (`compare_table.veiled_for_open_check` in `pad.get`, the compare RPCs and
`pad.export_markdown`). Passage text, pads' text blocks, threads, notes, transcripts and search are returned by the
server in full; only the client's hold keeps them off the screen.

**What opening costs** (`inline_administration.expose`). A *measured* opening (a passage, a text pad block, named
exchanges) writes a `source_review` reveal on every candidate, sized by `revealed()`: the tutor's overlap rule
(`tutor_qa.span_answer_overlap`) plus RD7-64's whole-word rule, so it may cost nothing. An *unmeasured* opening (a
note, a figure, a lesson, ink, a region, leaving the desks) writes a reveal at `AUTO_PRIME_REVEAL_THRESHOLD`, so the
answer is practice and the reveal outlives "not now". Because a measured opening can leave the answer cold, the client
must track exactly what each opening showed (prints, `data-check-content`, revisions, `standing`).

**Open rows.** The second adversarial review's hold-class blockers 1, 2, 3, 4, 6 and 14, and 7 on the client, wait
for this decision (`reader-rd7a.md` §10) and have no ledger rows. RD7-57 (self-grade) and RD7-59 (due boundary) are
partly fixed. Accepted with reasons in `reader-rd7a.md` §10: disconnected copies on another device (blocker 9), the
client half of major 16, the rest of major 18, major 21, and the overview half of major 22. Found while writing this
note: RD7-75 (a compare-table cell quoting a covered passage of a reading open in no window is not veiled by the
server, because the server's veil is built from what the desks reported; the whole-pad hold covers it on screen).

## 2. What "a passage that gives it away" can mean, computably

Three sources of the fact exist or are planned. None is lexical with a threshold.

| | (i) Recorded provenance | (c) Stored coverage | (ii) Decider verdict |
|---|---|---|---|
| What | the spans each candidate item was written from (`provenance.source_refs`), the commitment's `anchor_span_ids`, and an imported exercise's book solution where its key check recorded one (`source_exercise_import`'s `verification.book_solution.span_ids`) | the sections judged to treat the check's LO, plus its host sections (today's rule) | per candidate item and rubric criterion, which passages state what the criterion needs, with the quote |
| Computed by | a read of stored rows | already stored by `section_coverage` (a listwise model judgment made on demand per LO) | the Decider (reveal adjudication, not built) |
| When | at each read, from the check's current candidates | at each read; a missing judgment fails closed to the host readings | precomputed when the check is created (a commitment made, a delayed check published) and when its candidates change; never at render time |
| Cost | none | none at check time | one listwise judgment per candidate item over its candidate passages (count depends on the vault; not estimated here) |
| Before it exists | n/a | n/a | (i) plus (c) applies |
| Catches | the passage the answer was written from; the book's own solution | other books' treatment of the same LO; worked examples in covered sections | paraphrases, a worked example in another chapter, a solution under another LO; figures only if the judgment is shown images (open) |
| Cannot catch | hand-authored items (empty provenance); parallel passages | a passage about another LO that states this answer; it over-veils harmless parts of covered sections | live learner text (pads, notes, threads change after any precompute; judging them on show is the ruled-out hot path) |

**The reviews' leak paths against these definitions.** The two adversarial reviews of 2026-11-24 are kept outside
the repository; their findings are cited by rank, `b1-n` for the first (of `e1e074017d`) and `b2-n` for the re-review
of the fix round (`reader-rd7a.md` §10 uses the latter's numbers). A "closed" surface is not rendered and not served
while the check is open (§4).

| Leak path (review) | (i) / (c) | (ii) | Answer in the recommended design (§5) |
|---|---|---|---|
| A learner-authored desk, book or video name stating the answer (b2-4) | no | no | accepted: window heads already show only the kind or the book's name (RD7-43); a desk named after the answer needs the learner to deceive themselves |
| A stale grant opening newer content (b2-1, b2-3) | n/a | n/a | moot: an opening is all-or-nothing (§3), no grant to keep |
| Measured text differing from rendered text (b2-2, b1-9) | n/a | n/a | moot: nothing is measured |
| Figures and media (b1-6, b2-6) | media on a veiled passage | if shown images | not served with a veiled passage; media inside an unveiled passage is the residual |
| Selectors and DOM holds (b2-14, b1-12) | n/a | n/a | moot: no DOM walker; the server does not send veiled text |
| Unresolved spans (b2-5) | fail closed | n/a | kept: a passage the map cannot place is veiled (RD7-61), server side |
| Phone, a second client, another vault (b1-9, b2-9) | n/a | n/a | connected clients are refused by the server door; a cached or other-vault copy is accepted (deliberate reading) |
| New candidates after begin (b2-12) | the veil is computed per read from current candidates | recomputed for the new item | later reads covered; an opening charges every current candidate (RD7-65 kept) |
| Notes and pads quoting the source (b1-4, b1-10) | only if anchored | no | closed during the check |
| Comparison tables, exports (WB3-4, WB3 #3, RD7-75) | cells by span | no | closed (pad reads refused while the check is cold) |
| Search (rd7b §2) | rows by span | no | closed |
| Companion and tutor (b1-21, b2-1) | no | no | closed (already refused at acceptance) |
| The shell's palette and notices (b2-7) | n/a | n/a | material: refused by the door; the notice string already in memory: the gate's client fix |

## 3. The fail-safe direction

**A selective veil is a denylist.** It veils what is known to give the answer away and shows the rest. Whatever the
known set misses is readable, and a learner who reads it answers less cold than the record says. The reviews' finding
was that an *allowlist* leaks; that is true of the one shipped, but for reasons that are not about the list's
direction:

- it was enforced in the client, over every renderer the app has or will have (any new tooltip, portal or attribute
  is a hole until listed), so it could not be made complete;
- measured openings could leave the answer cold, so the client had to prove what each opening showed and keep proving
  it as content changed (blockers 1, 2, 3; majors 15, 16, 21).

A denylist enforced at the server, over the few methods that return book text, is bounded: the server does not send a
veiled passage, so no client defect can show it, and a test can sweep the replies.

**What a miss costs.** A give-away passage that is not veiled and that the learner reads while the check is open
makes one answer read as on-your-own: the check is settled, and the attempt counts as unassisted wherever cold
attempts count (check delivery, readiness, certification). It is one check's label, in the direction that flatters
the learner. That is wrong evidence, so the bar asks whether it is realistic and bounded:

- it needs a passage that states the answer and lies outside the candidates' provenance, the commitment's anchors,
  the book's recorded solution, every section judged to treat the LO and its host (or, later, outside the Decider's
  verdicts);
- the same answer in Today today has a larger exposure with no veil and no record at all: the whole Reader is a
  click away (§1). A desk check with this residual is strictly better than what is already accepted there.

**The backstop: opening anything during a check makes the answer practice.** This is already how notes, figures,
regions and leaving the desks behave (owner, 2026-11-23, for notes). Generalised to every opening, it is the right
backstop for what the learner *deliberately* opens: no measurement, no hand-set amount, errs toward practice, and the
reveal outlives "not now" so another surface cannot settle the check cold. It does not cover a give-away left
unveiled; nothing short of check mode does. Its cost: a harmless peek costs the check (it stays due and comes back),
which is friction, not wrong evidence. It replaces the owner's overlap answer of 2026-11-23 (Q1 (a)); that is an owner
question (§6, Q2).

What the rejected variant would do ("reading any unveiled passage during an open check marks the answer primed unless
it has a stored no-give-away verdict"): before the Decider no passage has a verdict, so every scroll would cost the
check. That is check mode with the book left on screen. Not recommended until verdicts exist, and even then only as
an owner option (§6, Q6).

## 4. Two designs to the same depth

Common to both, and to the hybrid: the administration protocol, the lock with Today, the unlocated marker, recovery,
the submission reservation and the app gate stay as they are. **Opening is all-or-nothing**: the first opening writes
the existing unmeasured reveal on every current candidate (`UNMEASURED_BASIS`; its amount follows whatever replaces
the priming threshold), and from then on the check is *practice-open*: nothing is held, the answer is practice, the
check stays due. Practice-open is derived from the administration's exposure (no new column).

### A. Selective veil

**The rule.** While a check is open and not yet opened, the server does not send a book passage in the give-away set
(§2: (i) and (c) now, (ii) when it exists) or any learner content structurally tied to one (a pad block anchored to or
quoting it, a margin note on it, an exchange citing it, a compare cell sourcing it). Everything else is sent and
shown as usual.

**The single place.** `learnloop.intent.check_view.view(repository)` returns `none`, `cold` (with
`veiled(extraction_id, span_id)`) or `practice`. A sidecar door run by `registry.method` before every method (as
`assessment_doors.refuse_held_item` is) refuses unlisted methods while `cold`; each listed method that returns content
asks `veiled` and substitutes a placeholder. Clients only render what they receive; at begin the desks read their
windows again so nothing loaded before begin stays on screen.

**Surfaces.** Book passages and transcripts: placeholders. Pads, threads, notes, compare tables, search rows: per
surface, the linked parts veiled, the rest shown. Companion, figures, lessons, ink: refused (as today).

**What the learner sees.** A veiled passage keeps its place and reads "hidden while you answer · show it (this answer
then counts as practice)". The card: the question, "answer from memory · what's hidden comes back when you answer",
"not now", "answer". After an opening: "you looked first, so this answer is practice · the check stays due", and
everything comes back.

**Tag, migration, model.** A successor tag for the all-or-nothing opening (a new meaning for what an `mvp-0.69`
opening writes); no migration. No model call until the Decider stage, which needs its own verdict store (a migration),
a tag, and an identity pin for its structured prompt.

**Deleted.** Server: `measured`, `with_measured`, `_text_of`, `revealed` and the overlap call, `MEASURED_BLOCK_KINDS`,
`check.protect_more` and the begin's `visible` input, veil-set writes after begin, `compare_table.active_veiled_spans`
(the predicate replaces it). Client: `hold.ts`, `VeilLayer.tsx`'s pills and dialogs, `model.ts`'s `visibleNow` and
`veilSelector`, `holdContext.ts`, the controller's revision, standing and print bookkeeping. Kept: everything in the
common list above.

**The leak it keeps.** A learner's own unanchored note or pad line stating the answer is shown. Judging it needs a
model call on show (ruled out) or a lexical threshold (retired). This also reverses the owner's 2026-11-23 ruling
("err on veiling notes by default").

**The census.** Per surface: a structural-link rule for pads, threads, notes, compare tables and search rows, each
with its own test; the door census and the reply sweep below. The most code of the three.

### B. Check mode

**The rule.** While a check is open and not yet opened, the vault answers only the check and the app's chrome. Every
other method is refused (`check_open`). One "look first" opens everything at practice cost.

**The single place.** The same `check_view` predicate and the same registry door, with no `veiled` substitution:
`cold` refuses every method not on the reviewed open list. Clients only render: the desks give way to the check
screen, as the app's other places already do (`checkGate.tsx`).

**Surfaces.** All of them closed: desks, Today, library, phone reads, MCP reads, while the check is cold.

**What the learner sees.** The desk gives way to the card: "This is a check: answer from memory. Your desk comes back
when you answer." Buttons: "answer", "not now (it stays due)", "look at my desk first". The last asks: "Looking first
makes this answer practice, and the check stays due. Look anyway?" After it, the desk returns with the card beside the
book. Another device shows "A check is open on your desktop."

**Tag, migration, model.** The same successor tag; no migration; no model call, now or later.

**Deleted.** Everything A deletes, plus the whole of `protection()`, `host_places`'s use here, the coverage read at
begin, the passage placeholders and the client's source-window remount. `check_veil_sets` stops being written (the
table stays: a RECEIPT, append-only).

**The leak it keeps.** None on connected clients. Disconnected copies and another vault stay accepted.

**The census.** The door census and the reply sweep only.

### The census that keeps new doors honest (both)

- **Door census** (`tests/test_check_open_door_census.py`, the TE6 pattern of `test_assessment_hold_census.py`): every
  registered method is either on the open-while-cold list with a reason and a test, or is refused `check_open` while
  a check is cold. A method added later starts refused.
- **Reply sweep**: a fixture vault with one planted string in a give-away span, a pad block, a note, a thread, a
  compare cell, a figure caption and a transcript; a check begun; every open method that returns content called; the
  string is in no reply. The other direction: a planted string in an ordinary passage reads (A and the hybrid).
- **Source-text census** (A and the hybrid): a module reachable from an open method that reads span text
  (`document_blocks`, `load_document_ir`) asks `check_view` or is on a reviewed list.
- **Client**: with a check open, the desk's DOM text and attributes hold no planted string (absence, not paint);
  `windowKinds.test.ts` keeps one decision per window kind (shown through the veil, or closed).
- **Evidence**: an opening makes the next attempt on any candidate, on any surface, not cold; replay equality (the
  RD7-3 and RD7-65 tests, kept).

### The second review's 14 blockers

| # | Today | A | B | Hybrid (§5) |
|---|---|---|---|---|
| 1 stale grant | open | moot | moot | moot |
| 2 measured vs shown | open | moot | moot | moot |
| 3 changed body keeps its grant | open | moot | moot | moot |
| 4 learner-authored names | open | left (accepted) | moot | left (accepted) |
| 5 unresolved spans | fixed (RD7-61) | kept, server side | moot | kept, server side |
| 6 embedded media, figure blur | open | closed on veiled passages; residual in unveiled ones | moot | as A |
| 7 shell while pending | client open | material closed by the door; notice string: client | same | same |
| 8 lost begin reply | fixed (RD7-62) | kept | kept | kept |
| 9 phone, vault switch | accepted in part | connected clients closed; the rest accepted | same | same |
| 10 Today's presentation | fixed (RD7-63) | unchanged | unchanged | unchanged |
| 11 short keys and overlap | fixed (RD7-64) | moot (no measuring) | moot | moot |
| 12 new candidates | fixed (RD7-65) | veil per read; charging kept | charging kept | as A |
| 13 revision races | fixed (RD7-66) | moot (no revisions) | moot | moot |
| 14 selector injection | open | moot | moot | moot |

## 5. Recommendation: the hybrid

**Veil the book selectively; close everything else; one opening makes it practice.**

- **The rule.** While a check is open and not yet opened: a book passage in the give-away set is not sent (§2: the
  candidates' recorded provenance, the commitment's anchors, the recorded book solution, the LO's covered and host
  sections, unplaced passages; later narrowed and widened by stored Decider verdicts); every surface that is not a
  book's own text (pads, notes, threads, the companion, lessons, search, compare tables, figures, ink, other desks'
  previews) is closed. Anything veiled or closed can be opened; the first opening makes the answer practice and
  brings everything back.
- **The single place.** `check_view` and the registry door, as in A, with the substitution applied only to book text.
  Pads and threads need no per-surface link rule: they are closed.
- **What the learner sees.** The book stays readable around the card; a hidden passage keeps its place and says
  "hidden while you answer · show it (this answer then counts as practice)"; each closed window shows only its head
  and "closed while you answer · open it (this answer then counts as practice)"; the card as in A.

**Why.**

1. It honours the owner's first choice where it can be computed: the book, whose text is fixed per revision, so a
   verdict computed once stays true.
2. It falls back to check mode exactly where a selective veil cannot be computed without a hot-path model: the
   learner's own live text. That is also the owner's 2026-11-23 ruling on notes.
3. Protection moves to the server. No client defect can show what the server never sent; the DOM walker, pills,
   prints and revisions go.
4. All-or-nothing openings remove the bookkeeping behind blockers 1, 2, 3, 11 and 13 and majors 15, 16 and 21, and
   take the overlap threshold out of the check path.
5. Its residual (an unveiled give-away the learner reads) is smaller than what Today already accepts.

**Is the selective veil "too difficult"?** Over the book's passages, no: stage 2 below computes it today from stored
facts, without the Decider. Over the learner's own pads, notes, threads and the companion, yes: those change
continuously, so "gives it away" there needs a model at show time or a lexical cutoff, both ruled out. Those surfaces
get check mode.

**The smallest first stage** that does not depend on the Decider is stage 1 (all-or-nothing openings) on the shipped
hold. It deletes the measuring and grant bookkeeping and closes the grant blockers while the rest is built.

## 6. Staged build plan

Each stage lands alone. Tags are named relative to the tip at landing (`mvp-0.81` is the latest here).

1. **All-or-nothing openings.** Every `check.expose` opening writes the unmeasured reveal on every current candidate;
   the reply says the check is practice-open; the client drops every hold at once. Delete measuring (`measured`,
   `_text_of`, `revealed`, the overlap call) and the client's grant prints. Successor tag, upgrade row and test row
   (`docs/algorithm-change-playbook.md`); no migration. Closes blockers 1, 2, 3 and 11 (moot) for the shipped hold.
2. **The server door and the book veil.** `check_view`, the registry door with its census, the book-text substitution
   with the give-away set computed per read from the current candidates (adding recorded provenance and book
   solutions to today's coverage rule), the reply sweep. Closed surfaces are refused while cold. RD7-75 is fixed
   here. No tag (nothing stored or replayed changes) and no migration. The client's hold stays as a second line.
3. **The client simplified.** The desks read their windows again at begin; closed windows render their head and the
   closed line; passages render the server's placeholders; overlays are not mounted while cold. Delete `hold.ts`,
   the pills, `visibleNow`, `veilSelector`, `check.protect_more` and its pinned RPC entries, and the harness's paint
   checks (replaced by DOM absence and the reply sweep). Spec §12.6.3 to §12.6.5 rewritten. No tag, no migration.
4. **Decider verdicts** (after reveal adjudication is built). Give-away verdicts per candidate item, criterion and
   passage, with the quote, computed at check creation and on a candidate change, keyed by the item's content and the
   passage's revision. They narrow the coverage veil and add passages outside it; with no verdict, stage 2's set
   applies. A migration (the verdict store, its table role), a successor tag, an identity pin for the prompt.
5. **(Owner's option) Today's cold administrations** under the same predicate, which would need an administration row
   per Today serve (`reader-rd7a.md` §1.5 rejected that for now).

Choosing B instead: stage 1 is the same; stage 2 has the door and no substitution; stage 3 replaces the desks with the
check screen; there is no stage 4.

**Owner questions, each with the recommended default.**

- **Q1. The hybrid or check mode?** Default: the hybrid.
- **Q2. Does opening anything during a check always make the answer practice**, replacing the 2026-11-23 overlap
  answer (Q1 (a))? Default: yes; the overlap rule is being retired anyway, and measuring is what made the hold leak.
- **Q3. After one opening, does everything come back for the rest of that check?** Default: yes (nothing is left to
  protect once the answer is practice).
- **Q4. How wide is the book veil before the Decider?** (a) provenance, anchors and solutions only (more of the book
  readable, larger residual); (b) plus the LO's covered and host sections, as today. Default: (b).
- **Q5. The learner's own surfaces during a check:** closed (the hybrid, consistent with 2026-11-23), or shown except
  the parts linked to a veiled passage (A)? Default: closed.
- **Q6. Once verdicts exist, should reading a book passage with no verdict during a check make the answer practice?**
  Default: no (it turns every scroll into a cost).
- **Q7. Record which book passages were sent during a check** (ids only, in the existing `check_veil_sets` receipt),
  so the residual can be measured before anyone tightens the rule? Default: yes.
- **Q8. Other devices while a desktop check is open:** refused with "A check is open on your desktop" (the door's
  consequence), or exempt? Default: refused.

## 7. What this note could not establish from the code

- Whether every desk render of a passage writes a `source_exposure_events` row. Only `reader/workbench.py`,
  `reader/span_view.py`, `source_retrieval/display_accounting.py` and remediation write them; the desks' passage reads
  (`passage.content`, `passage.union_range`) were not traced to a writer. It does not change the design: the check
  decision reads the reveal ledger only.
- Whether a lesson's delayed check (a TE6 held item) can be a candidate of a Check once commitment begun inline.
  `check.begin_inline` serves through `get_practice_item`, whose delayed-check door (`serving._delayed_check_refusal`)
  would apply; no test or record says the combination was exercised.
- Whether a tab switch during an exam sitting leaves `ExamScreen`; the overlay pre-empts the body, and navigation
  away was not traced.
- The cost of stage 4's judgments: it depends on candidates per check and covered sections per LO in a real vault,
  which were not opened.

## 8. Revised for the owner's answers (2026-12-05)

**The answers.** Q1: the hybrid. Q2: **no**: "keep the overlap rule on the check path until the decider replaces it. i
just feel like if we are too strict with this we will end up having very little cold check data". Q3: yes. Q4 to Q8:
the defaults ((b), closed, no, yes, refused). The owner's lean, applied wherever there is a choice: protection is not
made stricter than today in a way that turns cold checks into practice. §3's backstop paragraph and §6's stage 1
(all-or-nothing openings, deleting the measuring) are therefore **not built**; the rest of §5 stands.

**What an opening costs (unchanged).** A *measured* opening (a book passage, a text pad block, named companion
exchanges, a search row naming one of them) is charged what `revealed()` measures against each candidate's key
(`tutor_qa.span_answer_overlap` plus RD7-64's whole-word rule, `AUTO_PRIME_REVEAL_THRESHOLD`, no new number). Under
today's Check once decision that has three outcomes, which the original §5 did not separate:

- **zero**: no reveal row; the answer is still cold;
- **positive, under the cutoff**: a reveal row after the check was made puts the check on its cold hold
  (`_decide_check_once` → `cold_task_holds`): this answer settles nothing now, and the check comes back cold after one
  cold delay;
- **at or over the cutoff**: standing exposure; the answer is practice until the next attempt.

An *unmeasured* opening (own notes, figures, ink, a lesson, a thread window or the history tab, a region, leaving the
desks) is charged at the cutoff on every candidate: practice, as the owner confirmed on 2026-11-23.

### 8.1 Measuring moves to the server

Today the client says what is on screen (`visible`), the server names veils, the client holds the page, and an opening
is measured on the server's stored text of the ref (`_text_of`) while what the client then *shows* is the client's own
copy, kept open while its print is unchanged. The review's blockers 1 to 3 live in that gap.

Revised: while a check is open and its answer can still be cold, **the server does not send** a book passage in the
give-away set or the words of a closed surface (the door, §8.3). An opening is a **grant** written with the exposure
event, naming exactly what was measured: a passage by reading and span (its text is fixed per reading), a pad block by
id and the digest of the body `pad.get` sends. The reads then send those words and nothing newer; the cost is computed
on the same stored text with the same function, so what is shown is what was measured.

| Blocker (second review) | With the server door |
|---|---|
| 1 stale grant | **closed** for every read after begin (a grant names the measured passage or block digest); content the client loaded before begin stays in its memory under its hold until stage 2 re-reads at begin |
| 2 measured vs shown | **closed** for what the server sends; same caveat |
| 3 changed body keeps its grant | **closed** (a block changed since its grant is not sent; the learner's own words typed during the check are) |
| 4 learner-authored names | accepted, unchanged |
| 6 embedded media, figure blur | **closed** on veiled passages (a placeholder sends no assets or math); the original's page images and figure images come from the host's file protocols, outside the sidecar: **remains** (stage 2) |
| 7 shell while pending | material **closed** by the door (Today, the library, every tool refuse while cold); the notice string already in memory: **remains**, client (stage 2) |
| 11 short keys | fixed (RD7-64), kept: it is today's measure |
| 13 revision races | **remains** on the client's second line until stage 2 removes revisions; the door does not use them |
| 14 selector injection | **remains** while `hold.ts` is mounted (stage 2 deletes the DOM walker); no longer load-bearing for anything the door refuses |

### 8.2 Stages, revised

1. **The server door and the book veil** (built: `reader-selective-veil-stage1.md`). `check_view`, the door with its
   census and reply sweep, the book veil computed per read, grants for measured openings, RD7-75 fixed. No tag
   (nothing written or replayed changes; proved by a test), no migration. The client's hold stays as a second line.
2. **The client simplified.** The desks read their windows again at begin; closed windows render their head and the
   closed line; passages render the server's placeholders; `hold.ts`, the pills' print bookkeeping, `visibleNow`,
   `veilSelector`, `check.protect_more` and the `visible` input go; the harness's paint checks become DOM-absence
   checks. The measuring stays (server). The host's original-page and figure protocols ask the door. No tag, no
   migration.
3. **Decider verdicts replace the overlap measure** on the check path, once reveal adjudication's verdicts exist
   (`reveal-adjudication-design.md`): a migration (the verdict store), a successor tag, an identity pin.
4. **(Owner's option) Today's cold administrations** under the same predicate (as §6, stage 5).

### 8.3 Each surface while a check is cold

| Surface | While cold | Opening it costs | Comes back |
|---|---|---|---|
| A book passage in the held set (anchors, covered and host sections, unplaced: main's set) | placeholder, place kept (`render_view`, `passage.content`, `pdf_view`, `follow_along`) | measured (today's rule) | that passage at once (a grant); everything once released |
| Any other book passage (a recorded book solution or an item's source outside the held set included) | shown | nothing | n/a |
| A video's transcript | as a book (its passages) | measured | as a book |
| Pads (`pad.get`) | ids, kinds, order; words only if they were not in a pad when the check began | text blocks measured; any other kind unmeasured | the measured words; everything once released |
| Comparison cells (the compare RPCs, a table in `pad.get`) | a cell quoting a held passage veiled by the held set | unmeasured | once released |
| Pad export | refused | n/a | once released |
| Search | a passage row as its passage; a learner's row with every field and no words | as today | a measured row's words; everything once released |
| Threads, the companion, notes, lessons, figures, ink, chapters, library answers, source objects, every job poll | as on main: the client's hold covers them on screen (the client rework moves them behind the door) | as today | as today |
| Goal band and lens | open: they mask the begun check themselves | n/a | n/a |
| Today, practice, drafts and submits, sessions, settings, ingestion, jobs, polls, cancellation | open, as on main | the gate's "leave" is `left`: unmeasured | n/a |
| Other devices (the phone host, any remote origin) | as on main (§8.6 overrides Q8) | n/a | n/a |
| "Not right now" on an item, the check's own protocol, settings, session bookkeeping, the desks' layout | open | n/a | n/a |

**Everything returns** means: the view is cold while some current candidate of the check can be served cold now
(`CheckState.eligible`); once none can, every read returns everything for the rest of that administration. A measured
opening that cost **nothing** leaves the answer cold, so only what it granted returns and the rest stays veiled or
closed. A measured opening with a positive cost under the cutoff puts the check on its hold, so nothing more can make
*this* answer settle and everything returns (the check comes back cold after the hold, decided as Today decides it).
Reading after the return is ordinary reading, which never makes a check practice. Cold-check data this costs: none
(no rule that writes evidence changed).

### 8.4 What is stricter than main, and what it costs

Only on the device that owns the check, only while it is cold and not released, and only for desk content: the
content reads are refused or sent as placeholders (book passages, pad blocks, search rows of the learner's own) where
main's client hold painted over the same content. No cold check is lost (a refusal or a placeholder writes nothing;
openings cost what they did). Nothing else is refused anywhere (§8.6).

### 8.5 The residual

An unveiled give-away the learner reads while cold (a passage outside the set: another chapter's worked example, a
parallel passage, a hand-authored item's source); content the desks loaded before begin, which stays in client memory
under the hold until stage 2; the original's page images and figure images served by the host's protocols; a
learner's own pad line typed during the check (their own words now); disconnected copies and another vault (accepted,
as before). Each is no larger than what Today already accepts with no veil at all.

**Owner question (new), with the less strict default taken.** Q9: search during a check: rows with their words held
(so opening a row stays measured, as today), or search closed (opening it would then be unmeasured, a cold check lost
whenever a learner searches mid-check)? Built: rows without words, the less strict choice. Its cost: a row's existence
still says that the query occurs somewhere, as today's veiled rows do (the client's pills show one per row); closing
search would remove that signal and cost the cold checks above.

### 8.6 Round 2: the door's scope (the orchestrator's ruling on the stage's adversarial review, 2026-12-05)

Round 1's door refused every unlisted method on every device while a check was cold: far stricter than main, where
only the desks hid content, and it locked people out (an abandoned desktop check blocked the phone; draft saves,
cancellations and unrelated submits were refused; a lapsed hold re-armed the lock). Revised, overriding Q8's default:

- **By device.** The door acts only on the device that owns the administration (the desktop sidecar: inline checks
  are begun only there). Every other origin answers exactly as on main.
- **Default open; content reads listed.** On the owning device the door acts only on reads of desk content (book and
  transcript passages, pad words, threads and exchanges, notes, search rows, comparison tables, lesson content,
  figures' text, ink transcriptions). Everything else is open. Every method is classified explicitly; an
  unclassified one fails the census, never a request.
- **A durable release.** An administration whose item opened as practice, or on which an opening was charged on its
  item, is released for good (read from its exposure record), so a lapsed hold does not lock again.
- **Authorship.** A pad block's words show while cold only if an opening measured exactly them or the learner wrote
  that version through `pad.apply` during the check (recorded on the administration), never by timestamp.
- **Session checkpoints** stay open and sent as on main (accepted: another session's own draft and transcript are not
  this check's desk content, and main returned them).

### 8.7 Round 3: four surfaces, main's held set (the orchestrator's ruling on the second review, 2026-12-06)

- **Main's held set.** The held book passages are exactly what main's inline check held (anchors, covered and host
  sections, unplaced passages). Round 1 had added the candidates' recorded provenance and the book's recorded
  solution, which made a reading main left open cost an opening (a cold check lost); they wait for the Decider.
- **Four surfaces server-side:** the book reads, `pad.get`, search and comparison cells (with the pad export
  refused). Every other content read answers as on main, under the client's hold, until the client rework.
- **Pads by content.** A block's words are held while cold if they were already in a pad when the check began (a row
  number recorded at begin, never a time); new words show whichever write made them. Authorship tracking is gone.
- **Release written once,** in the scope eligibility uses, at the moment that causes it and by the door's read; read
  first, so a lapsed hold (a sibling's included) never re-locks the administration.
- **The stage list** (§8.2) becomes: the client rework (which now also moves threads, lessons, notes, the companion,
  job polls and source objects behind the door), then the Decider's verdicts (which also widen the held set with
  judged passages), then the owner's option for Today.

### 8.8 Stage 2 shrunk (the orchestrator's ruling, 2026-12-06)

The client rework was built and withdrawn after two adversarial reviews: withholding the learner's surfaces on the
server and re-reading windows kept losing or overwriting what they were writing (a stored note overwritten from an
editor opened on a withheld row; the PDF pane's remount; consumers left stale after the release), while those
surfaces were already covered on screen by the client's hold. The stage list (§8.2, §8.7) becomes:

1. **The client rework (deferred).** Before any surface's read withholds words or any window is re-read at the begin,
   a per-surface draft-preservation design: where each editor's text lives (an annotation edit, a new note, authored
   questions, the ask composer, the intent box, inline quick checks, reconnect lines), how a held row can never seed an
   editor, and how a reader keeps its position across a reload. Then the surfaces move one at a time.
2. **Decider verdicts** replace the overlap measure on the check path (as §8.2, step 3).
3. **(Owner's option) Today's cold administrations** (as §8.2, step 4).

