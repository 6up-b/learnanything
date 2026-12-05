# mvp-0.85: a cold answer's own key display is no exposure of it (WB3T-X1 fix round, WB3T-X2, WB3T-X3)

Branch `fix/wb3t-x1-serve-hold`, from `9933a435f9` (origin/main, mvp-0.84, migration head 280). The round answers
the adversarial review of WB3T-X1 (`do not land`: one blocker, two majors, three minors) under the orchestrator's
rulings: the serve's exemption is bound to the session's current draft, the plan's pick names its session, and the
two readers the first round left open (the coldness receipt, the intervention outcomes) apply the same rule under
one tag. No migration, no config key, no kill switch, no constant chosen.

| Commit | What |
|---|---|
| `b0a0aad8a0`, `4f22f94889`, `f39249f761`, `5f4a628538` | The first round (WB3T-X1): the serve names its session's frozen draft |
| `b55c1f9d4b` | This round, serve side: the exemption only for the current, unchanged frozen draft; read once per batch; fails closed; the plan pick; the hold rows moved into `serve_eligibility`; `scheduler.py` back under its golden |
| `45f965651b` | The tag: the coldness receipt and the intervention outcomes; chain-tail pins, identity pins and goldens |
| `0f81a2a554` | `scripts/rebuild_against_base.py`: the base-versus-head rebuild comparison |
| `04c4546239` | What the affected set found: the grade-application golden, by its writer |
| `6e799eee8f` | This record, the ledger, the status row |
| `8c488ecd74` | Round 3 (the second review's blocker): the phone never continues a frozen self-grade; a missing trace is no disclosure's |
| this round's records | This record's round-3 sections, the ledger (WB3X1-R7, R8; WB3T-X4 fixed) |
| next | The vault's generated references |

## The rule, stated once, and every reader that uses it

`serve_eligibility.attributable_disclosure_ids` (one row: `is_attributable`): a plain self-grade's disclosure
(`answer_display`, basis `self_grade_disclosure:v2:` with exactly its fields) on the item itself, whose retry key
equals this submission's and whose trace hash equals the hash of exactly this trace (`is_own_disclosure`), is no
exposure of that submission. The key was shown only after the trace was frozen.

Who names the submission:

| Reader | Identity it passes | Since |
|---|---|---|
| submit (`attempts.submit_eligibility_inputs` → `gather`) | the submitted key and trace | before this branch |
| a "Check once" at its attempt (`check_once_at_attempt`) | the attempt's own (`attempt_submission`) | before this branch |
| every serve-time judgment of a cold check: `scheduler.cold_check_decision` and its doors (`get_practice_item`, the queue's cold lane, the plan's serve, pool and reconcile holds, the plan's learner pick), the held-back list (`deferred_cold_followups` → `reveals_holding`), the plan's put-off reconciliation (`cold_check_due_now`), the deferral's `deadline_check` (serve offer, RPC) | the session's serving draft (`reveal_ledger.serving_draft`) | WB3T-X1, this round |
| the coldness receipt, final stage | the cold attempt's own (`attempt_submission`) | mvp-0.85 |
| the coldness receipt, administration stage | the serving draft | mvp-0.85 |
| the intervention outcomes (`outcome_for`) | the attempt's own (its `submission_id`, `learner_answer_md`) | mvp-0.85 |

**The serving draft** (`reveal_ledger.serving_draft(repository, session_id)`, the blocker's fix): the session's
checkpoint holds a frozen self-grade for its current item and retry key (`draft_self_grade_disclosure`), AND the
checkpoint's current answer, composed with the frozen volunteered line as submit composes a trace
(`compose_learner_trace`), hashes (`trace_hash`) to the frozen trace's hash. Any difference (an answer edited and
saved after the display, as the phone allows on a restored draft; another key; another item; no frozen self-grade),
no session, or a checkpoint that cannot be read (malformed JSON) gives none: no exemption, and the ledger is read as
for any other draft. The checkpoint keeps the draft's answer but not its volunteered line, so the current trace is
the current answer composed with the frozen line. That is sound only on a surface that submits the frozen trace
exactly, which the rule below makes the only surface that holds one.

**A surface that cannot submit a frozen trace exactly never continues a frozen self-grade** (round 3, the second
review's blocker). The desktop restores a frozen draft locked: both fields disabled, and it submits the frozen
answer and line as frozen (`PracticeScreen.tsx`: `disclosed` sets `answerMd` and `explanationMd`; both textareas
`disabled` while `disclosed`), so its trace is the frozen one. The phone has no volunteered-line field and restores
an editable answer under the checkpoint's key (`QuestionScreen.tsx`); resumed unchanged it would submit the answer
without the line, another trace than the frozen one, while the serve exempted the display (the check served cold,
a clean administration receipt) and submit refused it as primed, leaving the task due for the next serve to repeat.
So the phone never holds a frozen draft: when a phone adopts a session (`adopt_session`, the one door through which
the phone takes a session it can then answer in), a draft carrying a frozen self-grade becomes a fresh draft, in
the adopt's transaction (`sessions.continue_without_frozen_self_grade`): the learner's whole frozen trace kept as the
answer text (the answer and its volunteered line, as submit composes them: no words lost), a new retry key, and the
frozen self-grade settled as an abandoned draft's (`patch_checkpoint` settles it, as for any draft that changes key).
Then nothing exempts the display: the phone's serve holds the check until the display's coverage ends (deferred and
persisted, within its window), the answer it submits is practice recorded primed, and the next serve after that
answer withdraws the check as practised since it was set, with its typed disposition. Serve and submit agree at
every step; the task is never served cold and refused. The desktop's path is unchanged. A phone serve of an item in
a session it does not own (before adopting) still reads the desktop's draft; the phone cannot answer there until it
adopts (submit requires the owner), and the next serve after the adopt reads the fresh draft.

**A missing trace** (the review's note): `is_own_disclosure` grants nothing to a submission with no trace (`None`),
where it used to hash it as the empty trace. Submit and the serve always pass a trace; the one value that could move is a
"Check once" read at an attempt whose `learner_answer_md` is NULL (the column allows it) while its own retry key
carries a disclosure of the empty trace; the submit door stores the composed trace (a string, so an empty answer is
`""`, still matched), so no ordinary path writes that pair. The reveal-read pins did not move.

Sessionless serves name no draft: `open_queue_item` (a deep link or inspector jump: it opens a fresh draft, which
submit would judge by every display), the TUI (a new retry key per screen), the CLI (serve and submit at once), the
phone's waiting room and its sessionless deferral. Each is what submit of that fresh draft would judge.

**Once per batch** (minor 5): the queue build (`_due_queue` passes one draft to the cold lane), the held-back list,
the plan's holds (`scheduler.cold_check_holds_until`), the plan's reconcile and the put-off reconciliation read the
checkpoint once and match each item locally (`serve_eligibility.draft_on`).

## What changes at the tag

From mvp-0.85 (`algorithm_versions.own_disclosure_exempt`):

- **The coldness receipt** (`attempts/coldness_receipt.py`): the exposure scan leaves out the rows attributable to
  the answer: the cold attempt's own at the final stage, the serving draft's at the administration (the session
  serve passes its draft to `record_administration_snapshot`). Receipts the two stages write at the tag carry
  `coldness_receipt_v5`; v4 rows stay as written and are read as before (no reader branches on the version). The
  refusal receipt (`record_schedule_refusal_receipt`) scans nothing and keeps v4.
- **The intervention outcomes** (`substrate/intervention_outcomes.py`, a replayed projection): an attempt's own
  disclosure in the day before it no longer masks its cold outcome. The existing reads carry what the rule needs
  (`reveal_events.source_kind`, `basis`; `practice_attempts.submission_id`, `learner_answer_md`). `OUTCOME_VERSION`
  stays `retrieval_outcomes.v4`: the rows are derived, all rebuilt at the activation.

**For history:** the activation (`Link(mvp-0.85, whole_vault_rebuild)`) re-derives the intervention outcomes: an
attempt answered after its own frozen self-grade's display, with an intervention on its item in the day before and
no other exposure and no failed receipt dimension, moves from `contaminated_or_assisted` to its cold result. The
whole-vault rebuild is the one existing activation that runs that replayer (the projection activation does not);
everything else it re-derives is unchanged by this tag. Coldness receipts are raw receipts: those written before the
tag keep v4 and their dimensions, and an outcome whose attempt's stored receipt failed a dimension stays masked.

**For new answers:** the review's scenario (display the frozen answer's key, reopen the due repair check, submit it
unchanged) gets a clean receipt (both stages) and a cold outcome, where the predecessor recorded a hard answer leak
and `contaminated_or_assisted`.

**Below the tag:** both read exactly as the predecessor; the rule is gated and the extra columns are read and unused.

## Proofs

- **Fail-first, serve side** (`tests/test_serving_draft_exemption.py` against an export of the first round's tip
  `a53e5fbde6`): 9 failed, 5 passed. Failed for the reason: the plan pick re-timed the check (`not_before`
  `2026-10-13T10:00:01Z`, not `08:00:00Z`); the phone's edited draft was served as the check (no `eligibility`); the
  unreadable checkpoint raised `JSONDecodeError` (three doors) or kept the task unexamined (held-back list, put-off);
  the batch and replay tests named functions the old tip lacks. The five that passed (another key, another session,
  another item, no frozen self-grade, a tutor reply still holding) guard the boundary: against a mutant that exempts
  every self-grade disclosure and gives every session a draft, all five no-exemption cases fail (10 failed, 4
  passed). So the set does not pass when every disclosure is exempt.
- **Fail-first, the tag** (`tests/test_own_disclosure_tag.py` against mutants of this tip): with the rule never
  applied, the at-tag case fails on its receipt version; with only the exemption removed, it fails on the leak
  (`['fail', 'fail'] == ['pass', 'pass']`) and the other-reveal case lists the own display beside the reveal.
- **Both directions of the tag:** the same scenario at mvp-0.84 asserts the predecessor's reading (receipts v4,
  `answer_leakage` and `unassisted` fail, a hard contamination, the outcome `contaminated_or_assisted`); at mvp-0.85
  receipts v5, both stages clean, no hard contamination, the outcome `cold_success`.
- **Replay at mvp-0.84, base against head** (`scripts/rebuild_against_base.py --base-export` of `9933a435f9`): two
  histories built at mvp-0.84 (the X1 serve, with an intervention on the item a day before; the repair's cold
  retry), one snapshot each copied twice, rebuilt once by the base's code and once by this tip's, the clock frozen:
  every one of 434 tables equal row for row (473 and 452 rows), the rebuild's own minted ids aliased by order. The
  comparison has teeth: with a mutant applying the rule below the tag as the "base", the X1 history's
  `retrieval_intervention_outcomes` differs. Beside it, `test_the_serves_reading_of_its_own_draft_is_never_replayed`
  shows a rebuild never reaches the serve's decision or the draft.
- `tests/test_reveal_read_identity.py`: its pins did not move (no pinned attempt carries a disclosure's identity).

## Pins and goldens moved

- `identities.toml`, by its writer: the nine pins that hash the vault's tag (`A1-A4.manifest_hash.init`,
  `C3.boundary.init`, `C3.boundary_offer.init`, `C3b.chooser`, `C3b.chooser_offer`, `C3b.start_key`,
  `C3b.start_key_offer`, `C5.init`, `C6.init`); the same nine moved at mvp-0.84.
- `effective_defaults.toml`, by its writer: the tag line.
- `diagnosis_journey_golden.json` and `placement_stored_misses.json`, by their writers: the tag strings only.
- `grade_application/history.json`, by its writer: the input captures hash the tag (their ids, and the ids numbered
  around them, move; every other value equal).
- `cli_surface.json`: `upgrade --to`'s default, by hand.
- Chain-tail pins: 47 test files by a script (negative chain indices other than -1, the latest tag's literal,
  mvp-0.85 appended to sets and tail tuples), one multi-line tuple by hand (`test_teacher_te1_successor.py`).
- `structure.toml`, by hand: `scheduler.py` 4468 to 4444 and `engine.py` 6777 to 6775 (lowered; the first round's
  raise to 4481 is undone: the hold rows moved into `serve_eligibility.reveals_holding`).

## Assertions changed, and why

- `test_coldness_receipt.py` happy path: the receipt version is v5 (the basic vault is at the head).
- `test_ux_phase4_feedback.py`: the held-back reader is called through `serve_eligibility.reveals_holding` (the
  private `_cold_task_reveals` moved; same values).
- `test_not_right_now_refuses_a_deadline_check.py`: the frozen identity is read through `serving_draft`.
- `test_forced_withdrawal_records.py`: the patched `cold_check_serve_decision` takes `draft`.

## The owner-copy procedure (for the orchestrator; read-only on backup-API copies; counts only)

Per vault, through the scratch wrapper (`env -i`, scratch `HOME`, `CODEX_HOME`, `LEARNLOOP_CONFIG_DIR`, `TMPDIR`), from
the repository root at this tip. `$BACKUP` is a backup of the vault at mvp-0.84; `$WORK` and `$PRIVATE` are outside
every checkout and every live vault.

```sh
# 0. Two copies (backup API), and the original's hash.
uv run python -c "import sys; from pathlib import Path; from learnloop.db.copies import copy_tree_with_databases as c; \
  [c(Path(sys.argv[1]), Path(d)) for d in sys.argv[2:]]" "$BACKUP" "$WORK/a" "$WORK/b"
sha256sum "$BACKUP"/state.sqlite > "$PRIVATE/original.sha256"
COUNTS='import sqlite3, sys; c = sqlite3.connect(f"file:{sys.argv[1]}/state.sqlite?mode=ro", uri=True); \
  print(dict(c.execute("SELECT cold_outcome_state, count(*) FROM retrieval_intervention_outcomes GROUP BY 1"))); \
  print(dict(c.execute("SELECT receipt_version || \"/\" || stage, count(*) FROM coldness_receipts GROUP BY 1")))'

# 1. Copy a (mvp-0.84): the outcomes by state, the receipts by version and stage.
uv run python -c "$COUNTS" "$WORK/a" > "$PRIVATE/counts_a.txt"

# 2. Copy b: the upgrade, the doctor, a shadow rebuild twice, the counts again.
uv run learnloop upgrade --vault "$WORK/b" --to mvp-0.85
uv run learnloop doctor --vault "$WORK/b"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b1.json"
uv run learnloop rebuild --shadow --json --vault "$WORK/b" > "$PRIVATE/shadow_b2.json"
uv run python -c "$COUNTS" "$WORK/b" > "$PRIVATE/counts_b.txt"
sha256sum -c "$PRIVATE/original.sha256"
```

**What to report, counts only:** the upgrade's result; the doctor's issue counts by code; the outcome states in
`counts_a` and `counts_b` (only `contaminated_or_assisted` may fall, and a cold state rise by as much); the receipts
by version and stage identical in both (nothing rewritten, no v5 before a new answer); the two shadow digests equal
and `schedule` 0; integrity and foreign-key violations; the original's `sha256sum -c` line.

## Not verified

- The owner-copy procedure above was not run here (the orchestrator runs it).
- The desktop and phone frontends were not run: the phone's hand-off is exercised through the sidecar handlers the
  phone host calls (adopt, get_session, get_practice_item, submit_attempt with the phone's origin), not in the app;
  the desktop's lock was verified by reading `PracticeScreen.tsx`.
- The base comparison covers two synthetic histories, not a real vault.

## The targeted gate

- The affected set by import against `9933a435f9` (`scripts/affected_tests.py --base`, 1,572 files, with
  `test_test_layout.py`: 1,573), sixteen chunks of 100 at `-n 4` behind the suite lock, arc-close tests included:
  33,432 passed, 1 failed, 117 skipped, 7 xfailed. The one (the grade-application golden) moved by its writer in
  `04c4546239`; that file and its core then: 19 passed.
- Round 3 (`8c488ecd74`), scoped: every touched test file, the phone and mobile test files, the files that adopt a
  session or record a self-grade disclosure, the not-right-now and coldness-receipt files, identity pins, structure
  ratchets, architecture, test layout, upgrades, the protection surface matrix and the reveal-read pins (62 files):
  3,187 passed, 4 skipped. `ruff`, `lint-imports` (56 kept) and the gate partition clean.
- In it: identity pins, retired-config identities, architecture, test layout, effective defaults, CLI surface,
  structure ratchets, the protection surface matrix, `test_upgrades.py`, the shadow-rebuild tests, the reveal-read
  identity pins, the phone and mobile deferral tests. `ruff`, `lint-imports` (56 kept), the gate partition, the four
  vault validators: clean.
