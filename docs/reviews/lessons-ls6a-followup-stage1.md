# LS6a follow-up, Stage 1: the read, the recorded fact, the RPC fields (record)

Branch `lessons/ls6a-followup-stage1`, from `origin/main` at `1d282203cc`. Design:
[lessons-ls6a-followup-design.md](lessons-ls6a-followup-design.md) (§9 "Stage 1"; §3, §4, §5, §7). Stage 0 (the tracker
drain) is on main. Stages 2 to 4 (desktop, phone, counters) are not in this stage. Owner decisions of Dec 13: Q1 to Q5
take the design's defaults; Q6 (recording what ended a check before its answer) is not built here.

## Step 0 (before building)

### Does any pin, golden, replay or rebuild-equivalence check cover the debug payload's keys or the draft's dump?

- **The debug payload's keys: yes, for the attempts in two goldens.** `tests/test_grade_application_golden.py`
  (`tests/goldens/grade_application/history.json`) records every field of every `AttemptApplication`, its
  `attempt_debug_payload` whole, live and after a rebuild; `tests/test_diagnosis_journey_golden.py`
  (`tests/fixtures/diagnosis_journey_golden.json`) dumps attempts' debug payloads too. The shadow rebuild compares
  `attempt_debug_payloads.payload_json` whole (`substrate/shadow_rebuild.py`, the `answer_details` projection), and the
  replay rewrites that payload from the replayed draft (`substrate/replay.py`).
- **None of the attempts those goldens hold is primed by the door's rule.** Every one has
  `auto_primed_reveal_total: null` (88 in the grade-application golden, 48 in the diagnosis journey); the golden's
  "primed" attempt is primed by the learner. The new keys are written only where the door's rule primes, as
  `reveal_decisions.payload_reveal_facts` already adds `reveal_verdict_ids` and the rest only where verdicts were in
  force, and a replay reads them back verbatim. So the goldens do not move (checked after the change: see "Tests").
- **The draft's dump: nothing covers it.** No identity pin registers `AttemptDraft` or the debug payload
  (`tests/goldens/identity_shapes.toml` lists config, vault and AI-contract models only). `AttemptDraft` is a frozen
  dataclass and nothing dumps it whole: the three dumps the design names (`offline_review/runner.py`,
  `diagnosis/text_gaps/pipeline.py`, `practice_index/dossiers.py`) call `model_dump` on other, pydantic draft types
  (generated probe scenarios, gap item drafts, facet dossier drafts). The design's §4.2 sentence about excluding the new
  draft fields from those dumps has no object; nothing needed excluding.
- **Decision (agreed with the orchestrator):** the recording stays on the attempt's debug payload. The fallback (facts
  only in the submit response) would have applied only if a golden, replay or rebuild-equivalence check moved; none
  did. A test was added that would have caught a move: a door-primed attempt's new keys survive a rebuild verbatim and
  the shadow rebuild's payload comparison finds no difference
  (`test_replay_carries_the_recorded_priming_facts_verbatim`).

Baseline before any change: `test_grade_application_golden.py`, `test_diagnosis_journey_golden.py`,
`test_rebuild_equivalence.py`, `test_replay.py`, `test_shadow_rebuild.py`, `test_reveal_verdicts.py`: 124 passed.

### `DISPLAY_ACTIONS`

Every lesson turn is written by `db.stores.lessons.append_turn`, called only from `teacher/service.py` and
`teacher/probes.py`. The actions they write (an AST scan of every `action=` they pass, plus the dynamic ones: the
model's read actions, the learner's text actions and the unassessed answers kept at a close):

- **Displays** (output the screen shows that the learner did not write): `teacher_turn` (accepted only:
  `validation = "ok"`), `pose_prediction`, `pose_check`, `check_result`, `check_withdrawn`, `topic_offer`,
  `topic_refused`, `visual`, `close`, `goal_lo`, `probe_served`, `probe_result`, `probe_refused`. This is exactly the
  set `teacher.service` already called "the rows the screen shows as output" (`_LEARNER_VISIBLE` plus an accepted
  teacher turn, read by `_newer_output`); that set now lives in `learnloop.lesson_replies` and `teacher.service` reads
  it from there, so the two cannot drift.
- **Not displays**: `open`, `spend`, `spend_reserved`, `usage`, `turn_executed`, `results_delivered`, `write_plan`,
  `forecast`, `note_detour`, `propose_gap`, `serve_probe`, `probe_ready`, `probe_retired`, the read actions
  (`read_source`, `find_sources`, `find_practice`, `read_history`, `read_note`), `library_lookup`, `topic_requested`,
  `topic_declined`, `topic_accepted`, and the learner's own turns (`learner_reply`, `learner_stop`,
  `prediction_answer`, `check_answer`, `probe_answer`). A rejected `teacher_turn` is not a display.
- `tests/test_lesson_replies.py` scans both writers and fails on an action in neither list.

### The live doors' `evidence_origin` values

`practice_attempts.evidence_origin` (migration 161, default `'unknown'`). Written values: `human` (the sidecar's
practice and teach-back handlers, the CLI app, the TUI's practice screen, exam seeding and the exam session, the
observation import, rung-variant self-reports), `lesson_check` (`teacher.checks`), `lesson_probe` (`teacher.probes`),
`simulator`, and `unknown` (the default: any caller that sets none, the MCP server among them when it passes none).
So "written by a live door" is not one value: the exam writers and two import paths also write `human`. Counter A
(Stage 4) needs `entry_surface` or `attempt_type` beside it (exam attempts are `exam_attempt` / `exam_evidence`;
self-reports `self_report`); recorded here for that stage, nothing built on it now.

### The stored predicates for chosen help

- **A learner's priming** (the source-review retry; a disclosed self-grade whose trace changed): the sidecar builds the
  draft's `primed` from the server hint fold (`hint_fold.primed()`, which ORs the client's `primed`, a disclosure and
  worked help) before the door, so `auto_primed_draft` returns at once and records nothing. Stored: `primed = 1` and no
  numeric `auto_primed_reveal_total` in the debug payload (`reveal_decisions.recorded_primed_by` returns None).
- **Hints**: `practice_attempts.hints_used > 0`, or `attempt_type = 'hinted_attempt'`. Hints alone do not prime; the
  door's rule still runs on a hinted draft and records its fact when it primes.
- **Worked help** (a level 4-5 rung): folded into `primed` before the door (above), so it is stored the same way as a
  learner's priming; told apart only through the attempt's `help_assists` rows (`fold_row_levels`, level >= 4) by its
  submission. Stage 4 decides whether it needs to tell them apart; both are "primed by help or by choice".

### Can a top-level module import `teacher.contracts` without a cycle?

No, not from where it is needed. The attempts package must call the new reader (the door records the fact), and
`teacher` imports `attempts`; `learnloop.attempts -> learnloop.lesson_replies -> learnloop.teacher` would be a new
cycle between sibling packages, which the `frozen-cross-package-cycles` contract forbids. As §3.4 foresaw, the
predicate moved: `learnloop.lesson_replies.lesson_capabilities` holds it (the saved capabilities, else the accepted
teacher turn's flags), and `teacher.contracts.lesson_capabilities` calls it. `lesson_replies` imports only the clock and
the lesson store. The new module is named in the two "stays outside production" import contracts, whose tests require
every production module there.

## Built

(Filled in below as each part landed.)
