# To measure or look into later, once there is more data

Decisions taken on judgment that data can later confirm or overturn, and questions that cannot be answered at today's
volume. Each entry says what was decided, what to measure, on which records, and what result would change the
decision. Add an entry whenever a decision is taken "for now"; remove one only with a dated note of what was found.

No entry here names a threshold in advance unless one is pre-registered elsewhere: the comparison comes first, the
decision after it, by the owner.

## 1. Partial reveals stay non-priming (owner, 2026-12-08: "keep it and measure")

- **Decided:** a reveal judgment of "partly revealed" moves nothing; the attempt still counts as cold (mvp-0.86,
  question 1 of `reveal-adjudication-design.md`). Kept so that cold-check data is not starved.
- **Risk:** answers given after a partial reveal may succeed more often than truly cold ones, inflating cold success.
- **Measure:** cold first-attempt success after a window whose only verdicts were "partly", against cold success on the
  same items (or the same learning objects at similar predicted difficulty) with no reveal in the window. Records:
  `reveal_verdicts`, the attempts' coldness receipts, AD's forecast for each attempt as the difficulty control.
- **Would change it:** a clear, repeatable gap. The options then are to count "partly" as a hold or to give it a
  learned weight; a hand-set discount is not an option.

## 2. One clean cold pass certifies (owner, 2026-12-08)

- **Decided:** the certification bar becomes one clean cold pass, for any grader, so that facets are demonstrated
  sooner ("if it was just lucky, then later performance should imply this"). Design and build are queued with the
  evidence successor; until it lands the bar is as built (about 0.70 of a unit per pass, two distinct surfaces).
- **Risk:** a lucky or leaked pass certifies a cell; recognition items can be guessed.
- **Measure:** of cells demonstrated by a single pass, the share whose later cold evidence contradicts it (the 14-day
  held-out certification probe, later cold attempts on other surfaces), split by item format (recognition against
  constructed response) and by grader. Compare with cells that had two surfaces before the change.
- **Would change it:** single-pass cells failing later cold evidence much more often than two-surface cells, in
  particular for recognition items.

## 3. The router's learned pieces stay live (owner, 2026-12-08)

- **Decided:** the policy weight, the learned tail, the return slope and the cause slopes stay live as long-horizon
  infrastructure, with their defects fixed in the decision successor.
- **Look into:** when each leaves its prior (posterior variance against prior variance over time), and whether a
  decision would have differed with the piece held at its prior. Records: the router's decision receipts and logged
  propensities.
- **Would change it:** a piece that still sits at its prior after a long period and has cost defects or gate time in
  the meantime is a candidate for removal.

## 4. Numeric probe posteriors (open question, 2026-12-08)

- **Observed (ledger G3-4):** on every measured causal-probe presentation, each locked hypothesis mapped to the card's
  open-set row, so the answer could not move the posterior.
- **Measure:** over all probe episodes, the share in which at least two locked hypotheses map to different card rows,
  and, for those, whether the posterior's leading hypothesis agrees with the diagnoser's later reading and with the
  learner's own choice among the offered hypotheses.
- **Would decide it:** if almost no episode separates its hypotheses, the numeric posterior is retired for generated
  probes; if many do and the posterior agrees with later evidence, it is worth binding properly.

## 5. First rating for a one-point item (owner's direction, 2026-12-08)

- **Today:** a correct answer on a one-point item is rated "easy" (first interval about 8.3 days; "good" gives 2.3).
- **Direction:** use what each attempt already records (the confidence tap, how it felt) to tell easy from good, not
  the score alone. Design queued.
- **Measure:** whether those signals predict recall at the next review, at equal score. Records: attempts with their
  confidence and feel fields, the next review's outcome and elapsed time.
- **Would change it:** if the signals carry no information about later recall, a correct one-point answer should rate
  "good".

## 6. Feature-qualified certification, AD4 (owner, 2026-12-08: not urgent)

- **Look into:** entry 2's measurement split by item difficulty and cueing. Easy or cued items certifying cells that
  later fail is the case AD4 exists for.

## 7. The AD comparison flags' power under the fixed ρ-grid mixture (owner, 2026-12-08: "I prefer two sided A")

- **Decided:** the five comparison flags (sharing, coupling, reading, verdicts, lessons) read a two-sided fixed ρ-grid
  normal-mixture confidence sequence at α = 0.05 (amendment A19 of `adaptive-difficulty-ad23.md`), valid for the
  running average of the conditional log-loss differences. G-AD3-9's power condition is recorded as a failing
  pre-registration: 0.75 of seeds fire at 300 first attempts against the required 0.80 (0.805 at 325 on the gate's own
  seeds; 0.80 is reached at about 318 attempts read once, at about 283 if read at every step, on 4,000 independent
  runs).
- **Risk:** a component that predicts first attempts worse is flagged later than the registration intended, so its
  switch-off is recommended later.
- **Measure:** in each vault's AD report, how many first attempts each comparison has before its flag first leaves
  "can't tell yet", and how often a flag that fires later turns back. Records: the reports' flag details (`n`,
  `lower`, `upper`) over time, or a replay of the prequential records at past cut-offs.
- **Also open:** whether a one-sided version is wanted (the flags act only on "worse"; one-sided at α = 0.05 would
  narrow the harmful side). It would change the honest lines' "helping" reading and the multiplicity across the five
  flags, so it is the owner's call, not a tuning step.
- **Would change it:** flags in real vaults rarely reaching a verdict within the attempts a learner makes on a
  subject, or the owner wanting earlier warnings at the cost of the "helping" side.

## 8. The capture window of a lesson's paid answer (lesson steps LS4, 2026-12-08: "for now")

- **Decided:** a teacher's or grader's paid answer is retried while the database is busy for
  `max(busy_timeout, the request's provider timeout)` (180 s by default), each SQLite wait capped by what remains,
  then reported unsaved (`result_unsaved`); nothing is resent. This is not a measurement: spec_lesson_steps_background_v1
  §16 asks for a bound from the longest legitimate writer, and only synthetic vaults were measured (an activation
  0.09 to 0.15 s, a backup of an 8 MB database 0.03 s; `docs/reviews/lessons-ls4.md`).
- **Risk:** under persistent contention the step waits that long after the provider answered, holding the lesson
  lock; a bound much tighter than real writers tells the learner a paid answer was not saved when a moment more
  would have saved it.
- **Measure:** on a real vault, how long legitimate writers hold SQLite's write lock: `learnloop upgrade`'s activation,
  a backup through `learnloop.db.copies`, a rebuild, the post-attempt worker's longest transaction, a WAL checkpoint;
  and, from receipts, how often a capture met a busy database and for how long (`result_unsaved` steps, the gap
  between a request's end and its capture).
- **Would change it:** a storage-specific bound chosen from those durations replaces the provider timeout.

## 9. Reusing an interrupted lesson turn's paid answer (lesson steps LS4, 2026-12-08: shrunk for the landing)

- **Decided:** a lesson turn's captured answer is reused only under its request's own turn checkpoint key (the lesson,
  the model's name, the exact first prompt). The attempt to restore it by its unresolved turn, whatever the next prompt
  would hash to, was withdrawn after two review rounds (`docs/reviews/lessons-ls4.md`, "Third review: shrunk").
- **Cost:** after a death between the capture and the turn's publication, Continue asks (and may pay) again when a
  correction's refusal entered the transcript (UX-123) or the answer's own token counts moved the compaction boundary
  (UX-124).
- **Measure:** from receipts, how often a completed teacher receipt's capture (`budget_json.capture_key`) is never
  published and its work is answered by a later request instead; split by whether a correction (`structured_recovery`)
  or a compaction decision (`teacher_lesson_id` with a changed `transcript_prefix`) stood between them.
- **Would change it:** a non-negligible rate makes the capture-slot design (a slot per unresolved turn, with
  replacement semantics governing every reuse path) worth building.

## 10. The lesson step's item inventory refresh (lesson steps LS5, 2026-12-08: built with synthetic figures only)

- **Decided:** a lesson step reads every practice-item file at admission and again at each display and accounting
  boundary (reading and hashing every file, parsing the changed ones), with no mtime shortcut
  (spec_lesson_steps_background_v1 §9.3). Measured only on synthetic files (`docs/reviews/lessons-ls5.md`).
- **Risk:** on a large vault, or with a cold page cache or a slow disk, the reads add to every synchronous `lesson.turn`
  and every writing `lesson.view`, multiplied by the number of boundaries a step crosses.
- **Measure:** on a real vault, warm and cold: the admission read, the refreshes of one full step (a reply with a check,
  a close), and a writing view; the number of item files and their total bytes; how often a refresh finds a changed file.
- **Synthetic figures (warm cache):** admission 42 ms / 290 ms / 1.5 s and an unchanged refresh 4 / 14 / 74 ms at about
  500 / 2,000 / 10,000 item files; the admission is dominated by parsing every item.
- **Would change it:** a cost that matters on the synchronous path justifies an incremental scheme that keeps per-file
  exactness: first a content-addressed parse cache (an item parsed once per digest and facet-alias map, reused by later
  admissions), then change notification from the watcher with a full read as the fallback; never an mtime-only test.

## 11. Generated checks waiting on a deleted quick question (lesson steps LS5, 2026-12-08: retry, no persisted material)

- **Decided:** a generated delayed check whose screen cannot read a served quick question's item (deleted or unreadable)
  decides nothing: it stays unserved and is screened again later; restoring the item lets it pass or fail
  (spec_lesson_steps_background_v1 §9.7). No copy of the probe's solution and lineage is kept with its served row.
- **Cost:** a probe item deleted for good leaves every generated cold check of its lesson unserved for good (ledger
  UX-127), and each serving build re-queues their screen jobs (an item-only read each).
- **Measure:** how often a served probe's item file disappears (deleted, renamed, unreadable) and stays gone; how many
  generated checks sit undecided because of it, and for how long; the screen jobs re-queued for them per day.
- **Would change it:** a non-negligible count makes persisting the solution and lineage with `probe_served` (one more
  recorded field, as the question already is) worth its identity and migration review.
