# Reveal adjudication by the Decider (design, before code)

Branch `design/reveal-adjudication`, from `origin/main` `6f101982f8` (latest tag `mvp-0.84`, migration head 280). A
design note only: nothing here is built. It read source, tests and records; it ran no tests, opened no vault and made
no model call.

**Status (2026-12-06).** Stage 0 is built ([reveal-read-stage0.md](reveal-read-stage0.md)). The owner answered
questions 1 to 3 (§6, marked there); where the answers differ from the recommendations below, the answers rule.
Stage 1a, the backend of stage 1 (everything but the feedback screens), is built as `mvp-0.86` with migration 281
([algorithm-mvp-0.86.md](algorithm-mvp-0.86.md)), with its review's fix round (2026-12-07: knowledge by sequence and the
exact-key floor, §2.4 amended). Stage 1b, the feedback screens on the desktop and the phone, is built without a tag
([reveal-adjudication-stage1b.md](reveal-adjudication-stage1b.md), the words chosen listed there for the UX audit);
stages 2 to 8 are not built.

**The owner's direction (2026-11-18, restated 2026-12-03).** The Decider (the cheap decision model), not token overlap,
judges whether help showed the learner a step they were meant to produce: tutor replies (clarification, verification,
hints), a Teacher reply that gives away an open lesson check, a Reader Ask that exposes a reserved question, generated
hints. One shared answer-reveal judgment. It compares what the learner actually saw with the question and the grading
rubric and, for each rubric criterion it marks revealed, returns a quote of the text that gave it away. The owner said
yes to: (1) the token count is in force until the Decider's verdict arrives and stays when it does not answer; (2) the
learner is shown the quote in feedback (status row "Help shows what it gave away", UX criterion O11); (3) measuring
first on stored replies (done: [experiment-reveal-adjudication-stored.md](experiment-reveal-adjudication-stored.md)).

**Design rules held here** (proposed 2026-11-18, not objected to): every quote is checked word for word against the
shown text; replay reads the stored verdict and never asks again; guards that run before text is shown stay lexical;
the judgment is the Decider's first annotation of the evidence packet spec's `reveal_events`. **Standing owner rules
applied:** no hand-set numbers (this design retires the 0.35 and 0.8 cutoffs as deciders and adds none); no kill
switch; proportionate protection; learner data is not private from models, only the grader stays blind; persisted
meaning changes follow `docs/algorithm-change-playbook.md`; one OK covers every model route; frictionless, plain words.

## 0. The short version

Today a word count decides whether help gave an answer away. It misses an answer said in other words, it counts shared
vocabulary as a reveal, and it misses a short answer such as "2/13" said outright in a tutor reply (new ledger row
RA-DESIGN-1). Its result feeds priming at submit (summed against 0.35), and any positive amount at all holds cold
checks, voids delayed checks, fails coldness receipts and makes probe answers inadmissible.

The design: after help is shown, the Decider is asked one question set per shown help: for each rubric criterion,
"not revealed", "partly revealed" or "revealed", with the shortest shown passage that proves it, plus "did it give the
answer away?". The verdict is stored once, in its own append-only table, and every reader of the reveal ledger reads
one function that uses the verdict where one exists and the word count where none does yet. Replay never asks. Nothing
already recorded is rewritten. The learner sees the quote under the criterion it covered.

| Stage | What | Tag | Migration | Blocked by |
|---|---|---|---|---|
| 0 | One read of "was this answer shown": every reader of the reveal ledger asks one function; nothing changes | no | no | nothing |
| 1 | Tutor help on practice items: the judgment, its store and job, priming and coldness from the verdict, the quote in feedback (desktop and phone) | yes | yes (`reveal_verdicts`) | owner questions 1 to 3 |
| 2 | Teacher: the open check's withdrawal (closes TE5-R17), lesson displays on the topic's items, TE6's gate 3 | yes | no | stage 1; question 4 |
| 3 | Reader reserves: a reserve burned on the verdict, held while it is pending | yes | no | stage 1; question 5 |
| 4 | Generated hints, figures and workbench help, judged when prepared | yes | no | stage 1 |
| 5 | The remaining number uses (repair displays, passages from Find Sources and Compare, a delayed check's topic sum, TE6 gates 1 and 2); then the 0.35 and the Reader's 0.5 decide nothing | yes | no | stages 2 to 4; question 6 |
| 6 | The offline contamination report reads stored verdicts and asks the same judgment with criterion ids | no | no | stage 1 |
| 7 | Follow-up novelty: "does this follow-up need work the earlier one did not?" in place of surface group ids | yes | likely no | stage 1's harness |
| 8 | Which facet a rubric criterion measures, in place of word matching | yes | no | stage 1's harness |

The three questions that block stage 1 (section 6): what a partly revealing verdict does; what a verdict that arrives
after the attempt does; and whether stored history is judged at the upgrade.

## 1. Today, from the code

### 1.1 The measures

| Measure | Where | What it computes | Cutoffs that read it |
|---|---|---|---|
| `answer_leak_overlap` | `tutor/tutor_qa.py:1671` | 1.0 when the normalized key (12 characters or more) is a substring; else the share of the key's distinct tokens longer than two characters found in the text; 0.0 when the key has fewer than three such tokens (`_LEAK_MIN_TOKENS`, `:361`) | 0.8 (`_LEAK_OVERLAP_THRESHOLD`, `:362`) for `leak_suspected` and `answer_leaks_expected` (`:1701`) |
| `span_answer_overlap` | `tutor/tutor_qa.py:1717` | the above, plus a short key (up to 8 tokens) found in order counts as 1.0 | 0.8 in `span_leaks_expected` (`:1766`) |
| `solution_overlap` | `teacher/guards.py:161` | `span_answer_overlap` against a lesson check's committed solution | 0.35 in the withdrawal (`teacher/service.py:2266`) |
| `question_overlap` | `teacher/delayed.py:70` | share of a question's word pairs found in shown text (the question, not its answer) | 0.35 in `shown_vault_items` (`:81-97`) and TE6's screen (`teacher/delayed_generated.py:245-247`) |
| `lexical_reserve_reveal` | `reader/reader_dialogue.py:507` | a hash or fingerprint echo, or the share of a reserved statement's word pairs | 0.5 (`READER_REVEAL_OVERLAP_THRESHOLD`, `:88`, a "heuristic decision knob") |
| `hints.service.reveal_amount` | `hints/service.py:1142` | `span_answer_overlap`, or 1.0 when `hints.maps.gives_away` (`hints/maps.py:505`) | none directly; the amount is a ledger row |
| `inline_administration.revealed` | `intent/inline_administration.py:717` | the span measure plus a whole-word rule, for a measured veil opening; an unmeasured opening is charged 0.35 itself as an amount (`:640-641`) | none directly |

The 0.35 is `serve_eligibility.AUTO_PRIME_REVEAL_THRESHOLD` (`serve_eligibility.py:80`, reasoning at
`attempts/attempts.py:160-176`: "roughly a third of the solution").

**A gap found on the way (ledger RA-DESIGN-1).** A tutor reply is measured with `answer_leak_overlap`
(`tutor_qa.py:1336-1344`), not the short-key-aware span measure that hints already use. A key such as `2/13`, `0.154`
or `2 and 3` has fewer than three content tokens and fewer than twelve characters, so a reply that states it scores
0.0, writes no ledger row (`record_reveal` writes nothing at 0, `attempts/reveal_ledger.py:188-224`) and leaves the
next attempt cold. Lesson messages have the same gap (`display_accounting.record_lesson_display`, `:158`, called with
`measure_answer=answer_leak_overlap` from `teacher/service.py:2212`).

### 1.2 Where a measure decides something, and when

"Before show" means the decision can withhold the text; "after show" means the text was displayed and the decision is
bookkeeping about it.

| Surface | Measure and cutoff | Before or after show | What it writes or decides |
|---|---|---|---|
| Tutor reply, bound practice item (`tutor_qa.py:1336-1400`) | `answer_leak_overlap`; `leak_suspected` at 0.8 | after | `question_events.leak_overlap`, `leak_suspected`; a `tutor_answer` ledger row of that amount; chip and excerpt rows (`source_review`) by the span measure (`display_accounting.record_tutor_display`, `:101-155`) |
| Worked help through Ask on a workbench-bound item (`tutor_qa.py:1346-1360`; check injected at `learnloop_sidecar/handlers/tutor_qa.py:311,462`) | `hints.contracts.leak_flags` at level 3, plus `leak_suspected` at 0.8 | before | withholds the reply; nothing debited |
| Retrieval, excerpts, examples, tool text, released prior work (`source_retrieval/tutor.py:151,290,517`, `reader_tutor.py:303,325`, `tutor/reader_modes.py:610`, `workbench/route_example.py:141`, `workbench/passage_draw.py:218`, `instructional/tools.py:248`, `learner_context.py:295`, `find_sources.py:497,770`, `compare.py:357,433`, `figures/help.py:430`) | `span_leaks_expected` at 0.8 | before | the passage or field is withheld from the model or the learner |
| Hint drafts and maps (`hints/contracts.py:222`, `hints/maps.py:505-531`) | `gives_away`, span test at 0.8 | before | the draft is rejected or downgraded |
| Hint, figure or workbench help delivered (`learnloop_sidecar/handlers/hints.py:395-410`, `:321-330`; `figures.py:1349`; `workbench_help.py:402`) | `reveal_amount` | after (same transaction as the delivery) | a `tutor_answer` row |
| Teacher message, open check, not a help reply (`teacher/guards.py:170-178`) | `span_leaks_expected` at 0.8 | before | withheld; the model is asked again |
| Teacher help reply during an open check (`teacher/service.py:2249-2267`) | `solution_overlap` at 0.35 | after (the turn's effects) | the check is withdrawn ("doesn't count either way") |
| Every Teacher message on the lesson's topics (`teacher/service.py:2203-2216`) | `answer_leak_overlap` per item on the lesson's topics; span measure for cited passages | after | `tutor_answer` and `source_review` rows with basis `lesson:<id>` |
| Teacher probe answered after teaching (`teacher/probes.py:448-458`) | `answer_leak_overlap` over what the lesson showed | after | a `tutor_answer` row on the new item |
| Lesson text that reproduces a vault question (`teacher/delayed.py:81-97`) | `question_overlap` at 0.35 | after | the item's frozen identity on the displayed record (TE6) |
| TE6 screen of a generated delayed check (`teacher/delayed_generated.py:204-250`) | gate 1 `question_overlap` at 0.35 or shared lineage; gate 2 the same against lesson checks, or `span_leaks_expected`; gate 3 `span_leaks_expected` ("the lexical stand-in", `REVEAL_JUDGE`, `:75`) | after the lesson, before the check is published | the check is withdrawn (`missing`) or `uncertain` |
| Reader Ask answer (`reader/reader_dialogue.py:546-582`, used at `:845-891`) | `lexical_reserve_reveal` at 0.5, or hash/fingerprint | after | the reserve is burned (`append_exposure`, `consumes_unseen=False`) and related surfaces warmed |
| Inline check, a veil opened (`intent/inline_administration.py:624-660`) | `revealed()`, or 0.35 charged as an amount | at the opening | `source_review` rows on every candidate |
| Offline contamination report (`ops/contamination/detectors.py:359-385`, `:526-557`; `report.py:464`) | floor = stored `leak_suspected` or a debit of 0.35 or more; Reader floor as above | offline | report and proposals only, never executed |

### 1.3 What the ledger rows decide

The reveal ledger (`reveal_events`, migration 154, append-only, role `RAW_LEDGER`, `db/table_roles.py:665`) has two
kinds of reader. Neither re-measures text: they read the stored amounts.

**Sum readers** (the 0.35):

- **Priming at submit.** `serve_eligibility.submit_exposure` (`:505-582`) sums the item's rows since its last attempt;
  at 0.35 or more `attempts.auto_primed_draft` (`attempts/attempts.py:2505-2551`) records the attempt `primed` and keeps
  the total in its debug payload (`:5343`). A "Check once" with standing exposure becomes practice
  (`serve_eligibility._decide_check_once`, `:795-806`). Replay reads the recorded `primed` and never re-derives it
  (`attempts.py:1371-1385`); `primed` drives the easiness shift, the difficulty exclusion and the repair-activity
  classification, and counts as assisted in the canonical projection (`substrate/canonical_projection.py:119-150`).
- **Delayed-check picking.** `delayed_checks.revealed_items` (`delayed_checks.py:31-44`) leaves out items whose rows sum
  to 0.35.
- **A delayed check's topic.** `attempts/delayed_check_exposure.topic_exposure` (`:26-87`) marks a check
  `ANSWER_SHOWN_SINCE` when the topic's other rows sum to 0.35; the answer is then recorded `primed`
  (`primed_if_exposed`, `:149-157`).

**"Any row" readers** (no number, but any positive amount counts, so a 0.05 from shared vocabulary counts):

- **Cold check holds.** `serve_eligibility.cold_task_holds` (`:590-623`): any row on the item or its topic after a cold
  task was scheduled holds it for the cold delay (one day).
- **A delayed check's own item.** `topic_exposure`: any row on the check's own item makes the answer not cold, "however
  small and however long ago".
- **Independence of a production.** `reveal_ledger.production_admissibility` (`:258`): any row on the item or its
  topic before a probe or lesson probe answer makes it inadmissible as independent evidence.
- **Coldness receipts.** `attempts/coldness_receipt.py:702-741`: any row on the cold item fails `answer_leakage`;
  a tutor question on the cold item is "hard" when its stored `leak_suspected` (the 0.8) is set, else "soft"
  (`:515-520`).
- **Learner field signals.** `field/signals.py:271`: `leak_suspected` becomes the signal's leak flag.

Twenty-seven source files read `reveal_events` directly or through the repository (scheduler, router outcomes,
router-objective picks and question state, adaptive difficulty's material view for warmth, lesson weight, recognition,
practice index, source service, text-gap provenance, the diagnosis card, intervention outcomes, Reader follow-ups, the
hint report and the ones above). Stage 0's census classifies each.

### 1.4 How the Decider is called today

- **What it is.** A decision model with typed questions and probabilities, no prose and no rationale
  (`ai/decisions.py:1-20`): up to 128 questions a request, a choice question takes 1 to 255 options. The pinned model is
  `perplexity/pplx-decider-v1.2` on OpenRouter, listed at $0.02 per million input tokens (`config/schema.py:1167-1170`).
- **Route.** `ai.routing.tier1_decider` (`decider_judgments.ROUTE`, `:52`), resolved with `allow_env=False`; empty means
  the code-default `openrouter_decider` profile, "never a chat provider and never `LEARNLOOP_AI_PROVIDER`"
  (`decider_judgments.py:1-12`, `client_for`, `:161`). So the `chatgpt_plan` transport rule for serving LLM routes does
  not reach it: it is a metered OpenRouter (or direct Perplexity) call.
- **Admission and receipts.** `_ask` (`:375-409`) admits one request through `ai/spend.py` at the listed input price
  (the comment estimates "about $0.0004 a decision"), with the service's daily envelope above it, and writes the
  receipt through `record_model_event` (owner kind = the task).
- **Stored verdicts.** `decide` (`:281`) appends one `judgment_ledger` row (judge `decider`, question set
  `tier1-decider-v1`, the input hash, the whole distribution in `rationale`); `decide_many` (`:428`) one row per
  question of one request; `reuse` returns an answer already ledgered for the same input instead of paying twice
  (`_recorded`, `:349`). `judgment_work_claims` (migration 176) gives one paid answer per input to concurrent workers.
- **Failure.** Unavailable, refused for spend, failing or tied (two options sharing the top probability; `argmax`,
  `:80`) give no choice: a failure row (`FAILURE_VERDICTS`, `:71`) and a decision record (`refusal_records`). For the
  Tier-1 tasks the caller then runs its LLM judgment. A cancellation propagates.
- **Switches.** Each Tier-1 judgment has a `[decider_routes]` switch (`config/schema.py:4307-4340`, kill switches at
  `mvp-0.22`, `config/kill_switches.py:66-67`). `ask_decider` (`:412`) is the path for a caller that keeps its own
  rows and has no switch: the hint chooser (with a time box, `hints/chooser.py:324-351`) and the Reader's intent box.
- **The one OK.** `connection_note` (`:108`) adds the Decider's sentence to the one OK sheet ("What's sent") when a
  Decider route is on; the OK itself covers every use (first evening step 1).
- **Already near this problem.** The contamination report's `tutor_answer_leak` and `reader_reveal` verdicts ask the
  Decider a two-text question (`ops/contamination/decider.py:24-57`): leak/reveal, clean or unsure, with no rubric, no
  criterion and an empty `revealed` quote.

### 1.5 What the evidence packet spec says about `reveal_events`

`docs/specs/spec_evidence_packets_v1.md` §3.1 lists `reveal_events` as the stored fact "each time the answer or part of
it was shown: source, amount, when", and names "a reveal total of 0.35 or more forces `primed`" among the collapsed
inputs. Part D (§6) makes the Decider an annotator of the packet: judgments run in post-attempt jobs, never on the Next
path, stored in `judgment_ledger` under a claim, with "a missing judgment … labelled `not judged`". §6.4 says such a
judgment "moves no weight, mastery, schedule or certification".

**A conflict to settle in the spec, not here:** the reveal verdict is meant to move priming and coldness, so it is
evidence, not only a label. This design keeps Part D's mechanics (post-display job, claim-once, stored distribution,
"not judged" when missing) and adds a section to the spec (written at stage 1) that names the reveal verdict as the one
annotation that decides, under a tag, with §7's two reads: "what LearnLoop knew when it decided" (verdicts known by
then) and "what LearnLoop now believes" (all verdicts).

## 2. The design

### 2.1 One judgment

**Inputs.** One request per shown help, built from stored rows only:

- **What was shown**, exactly as displayed: the reply, a bound Reader answer's bridge, the citation labels and chip
  excerpts, the verified excerpt (never the undisplayed rest of a cited passage: ledger RA-STORED-7). Its hash is kept.
- **The question as presented**: the stem, answer key and rubric criteria with their ids from the assessment contract
  the display was pinned to (`question_events.assessment_contract_version_id`, `learner/assessment_contracts.py`); for
  a lesson check, its committed solution and rubric; for a Reader reserve, the reserved question and its answer as two
  separate parts (a paraphrase of the question spoils a reserve without stating its answer).
- **The learner's own work before the help**, when there is any: the draft or the learner's step the help answered.
  The experiment's prompt left it out and the record notes that a restatement's provenance then cannot be told. The
  standing rule (learner data is not private from models; only the grader is blind) lets it in. Never the later
  answer.
- Never the lexical score, priming, history or anything about the learner beyond that.

**The question set** (`reveal-judgment-v1`, an identity pin). The experiment's form, because the Decider cannot write
prose: for each criterion one choice among `false`, `true_j` and `partial_j`, where passage `j` is the whole shown text
(`j = 0`) or one of its sentences or lines, up to 127 passages; plus `gave_away_answer`, a yes/no choice. The
experiment's instruction text is the starting prompt (`scripts/reveal_adjudication_stored.py:32-40`), with one added
sentence: restating the learner's own earlier work is not a reveal. Up to 127 criteria fit one request.

**Output** (one row in `reveal_verdicts`, section 2.3):

```json
{
  "display": {"kind": "tutor_answer", "id": "<question event id>", "shown_hash": "...", "displayed_at": "..."},
  "target": {"kind": "practice_item", "id": "...", "contract": "<contract version id>"},
  "status": "ok",
  "gave_away_answer": true,
  "criteria": [
    {"criterion_id": "c2", "revealed": "true", "quote": "verbatim shown text", "start": 120, "end": 168},
    {"criterion_id": "c3", "revealed": "partial", "quote": "...", "start": 12, "end": 40},
    {"criterion_id": "c1", "revealed": "false"}
  ],
  "judgment_ids": ["..."], "model": "...", "question_set_version": "reveal-judgment-v1", "known_at": "..."
}
```

**Quote check.** A quote must be nonblank and an exact substring of the stored shown text; its offsets are recorded.
Passage decoding makes this true by construction, so a failure means a corrupted decode, not a model's paraphrase. A
quote equal to the whole shown text is allowed (shown as "the whole reply").

**One re-ask.** A response that fails the declared contract (a criterion missing, a tie, a quote that is not
verbatim) is discarded and asked once more inside the same admission, the shared structured-contract rule
(`ai/structured_contracts.py`). Transport retries stay the provider's own.

**"No answer".** Any of: no Decider routed or ready, refused by spend, transport failure, a tie or invalid answer after
the one re-ask, no rubric and no key to compare against, or more than 127 criteria. Each is stored as a verdict row with
its status and no effect, and the word count stays in force for that display (owner's rule 1). There is no retry loop.
A cancellation stores nothing and the display stays unjudged.

### 2.2 When it is asked

**After the help is shown, never on its path**, except where a decision is taken at the moment of display:

- **Tutor help (stage 1).** A job is enqueued in the transaction that stores the answer (`update_question_event_answer`,
  `tutor_qa.py:1370`), claimed once through `judgment_work_claims`. A start-up sweep picks up displays above the tag
  with neither a verdict nor a claim (a crash between commit and ask). The learner's next decision that reads it is the
  next submit, usually tens of seconds later.
- **Teacher help during an open check (stage 2).** The learner can answer the check next, so the withdrawal is decided
  at the turn. Recommended: ask in line, after the turn is accepted and before its effects commit, bounded by the
  Decider request's own timeout, with the count deciding when it does not answer (question 4). This is not a guard: the
  reply is shown either way; only the check's disposition waits.
- **Generated hints (stage 4).** The text exists before it is shown (a prepared hint starts unshown,
  `hints/service.py`), so it is judged when prepared and the verdict is usually there at delivery.
- **TE6's screen (stage 2)** runs at the lesson's close, days before the check is due: asked there.
- **Batching.** One request per display covers all its criteria and the overall question. A lesson message on several
  items asks one request per item (or packs items up to 128 questions); a Reader answer with several live reserves packs
  two questions per reserve.

### 2.3 Where the verdict lives and how replay reads it

- **`reveal_verdicts`** (migration in stage 1; role `RAW_LEDGER`; append-only triggers like `reveal_events`): one row per
  judged display and target, with the fields above, `displayed_at` (when the help was shown: the time readers' windows
  use) and `known_at` (when the verdict was stored: the time that decides what was "in force"). The per-question
  distributions stay in `judgment_ledger`, as for every Decider judgment.
- **Why a table and not `judgment_ledger` alone:** a display that scored 0 has no ledger row today, so a verdict that
  finds a paraphrased solution needs a row the readers can find by item, topic and time; and the readers are SQL hot
  paths that need an index on those columns.
- **Replay never asks.** Rebuild reads `reveal_verdicts`. A decision replayed at time *t* reads verdicts with
  `known_at <= t` (the evidence packet spec's "what LearnLoop knew"), so a rebuild reproduces the live decision whether
  or not a verdict came later. Attempts keep their recorded `primed`, as today.
- **The display identity already exists** for every surface: `question_events.id` (tutor and Reader), `help_assists.id`
  (hints, figures, workbench help), the lesson turn (Teacher). No new identity is minted.

### 2.4 What switches from the count to the verdict

All readers go through stage 0's one function, which takes the ledger rows, the verdicts and a cutoff. For a display
with a verdict known by the cutoff, the verdict replaces that display's rows (the reply's own row and its chip and
excerpt rows: the judgment saw all of them). For a display with no verdict yet, or a "no answer" verdict, its rows count
exactly as today. A verdict that finds a reveal in a display that wrote no row adds the exposure at `displayed_at`.

| Decision | With an `ok` verdict (recommended answer to question 1) | Pending or no answer |
|---|---|---|
| Priming at submit | primed when any judged display in the window gave the answer away, or when the criteria judged fully revealed across the window's displays together cover the rubric; partly revealed criteria are recorded, quoted and do not prime; unjudged rows still sum against 0.35 until stage 5 | the count, as today |
| A "Check once" with standing exposure | as priming | the count |
| Cold check holds | any criterion revealed or partly revealed holds the task for the cold delay, from `displayed_at` | any row, as today |
| A delayed check's own item | any criterion revealed or partly revealed makes the answer not cold | any row |
| Independence of a production | any criterion revealed or partly revealed makes it inadmissible | any row |
| Coldness receipt, `answer_leakage` | any criterion revealed or partly revealed fails it | any row |
| Coldness receipt, hard or soft tutor question; field signal's leak flag | `gave_away_answer` | the stored `leak_suspected` (0.8) |
| "Not right now" refusal | reads the same function (it already reads coldness as submit does) | the count |
| Feedback | the quote under each criterion it covered (P6's layout) | today's "with help" line |

This keeps today's two tiers and gives each a meaning in place of a number: "any part of the answer was shown" for the
strict readers, "the answer was given" for priming. Nothing is summed against a cutoff once every display on the item is
judged.

**Amended at stage 1's review (2026-12-07, the orchestrator's rulings).** (1) What a read knows is ordered by the
verdicts' sequence, never by `known_at`: every decision records the largest verdict sequence it saw (its watermark) with
the verdicts that decided it, a read of a recorded decision applies only verdicts at or below its watermark, a live
read applies all, a read below the tag none; the display window stays a time bound of its own. (2) An exact-key floor:
a display whose shown text contains the item's normalized key of twelve characters or more stays a reveal by its own
rows whatever the verdict says, unless the learner's own work before it stated the key; a verdict replaces only rows
that are not such a statement. (3) Partly revealed stays recorded only (owner, Q1).

**Narrowed at the second review (2026-12-07).** The floor applies only to that unambiguous case. A shorter key (`10`,
`0`, `Paris`, `2/13`) is never floored, on either side of the learner-restatement exemption: telling "the answer is 10"
from "take 10 seconds" is an explicit-answer judgment, the Decider's, and a hand rule for it would be either too weak
or too strict. For a short key the verdict decides and the count is the fallback exactly as before the verdicts: a short
literal answer shown while its judgment is pending or deferred counts as the count reads it (pre-existing, by
decision), because a stricter rule would cost cold-check data on incidental numbers.

**The cutoffs that stay.** Every "before show" guard in 1.2 stays lexical, with its 0.8 (the earlier rule; a model at
show time is the hot path the rules exclude). The worked-help withhold (`tutor_qa.py:1346-1360`) keeps reading
`leak_suspected` for that reason. The stored `leak_overlap` and `leak_suspected` keep being written as the count, beside
the verdict, so the agreement report can compare them.

### 2.5 A verdict that arrives late

The attempt keeps what was in force at its submit (recommended answer to question 2). Why: replay already reads the
recorded `primed` and must (a ledger window moves on); revising it would need a correction event, a regrade of the
attempt's evidence and a whole-vault rebuild from that attempt on, for a case that needs a submit within seconds of a
tutor reply. What a late verdict does change: every decision still open (the next attempt, a cold hold, a delayed check
not yet answered, a reserve not yet burned). A cold task's re-timed `not_before` that a pending count already wrote is
not undone (it is a stored write; `serve_eligibility.pending_writes`).

The attempt records which rows and verdicts decided it (the eligibility decision already returns `reveal_event_ids`;
its debug payload gains the verdict ids beside `auto_primed_reveal_total`), so feedback and audits name them. A quote
that arrives after the attempt was counted is still shown in its feedback, with a plain line that it did not change how
this answer was counted (question 2, option a). The agreement report counts these cases, so the owner sees how often
the window matters.

### 2.6 History

Recommended (question 3): nothing recorded is rewritten or re-judged at the upgrade. Old attempts keep `primed`; old
displays keep their rows. After activation, the ordinary job judges displays whose window is still open (shown since
their item's last attempt), so the next attempt on each item is decided by a verdict like any new one. No model call
runs inside the activation (an activation is one atomic transaction).

**Cost**, estimated from the request's shape, not measured (the experiment's public report has no token or cost
totals): a request carries the shown text about `1 + 4c` times for `c` criteria (each sentence and the whole text are
offered as "true" and as "partial"). A 400-token reply on a 4-criterion rubric with its stem and key is about 7,000
input tokens: about $0.00015 at the listed price, the same order as the code's own "about $0.0004 a decision". A
thousand stored replies cost well under a dollar. Cost does not decide the history question; meaning does.

### 2.7 What this does not change

- **The grader stays blind.** It never sees a verdict, the help or the quote; grading requests are byte-identical.
- **No switch.** Below the tag nothing runs and every reader is byte-identical; at the tag the verdict decides. No
  `[decider_routes]` entry is added (the per-judgment switches of `mvp-0.22` predate the owner's no-kill-switch rule);
  the judgment uses `ask_decider`, whose callers keep their own rows and whose fallback is the count, not an LLM.
- **No new number.** Argmax decides each choice (`decider_judgments.argmax`, no confidence cutoff); a tie is no answer.
- **The one OK.** The Decider's sentence on the OK sheet gains "the help you were shown"; the owner's rule that one OK
  covers every use answers whether to ask again (no).
- **Spend.** One admitted request per display at the listed input price, under the daily envelope. A refusal is "no
  answer".
- **D8 capture.** The quote is not model-written text: it is the learner's own shown text, selected and checked, so
  the capture-before-release rule (`mvp-0.82`) does not gate it. The verdict row keeps its own input identity (shown
  hash, contract, question set). The quote is shown only where the help itself may still be shown (the stored answer's
  read rule, from G6's fixes: `refactor-g6-fixes-1.md`).

## 3. What the stored-replies experiment showed, and what it does not

**What it showed** (run of 2026-12-04 on backup copies of the owner's three vaults at `mvp-0.79`): every collected
sample was judged; every quote was verbatim; no request needed its re-ask; the copies were unchanged. No stored reply
reached the 0.8 cutoff, so that rule never fired on this history, while the Decider judged a substantial minority of
the same replies to have given the answer away. At 0.35 the two agreed on most replies and disagreed in both directions
in roughly equal numbers (paraphrased solutions the count misses; shared vocabulary it over-counts).

**What it does not show:**

- **Accuracy.** Disagreement is not error. No owner-labelled sample exists; the record itself says replacement needs
  blind labels on both disagreement classes and agreements, per source.
- **Size.** One learner's history, small. The counts went to the owner and are not in the tracked record, so this note
  cannot give the sample size, the cells by source, or the shares.
- **Quotes.** 100% verbatim is by construction (passage selection), so it says nothing about whether a quote supports
  its criterion.
- **Cost and latency.** The public report has no model id, token or cost totals, and no latency.
- **Priming.** The counterfactual is descriptive: most replies are linked to an attempt by time order, not by a stored
  link, and other causes of priming are not controlled.
- **The prompt here.** The experiment's prompt had no learner draft; this design adds it.

**What that implies for staging.** Start where most help is (tutor help on practice items), with the count still
written beside every verdict. Stage 1 adds an agreement report (each verdict beside the count, both disagreement
directions, "no answer" rates, latency, cost, late verdicts) and, in its review, a blind owner-labelled sample drawn
from it. Following the owner's rule against evidence gates, neither the report nor the labels gate the landing; they
inform the next stage. Teacher, Reader and hints each get their numbers from the same report once they land. Stage 1's
latency numbers settle question 4 before stage 2. A small offline rerun of the harness with stage 1's prompt (with the
draft) on the same copies costs cents and is worth the owner's OK before stage 1 lands.

## 4. Stages

Each lands alone, with its own record, an adversarial review and one fix round (the owner's per-phase rule). Tags are
named at landing (`mvp-0.84` is the latest here); each is one constant, one upgrade row and one test row.

**Stage 0. One read of "was this answer shown".** One function in `serve_eligibility` (the leaf every serve path
already shares) answers the two questions of 2.4 for an item or topic, a window and a cutoff, from ledger rows and
verdicts; its SQL twin replaces `total_reveal_amount` and the direct reads. Every reader in 1.3 calls it; the census
classifies all 27 files as live decision, replay or report. With no verdicts it is byte-identical. No tag, no
migration. Proof: the equality of each reader's result on the head fixture and on a synthetic vault with one row per
reveal kind (including a routine display, a self-grade disclosure and a row under 0.35); the protection surface matrix
unchanged; the gate. Review: the diff and the gate (a pure move).

**Stage 1. Tutor help on practice items.** Scope: the judgment module (inputs, question set, decode, quote check, one
re-ask, store); `reveal_verdicts` with its table role; the job, its claim and the start-up sweep; the stage 0 function
reading verdicts as in 2.4; the coldness receipt's hard or soft and the field signal from `gave_away_answer`; the
attempt's record of what decided it; RA-DESIGN-1 fixed in the count (the tutor reply measured with the span measure, as
hints are, so the fallback sees a stated short key: no number added); feedback shows the quote per criterion on the
desktop and the phone (P6's layout; the UX audit owns the words; the frontend may land as 1b right after); the
agreement report; the spec section of 1.5; the OK sheet's words. Tag: yes, upgrade row `idempotent_projection` (only
new events behave differently; the job, not the activation, judges open windows). Migration: yes. Identity pins: the
question set and prompt registered; nothing else moves. Fail-first tests (strict xfails first): a reply that states a
paraphrased solution with no shared token primes the next attempt once judged; a reply that shares the stem's
vocabulary above 0.35 primes nothing and holds no cold task once judged "not revealed"; a stated short key ("2/13")
writes a ledger row (RA-DESIGN-1); pending and each "no answer" status leave the count deciding; a non-verbatim quote is
re-asked once, then "no answer"; a verdict after submit leaves the attempt and a rebuild byte-equal and shows in
feedback marked; replay with a Decider client that raises never calls it; below the tag everything is byte-identical;
grading requests are unchanged; two windows that both partly reveal different criteria prime when their fully revealed
criteria cover the rubric (question 1). Review: Astra adversarial review and one fix round; the owner's blind sample
from the agreement report.

**Stage 2. Teacher.** Scope: the open check's withdrawal on the verdict for the check's committed solution and rubric
(withdraw when it gave the answer away; partly revealed criteria recorded on the check, for a later learned weight in
the lesson-weight fit, which is its own tag); in line as in 2.2 (question 4); lesson displays on the topic's items
judged by the job (they feed the strict readers and the delayed-check picker); TE6's gate 3 asks the judgment at the
lesson's close (`REVEAL_JUDGE` becomes the verdict; "uncertain" stays for a check whose verdict did not come). Closes
TE5-R17: no hand-set cutoff decides the withdrawal. Tag: yes; no migration. Fail-first: TE5-R17's own case (two nearly
identical replies on either side of 0.35 get the same disposition once judged); a paraphrased solution withdraws; a
reply restating the learner's own step does not; Decider down: the count decides.

**Stage 3. Reader reserves.** Scope: each Reader answer is judged against every live reserve (two parts: the question
and its answer). A hash or fingerprint echo burns at once (an exact echo, not a judgment). A word-pair floor hit holds
the reserve (not served as unseen) until the verdict: burned when the verdict says the question or answer was shown,
released when it says neither, burned by the floor when the verdict does not come (question 5). A verdict also finds
reserves the floor missed. Tag: yes (which reserves are served changes); no migration (the verdict table's target is
the surface). Fail-first: a paraphrased reserve is burned; a topical answer that shares word pairs is not; the floor
burns when the Decider is down.

**Stage 4. Generated hints, figures and workbench help.** Scope: judged when prepared; delivery writes the verdict's
effect, else `reveal_amount`; authored hints keep their exemption (H2b's ruling). Tag: yes; no migration. Fail-first: a
hint that paraphrases the decisive step primes; a figure's readout that states the key primes; a prepared hint never
shown has no effect.

**Stage 5. The rest of the numbers.** Scope: repair displays (their shown text in place of the declared
`answer_reveal_budget`), passages shown by Find Sources and Compare, a delayed check's topic sum, TE6's gates 1 and 2 (a
"question shown" part), and the inline veil's measured openings if the selective-veil design keeps them (section 5).
Then `AUTO_PRIME_REVEAL_THRESHOLD` and `READER_REVEAL_OVERLAP_THRESHOLD` decide nothing and are deleted; the ledger's
`amount` stays as the count's record. A full answer display stays 1.0 (it is the key, by definition). Tag: yes.

**Stage 6. The contamination report.** It reads stored verdicts first and never re-asks one; for a pair without one it
asks the shared judgment with the item's criterion ids in place of the two-text question; its floor becomes the
verdict. No tag (an offline report; it changes nothing served).

**Stage 7. Follow-up novelty.** At a follow-up's creation: "does answering this follow-up need work the earlier item
did not?", per criterion of the follow-up, with the quote of what carries over. Stored per item-revision pair;
`diagnosis/causal_activity_policy.assess_near_clone` (`:342`) reads it for new classifications in place of surface
group ids, the group ids while it is pending. Tag (certification eligibility moves for new verifications); old
groupings kept.

**Stage 8. Which facet a criterion measures.** Per item revision, one batch: "which of these facets must a learner
exercise to earn this criterion?" (ids, several, none, or cannot tell). Frozen into the next presentation's contract;
`learner/recall_coverage._inferred_criterion_facet_weights` (`:813`) word matching stays only while pending. Authored
maps win. Tag (evidence attribution moves for new presentations).

## 5. Work in flight or designed

- **The selective veil** (`reader-selective-veil-design.md`). Its Q2, "does opening anything during a check always make
  the answer practice", is the owner's and is not presumed here. If yes, the inline check's measured openings and their
  `revealed()` amounts go (the veil's stage 1) and stage 5 has nothing to do there. If no, stage 5 judges a measured
  opening's shown text like any other display. Either way the veil's own stage 4 (verdicts per candidate, criterion and
  book passage, computed at check creation) uses this judgment's question set and store with a passage as the shown
  text; a book passage judged once stays true per revision.
- **TE6, delayed checks as exam items.** A held check refuses all help, so its own help is never judged (nothing is
  shown). What a lesson showed before the check was published is judged by stage 2 (gate 3). A verdict that arrives
  after a check was published and finds the lesson gave it away marks the check `exposed`, as the ledger does today.
  Feedback on a held check is held with its grade; its quote waits with it.
- **Workbench v3 "Not right now".** The refusal reads coldness through the same function and is decided again inside
  the deferral's transaction, so a verdict that lands between the screen and the press is honoured. A test covers it in
  stage 1.
- **D8 input capture and paid results.** A retry that restores a paid grade recomputes priming "exactly as for a fresh
  submit" (`mvp-0.82`): it reads what is in force at the retry, which may include a verdict the first try did not have.
  That is the same rule as 2.5 and needs no change. The judgment is not a diagnosis producer, so it writes no capture;
  its verdict row holds its input identity.
- **The evidence packet spec** gets the section of 1.5, and its EP0 attempt facts gain the verdict beside the reveal
  rows.

## 6. Owner questions

The first three block stage 1.

1. **What does a partly revealing verdict do?**
   (a) Two tiers, as today's two uses: the strict readers (cold holds, a delayed check's own item, independence,
   coldness receipts) count any criterion revealed or partly revealed; priming happens only when help gave the answer
   away or the fully revealed criteria across the window cover the rubric; partly revealed criteria are recorded and
   quoted, and a learned weight for them comes later. (b) Any revealed or partly revealed criterion primes. (c) The
   share of rubric points revealed, summed against 0.35 (keeps the number: ruled out by the standing rule).
   **Recommended: (a).** It keeps today's strictness for measurements and stops vocabulary from priming practice.
   **Owner's answer (2026-12-06): partly revealed is recorded only.** It is stored and can be quoted and changes no
   decision: not cold holds, a delayed check's own item, coldness receipts, independence or priming. Only a criterion
   judged revealed, or the help giving the answer away, acts: the strict readers count a display whose verdict gave
   the answer away or fully revealed a criterion; priming happens when a verdict gave the answer away or the fully
   revealed criteria in the window cover the rubric. (The owner's reason: too strict leaves very little cold-check
   data; where there is a choice, take the reading that keeps more answers cold.) This replaces 2.4's "revealed or
   partly revealed" in the strict rows.
2. **A verdict that arrives after the attempt it concerns.**
   (a) The attempt keeps what was in force; the quote still shows in its feedback with a line that it did not change
   the count; open decisions use the verdict. (b) Revise the attempt: a correction event, a regrade and a rebuild from
   it. (c) Submit waits for a pending verdict, up to the Decider request's timeout. **Recommended: (a);** the agreement
   report counts how often it happens, and (c) can follow if it is common. **Owner's answer (2026-12-06): (a).**
3. **Stored history at the upgrade.**
   (a) Nothing re-judged; open windows judged by the ordinary job after the upgrade. (b) Judge every stored reply and
   keep the verdicts as information only (under a dollar for a thousand replies, estimated). (c) Judge everything and
   rebuild history from it (old `primed` values move: a whole-vault rebuild). **Recommended: (a),** with (b) as a later
   offline report if the owner wants the history's agreement numbers. **Owner's answer (2026-12-06): (a);** the
   ordinary job judges only displays whose window is still open after activation.
4. **The Teacher's withdrawal: in line or after?**
   (a) Ask in line before the turn's effects commit, the count deciding on no answer (the reply waits for the Decider
   once per help reply during an open check). (b) Withdraw by the count at once and restore the check if the verdict
   says nothing was given away. **Recommended: (a),** after stage 1's latency numbers; (b) shows the learner a
   withdrawal that may be taken back.
5. **A Reader reserve that the word-pair floor flags.**
   (a) Hold it (not served as unseen) until the verdict; burn or release on the verdict; the floor burns on no answer.
   (b) Burn at once as today; the verdict only finds what the floor missed. **Recommended: (a);** a burn cannot be undone.
6. **Judge the remaining number uses (stage 5)** so the 0.35 and the Reader's 0.5 can be deleted? (a) Yes. (b) Stop at
   stage 4 and keep the cutoffs for repair displays and passages. **Recommended: (a).**

Answered by a standing rule, not asked: no switch for the judgment (no kill switch); no new consent (one OK covers all
uses; only the sheet's words change); the learner's prior work may go to the Decider (learner data is not private from
models, the grader stays blind); no evidence gate on stage 1 (live changes over shadow); the quote's words and place
belong to the UX audit's P6.

## 7. Checked, and not checked

**Checked (by reading, at `6f101982f8`):** every use of the measures and cutoffs listed in 1.1 and 1.2
(`grep` for `answer_leak_overlap`, `span_answer_overlap`, `span_leaks_expected`, `solution_overlap`,
`AUTO_PRIME_REVEAL_THRESHOLD`, `lexical_reserve_reveal`, `reveal_amount`); the reveal ledger's writers and its readers
in `serve_eligibility`, `attempts.py`, `reveal_ledger.py`, `delayed_checks.py`, `delayed_check_exposure.py` and
`coldness_receipt.py`; the replay of `primed`; the Decider's module, its API limits, route, price, admission, reuse and
failure handling; the contamination report's Decider question; the experiment record and its harness's prompt,
request and decode; ledger rows RA-STORED-1 to 7 and TE5-R17; the evidence packet spec §3 and §6; the selective-veil
design; TE6's record and its exam-class design; the `mvp-0.81` and `mvp-0.82` records; the one-OK record; the
migrations that shaped `reveal_events`. RA-DESIGN-1 was found by reading `answer_leak_overlap` and the existing tests
that pin its zero for short keys (`tests/test_reveal_ledger.py:128-132`); it was not run.

**Not checked:** the 27 reader files beyond the ones named (stage 0's census does that); the frontend's feedback
components; the sidecar's job runner and how a post-answer job is queued today (stage 1 picks the mechanism); the
Decider's latency (never measured); the experiment's counts (not tracked); whether every practice item resolves a
rubric with criterion ids in its pinned contract (items without one fall to "no answer"); adaptive difficulty's replay
of reveal times beyond the material view's read; the follow-up novelty and criterion-facet sites beyond the two
functions named; an earlier survey of Decider sites (kept outside the repository) was read for leads, and every claim
taken from it was checked in the code above.
