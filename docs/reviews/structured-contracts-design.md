# Structured model answers: the design (22 steps)

The design reference the step records cite (an adversarial-model design of 2026-11-20). Step records say where the build departed from it.

Read-only build sheet at `52b9edc0509e0de4d76dfd4c4b3d6bf8c1eaf379`. No files changed; no tests, network requests, or model calls made.

Notation:

- **V**: verified in this tip’s source.
- **I**: inferred consequence or proposed design.
- Source paths below are relative to `src/learnloop/`; `docs/` and `tests/` are repository-relative.
- **C**: reusable model-answer checkpoint; **C?**: optional checkpoint; **D**: domain/stage reuse rather than `ModelCheckpoint`; **—**: none at the call boundary.
- Budget: **B** = caller-owned admission/envelope; **T** = cumulative token accounting; **A** = only ambient/optional admission at this boundary. **A does not authorize another paid request.**
- **G** = existing semantic guard; **R** = existing semantic retry; **!** = missing guard with a realistic empty/default-answer failure. A schema requirement alone is not a semantic guard.

**1. The call sites**

**V — Inventory boundary.** The common entry is `ai/transport.py:165`, dispatching to `complete` or `complete_legacy` at `ai/transport.py:242`. Operations resolve through `ai/routing.py:178`. Additional structured families use PF’s role table, the router’s schema selector, or E0’s pinned roles; E0 also has a direct Messages-API branch. These must not be missed by searching only literal operation names. Sources: `ops/pf_calls.py:74`, `router/requests.py:525`, `experiments/contextual_embeddings/callers.py:500`.

Embeddings, media transcription/Markdown, video generation, and Decider probability requests are not parsed structured-completion calls covered here. Their route names appearing beside these operations do not make them additional structured call sites. Sources: `ai/routing.py:228`, `ai/routing.py:231`, `ai/transport.py:114`.

The following tables enumerate request families and schema variants; repeated physical sends inside a provider are covered in section 2.

**Direct feature calls**

| Caller → route; parsed schema | Checkpoint / budget | What happens today to empty/defaulted parsed output |
|---|---|---|
| `content/proposals/proposals.py:69` → `authoring`; `AuthoringProposal` | C? / A; checkpoint dispatch at `:119` | Per-item validation and repair; section authoring can fail when questions remain missing (`:752`). UX-40 changes the requested review route; UX-42 supplies anonymous create IDs. Neither is a general empty-proposal retry. |
| `content/pipeline/source_ingestion.py:53` → `canonical_ingest`; `AuthoringProposal` | C / T; `:502` | Window proposals are checkpointed and merged (`:512`). UX-42 normalizes anonymous creates; an empty `items` list contains nothing to normalize. **I !:** usable source can yield no authored material. |
| `content/synthesis/source_unit_inventory.py:92` → `canonical_ingest`; `SourceUnitInventory` | C / T; `:818`, `:928` | Citation validation iterates existing assertions; an entirely empty inventory passes and is saved (`:450`, `:936`). **I !:** teaching content disappears from downstream synthesis. UX-41 protects the stream, not this parsed result. |
| `content/synthesis/source_set_synthesis.py:130` → `canonical_ingest`; `SourceSetSynthesis` | C, pass and shard / T; `:1831` | **R, UX-43:** under `bootstrap_owes_a_topic`, discard first aggregate without a matching LO/blueprint/recipe and rerun; accept the second aggregate as returned (`:1278`, `:1381`). UX-41 fixes integration wording. |
| `content/synthesis/source_set_synthesis.py:146` → `canonical_ingest`; `ConceptGraphStructuring` / `ConceptGraphStructuringWithRegistry` | C / inherited run; `:157`, `:173` | Empty merge/relation proposals are a valid no-op; structuring is best effort (`:2238`, `:2357`). Do not require a merge. |
| `content/synthesis/source_append.py:83` → `canonical_ingest`; `AppendReconciliation` | C / T through shared runner; `:850`, `source_set_synthesis.py:1831` | May legitimately add only links or make no curriculum additions. UX-43’s bootstrap obligation does not apply. Schema permits empty additions (`synthesis/ai_contracts.py:601`). |
| `content/synthesis/vault_epigraphs.py:67` → `canonical_ingest`; `VaultEpigraphBatch` | C / A | **G:** normalize/filter; if none survive, discard checkpoint and return `[]` (`:307`, `:328`). Cosmetic, best effort; no same-run semantic retry. |
| `content/authoring/exercise_authoring.py:125`, `:134` → `authoring`; `ExerciseAuthoring` | — / optional caller admission | **G:** empty items raise `ExerciseAuthoringError`; unusable items can also leave no authored exercise (`:648`, `:950`). Admission already owns a truncation retry (`:131`). |
| `content/authoring/concept_animation.py:109` → `animation`; `ManimAnimation` | — / enclosing animation work | Existing code/render validation and repair rounds (`:1291`, `:1313`, `:1343`, `:1381`). Empty scene must use that recovery allowance, not acquire another loop. |
| Same file `:122` → `animation`; `VideoStoryboard` | — / enclosing animation work | **G/R:** shot count, usable prompts, durations checked before video spend; repair at `:1482` (`:1096`). |
| `curriculum/rung_backfill.py:48` → `authoring`; `RungBackfillClassification` | — / A | Iterates returned items; empty result changes none (`:120`). **I !:** requested backfill silently does nothing. |
| `curriculum/depth_edge_authoring.py:60` → `authoring`; `DepthEdgeInstanceBatch` | — / A | Validates returned instances individually; empty batch supplies none (`:182`). **I !:** requested depth progression has no candidate; later pinning refuses no instances (`:406`). |
| `attempts/grading.py:83` → `grading`; `GradingProposal` / `StuckGradingProposal` | — / optional grading admission | **G:** ordinary practice requires every rubric criterion (`:864`). `grading_admission.py:1` explicitly makes admission conditional on the calling door. Do not turn legitimate zero marks into contract failures. |
| `attempts/blind_grading.py:474`, `:483`, `:490`; `attempts/grading_support.py:1096` → `grading`; `BlindGradingProposal`, `StuckBlindGradingProposal`, `ReferencePolicyBlindGradingProposal`, `StuckReferencePolicyBlindGradingProposal` | — / optional admission per sample | Existing grading validation and PF-c gates handle evidence; reference fields can be nullable/defaulted (`grading_support.py:309`). **G**, but no shared correction. Each sample remains independent. Isolation is mandatory (`blind_grading.py:459`). |
| `diagnosis/split/contract.py:320` → `diagnosis`; `DiagnosisProposal` / `RecitingDiagnosisProposal` | D / optional guard at `split/diagnoser.py:94` | **G:** empty analysis or no surviving event diagnosis when attributions exist becomes `validation_rejected` (`split/validation.py:610`). Optional-mechanism wording hazard remains, below. |
| `diagnosis/misconceptions.py:89` → `grading`; `MisconceptionMatch` | D / A | **!** `"same"` with missing/unknown ID is trusted rather than rejected; `None` can become “new” (`:147`, `:186`). **I:** duplicate/misidentified belief, affecting later diagnosis. |
| `diagnosis/diagnostic_gate.py:63` → `authoring`; `DiagnosticTrials` | — / A | **!** empty planted/clean lists add no trials but set `llm_trials_ran=True` (`:378`). **I:** a diagnostic gate reports model trials without model evidence. |
| Same file `:103` → `grading`; `DiagnosticFireJudgment` | C? / A; `:74` | Returns `bool(fires)` (`:110`). `False` is a legitimate judgment; default `False` is indistinguishable after parsing. Do not require truth. |
| `diagnosis/probe_instance_generation.py:113` → `authoring`; `ProbeInstanceSurfaces` | — / enclosing generation | **G:** blank question/key pairs are dropped; empty list returns no payloads (`:868`). No corrective re-ask there. |
| Same file `:126` → `authoring`; `ProbeFamilyTrials` | — / enclosing generation | **G:** out-of-alphabet trials dropped; no surviving trials returns `None` (`:1502`). |
| `diagnosis/probe_dialogue.py:74` → `authoring`; `ProbeDialogueTurn` | — / enclosing dialogue | **G:** blank question/key returns `None`, as provider failure does (`:420`). |
| `diagnosis/recurrence/judging.py:245` → `same_cause_judge`; `SameOrDifferent` | D / B, `:237` | Closed verdict is the judgment; an empty explanation does not mean “same.” No blanket nonempty-list condition. |
| `diagnosis/recurrence/escalation.py:149` → `diagnosis`; `EscalatedRepair` | D / B | Eliciting operators require a question (`:70`); already-used operator rejected after call (`:157`). Other blank prose is not generally guarded. **I !:** an escalation can have an unusable explanation. |
| `diagnosis/text_gaps/judges.py:176` → `learner_gap_judge`; `SameOrDifferent`, for same-prerequisite and same-belief | D / B, `:143` | Verdict drives the pair judgment; empty rationale is not an empty verdict. |
| Same file `:365` → `learner_gap_reader`; `LearnerGap` | D, except note cases / B | `GapReading.from_gap` interprets the result (`:372`); “none” is valid. Note reading explicitly avoids checkpoints (`text_gaps/contract.py:72`). |
| Same file `:422` → `learner_gap_judge`; `NeededVerdict` | D / B | Required yes/no/unsure verdict is persisted; blank rationale is currently accepted (`:425`, `text_gaps/contract.py:291`). |
| Same file `:478` → `authoring`; `PrerequisiteDraft` | D / B | **!** titles/descriptions/statements are stripped and handed to creation, with no nonblank draft check at this boundary (`text_gaps/actions.py:242`, `:278`, `:298`). **I:** empty or failed prerequisite creation after paying for a draft. |
| `content/facet_identity/judge.py:797` → `facet_identity_judge`; `FacetPartitionVerdict` | C / B; `:725`, `:793` | Empty partition is conservatively interpreted as singleton/distinct facets (`:329`). This is a meaningful fallback, not permission to demand merges. |
| `content/proposals/method_phrasing.py:647` → `rubric_phrasing_judge`; `RubricPhrasingReading` | D / B | **G:** coverage checked after call (`:616`, `:650`); empty criteria cannot cover a nonempty rubric. |
| `content/proposals/method_statement_judge.py:335` → `rubric_phrasing_judge`; `SourceStatementReading` / `VariantStemReading` | D / B | Verdict enum is required; empty rationale is allowed (`:169`, `:179`). |
| `reader/reader_requests.py:112` → `tutor_qa`; `ReaderPresetSynthesis` | D / A | **G:** empty content or no valid cited span raises `ReaderRequestError` (`:625`). |
| `reader/reader_quick_check.py:206` → `tutor_qa`; `ReadingQuickCheck` | D / A | **G:** blank question/key or no valid cited span raises `ReaderQuickCheckError` (`:466`). |
| Same file `:226` → `tutor_qa`; passage `ReadingQuickCheck` | D / B via `_admitted_passage_check` | **G:** same checks; failure releases the claim (`:618`, `:632`). Metered request uses `single_request` (`:388`). |
| Same file `:1045` → `tutor_qa`; `ReadingActiveCheck` | D / B | **G:** selection question/derived answer validated before insertion (`:1054`, `:1168`). `next_step` deliberately leaves authored answer text empty; the book’s following spans are its key (`reader/ai_contracts.py:193`). |
| `tutor/tutor_qa.py:186` → `tutor_qa`; `TutorAnswer`, `ReaderTutorAnswer`, explorable/show-me combinations, each with/without tools | D / enclosing tutor admission | **!** no general nonblank `answer_md` guard before recording/display (`:1326`, `:1438`). **I:** blank tutor reply. Tool-only intermediate responses and valid excerpts require a conditional predicate, not unconditional `answer_md.strip()`. Schema selection: `:196`. |
| `tutor/teach_back.py:95` → `teach_back`; `TeachBackQuestion` | D / A | **!** sanitized empty question is appended and `asked_count` advances (`:422`). **I:** blank student question consumes a follow-up. |
| Same file `:111` → `teach_back`; `TeachBackAuthoring` | D / A | **G:** nonblank prompt/key, transfer and criteria checked (`:1123`). |
| `tutor/promotions.py:58` → `tutor_qa`; `PromotionAnalysis` | D / A | Empty attributed facets/no covered item are representable outcomes, not necessarily failed output (`tutor/ai_contracts.py:315`). |
| `followup_run/authoring.py:229` → `followup_probe_author`; `FollowupProbeAuthored` | —; durable workflow continuation / B | **G/R, UX-45:** six retryable reasons, with terminal exclusions and protection checks; job owns retry/deadline (`authoring.py:242`, `jobs.py:435`). |
| `teacher/service.py:1462` → `teacher`; eight `TeacherTurn*V1` combinations selected by visuals/episodes/TE2 | D transcript / B | **G/R:** empty turn rejected, then teacher loop retries up to existing consecutive-failure policy (`:1478`, `:1625`, `:1260`). Whitespace-only `message` passes the truthiness check. **I !:** apparently blank turn. Optional prediction/check wording hazard remains. |
| `daily_plan/router_runtime.py:736` → `router_llm`; `RouterLLMAnswerV1/V2`, `RouterLLMRestraintAnswer`, `RouterLLMChoiceV3`, `RouterLLMRestraintV3` | runtime reuse / B | Parsing later rejects missing option distributions/forecasts; empty rationale can survive (`router/requests.py:474`, `:505`). Existing fallback is component failure; call boundary currently marks parsed answer `ANSWERED` (`router_runtime.py:760`). |
| `daily_plan/router_teach_back.py:181` → `router_llm`; `TeachBackSummary` | C / B | Three empty lists are clipped and checkpointed (`:191`). **I !:** a nonempty dialogue supplies no summary context. |
| `field/probability_prep.py:421` → `llm_probability_llm`; `ProbabilityJudgment` | file checkpoint + receipt recovery / B | Probability validity checked; missing numeric answer is not silently manufactured (`:304`, `:414`). Metered branch disables hidden repair. |
| `cli/field_classification.py:149` → `field_question_classifier`; `QuestionClassification` | D classifier cache / B | Empty mappings are explicitly allowed for uncertainty; unknown IDs are recorded but not cached (`:124`, `:156`). Command cap currently has zero retries (`:172`). |
| `cli/ai.py:380` → selected probe provider; `LatencyProbe` | — / explicit diagnostic command | Route-health measurement, not learner content. Contract should check the requested probe response, within that command’s admission. No five-fix guard. |

**Calls using the shared paid-call wrapper**

**V — Common checkpoint/budget behavior.** These calls use `practice_index/paid.py:425`: raw parsed result is checkpointed at `:514`; a supplied `validate` runs before that at `:513`. Otherwise later feature validation cannot prevent a semantically bad raw checkpoint. Metered attempts use `single_request`; retries are admitted and reconciled inside the existing `SpendBudget` (`:486`). Thus all rows below are **C/B**, except an explicitly repository-free use of the wrapper.

| Caller → route; schema | Current semantic behavior |
|---|---|
| `practice_index/dossiers.py:525` → `practice_dossier`; `FacetDossierDraft` | **G:** needs at least one cover and one move, through `render_dossier` (`:302`). |
| `practice_index/retrieval.py:697`, `:983` → `practice_rerank`; `PracticeRerank`, `MixedPracticeRerank` | **G/R:** shared listwise coverage validator; missing judgments raise and enter existing paid retry (`practice_index/listwise.py:135`, `:236`). Empty picks can be valid. |
| `practice_index/evaluation.py:706`, `:750` → `practice_query_writer`, `practice_relevance_judge`; `WrittenQueries`, `RelevanceLabels` | **G:** supplied per-call validators run before checkpoint. |
| `source_retrieval/queries.py:175` → `source_query_rewrite`; `QueryRewrite` | **G/R:** must supply passage or keywords (`:136`); terminal failure uses existing rewrite fallback. |
| `source_retrieval/verify.py:78`, `find_sources.py:138` → `source_rerank`; `SpanVerification`, `IntentVerification` | **G/R:** listwise candidate coverage. Negative judgments/no picks remain valid (`practice_index/listwise.py:135`). |
| `source_retrieval/library_ask.py:203`, `:242`, `:321` → `library_organizer`; `OrganizerResult`, `OrganizerRolesResult`, `OrganizerExplorableResult`, `OrganizerRolesExplorableResult` | Listwise validation; organization/citation processing remains feature-owned. Do not treat “no suitable passage” as inherently invalid. |
| `source_retrieval/passage_cues.py:882` → `passage_cue_judge`; `CueJudgeResult` | **G/R:** listwise coverage; no selected cue can be valid. |
| `source_retrieval/role_labeller.py:120` → `role_labeller`; `RoleLabellerResult` | **G/R:** listwise coverage, including explicit noninstructional labels. |
| `source_retrieval/section_coverage.py:720` → `section_coverage_judge`; `SectionCoverageOutputV1` | **G/R:** listwise coverage; “does not cover” is valid. |
| `content/authoring/source_exercise_import.py:186` → `source_solution_match`; `SolutionMatch` | **G/R:** listwise coverage; all unrelated/other-exercise verdicts legitimately yield no match. |
| `instructional/exposure.py:72` → `worked_example_equivalence`; `EquivalenceVerdicts` | **G:** custom validator at `:308`; unrelated is valid. |
| `instructional/screen.py:172` → `exercise_discrimination`; `ExerciseScreens` | **G:** supplied `validate` runs before checkpoint. A non-discriminating exercise must remain an honest negative. |
| `source_retrieval/compare.py:644` → `source_compare`; `SourceComparison`, `SourceComparisonV2` | **!** no pre-checkpoint validator; empty contributions/points survive into a comparison with source entries but no analysis (`:660`). **I:** blank “compare” result. |
| `source_retrieval/reading_paths.py:704` → `reading_path_judge`; `ReadingPathOutputV1` | **!** omitted sections default to `core` (`:467`). **I:** every section appears required despite an empty model judgment. |
| `source_retrieval/deliverables.py:1259`, `:1440`, `:1572` → `deliverable_scope_resolver`; `ScopeResolutionV1` | **!** empty needs and unmatched lists validate to two empty lists (`:1103`). **I:** scope request produces no topics and no explanation. |
| `source_retrieval/deliverable_path.py:777` → `deliverable_path_judge`; `DeliverablePathOutputV1` | **!** omitted entries receive deterministic primary-section/order/reason fallbacks (`:597`). **I:** “chosen path” contains no model choices. |
| `source_retrieval/note_links.py:644` → `note_link_judge`; `NoteLinkOutputV1` | **G:** complete candidate verdicts checked before checkpoint (`:537`). All unrelated is valid. |
| `source_retrieval/student_data.py:589` → `retrieval_query_generator`; `GeneratedQuestionsV1` | Empty/invalid generated questions are filtered after checkpoint (`:599`, `:415`). **I !:** owner-run expansion pays but adds no searchable questions. |
| `hints/map_builder.py:946`, `:1459` → `approach_map`; `ApproachMapV1`, `LearnerRouteMergeV1` | **G/R:** `_two_rounds` validates, records rejection and reprompts (`:799`). Raw PaidCalls checkpoint precedes this feature validation. |
| `hints/writer.py:359`, `hints/service.py:460` → `hint_writer`; `HintWriterOutputV1`, `WorkbenchHintWriterOutputV1` | **G/R:** `empty_hint` and kind-specific checks; serving loop owns downgrade/re-ask (`hints/contracts.py:439`, `hints/service.py:462`). |
| `hints/outcome.py:380` → `hint_outcome`; `OutcomePlacementV1` | **G/R:** two rounds with placement validation (`:376`). No route/node is a legitimate unknown outcome (`:282`). |
| `workbench/check.py:298` → `workbench_check`; `WorkbenchCheckOutputV1` | **!** missing steps become `unchecked` (`:407`). **I:** pressing Check returns no checked steps while recording a result. |
| `workbench/compare_methods.py:496` → `workbench_check`; `CompareMethodsOutputV1` | Empty differences can be valid when methods agree; lines filtered after call (`:367`). Do not demand a disagreement. |
| `instructional/reader_digest.py:482` → `reader_digest`; `ReaderDigestNarrativeV1` | **G:** nonblank narrative and valid citations checked after call (`:244`, `:690`); raw bad checkpoint is possible before that check. |
| `adaptive_difficulty/outside.py:321` → `ad_forecast_llm`; `ItemForecastV1` | Required probability; preserve probability-domain validation. Dispatch through `sending.py:370`. |
| `adaptive_difficulty/history_forecast.py:365` → `ad_forecast_llm`; `HistoryForecastV1` | **G:** all four probabilities strictly in `(0,1)` (`:342`). Empty rationale is permitted. |
| `adaptive_difficulty/feature_audit.py:466` → `ad_feature_audit`; `FeatureAuditV1` | **!** all nullable fields can be null; status becomes `ok`, then missing dimensions are skipped (`:507`, `:517`). **I:** audit succeeds without providing requested measurements. |
| `adaptive_difficulty/relatedness.py:477` → `ad_relatedness`; `RelatednessV1` | Invalid relations filtered (`:301`); empty loadings/couplings can be a valid “none.” Do not require relatedness. |
| `figures/build.py:773` via `figures/routes.py:577` → `figure_author`; `FigureAuthorOutputV1/V2/V3` | Existing status-specific parsing, validation and repair; explicit unsupported is legitimate. Schemas: `routes.py:84`, `:95`, `:291`. |
| `figures/rich.py:692`, `:791` → `figure_rich_author`; `FigureManimOutputV1` | Existing rich-author/render attempts; empty code must consume their recovery allowance, not a nested allowance. |
| `figures/prefetch.py:436` → `figure_prefetch_judge`; `PrefetchSectionOutputV1`, `PrefetchGapOutputV1` | **G/R:** `_ask` revalidates protection before every attempt and shares `MAX_JUDGE_ATTEMPTS` (`:420`). Empty section picks are valid; a gap goal has a different contract (`:372`). |

**Other budget-owning structured callers**

| Caller → route; schema | Checkpoint / budget; current behavior |
|---|---|
| `projects/probes.py:670` → `project`; `ProbeCandidates` | D / B via `projects/ai_runtime.py:345`. **!** empty candidates produce no candidate rows; individual blank questions/keys are rejected only when present (`probes.py:422`, `:680`). **I:** changed code yields no understanding probes. |
| Same file `:742` → `project`; `ClosedBookAnswers` | D / B. **G:** exact question coverage; otherwise stage stays pending (`:758`). |
| Same file `:524` → `grading`; `ProbeGrades` | D / B. **G:** missing or duplicate grades raise `GenerationError` (`:540`). |
| `ops/family_proposals.py:463`, `content/authoring/source_exercise_import.py:875` → `pf_family_judge`; `FamilyVerdict` | D or PF C / B. Parsed verdict enters family admission; do not require a positive match. Metered `single_request` at `family_proposals.py:460`. |
| `ops/contamination/judge.py:364` → `contamination_judge`; `ContaminationJudgment`, leak/reveal operations | D / B. Negative finding is valid; metered `single_request` at `:361`. No five-fix semantic guard. |
| `diagnosis/offline_review/judge.py:221`, `:225`, `:229` → `diagnosis_judge`; `DiagnosisJudgment`, `LinkJudgment`, `PlantedCauseJudgment` | D / B through `offline_review/runner.py:850`. Results feed review metrics; negative/abstaining verdicts are not empty failures. |
| `diagnosis/offline_review/planted.py:353` → `diagnosis_generator`; `PlantedScenarioDraft` | D / B; draft reuse in `offline_review/runner.py:1728`. Validate generated scenario before caching it as usable. |
| `diagnosis/offline_review/probes.py:164`, `:168`, `:172` → `diagnosis_generator`; `ValidAlternativeDraft`, `SyntheticErrorDraft`, `ParaphraseDraft` | D / B; same offline stage checkpoints. Empty generated prose is an **I !** benchmark-quality failure, not a learner-screen failure. |
| `diagnosis/recurrence/benchmarks.py:307`, `:325`, `:743` → `diagnosis`; `MisconceptionHypothesis` | PF C or live review stage / B. **G:** blank hypothesis already fails a field validator without changing JSON schema (`:523`). The harness intentionally counts invalid output as one failed case; do not silently change that experimental policy. |

**PF role calls, all through `ops/pf_calls.py:489`**

**V:** role-to-route mapping is `ops/pf_calls.py:74`; checkpoint retrieval validates schema only (`:423`); saving is at `:534`. These are **C/B**. Semantic checks generally happen in the named generator/verifier after return. Therefore a shared contract must run before PF checkpoint save/recovery. `retry_invalid_output=False` is an existing intentional owner policy (`:407`).

| Caller | Route; schema(s); empty-output consequence |
|---|---|
| `ops/pf_generation.py:737`, `:812`, `:928`, `:985` | `pf_generator`; `SkeletonResult`, `GeneratorProgramResult`, `ProposalBatch`, `SourceAnchoredBatch`. **I !:** empty generation supplies no candidate/program; cannot count as usable generation merely because parsing succeeded. |
| `ops/pf_verify.py:94`, `:107`, `:236` | `pf_solver_panel`, `pf_reference_verifier`; `PanelSolve`, `EquivalenceResult`, `SpanSupportVerdict`. Preserve negative/unsupported verdicts; require only the response coverage/prose already demanded by the operation. |
| `ops/pf_reports.py:180` | `pf_selection_judge`; `PairwiseVerdict`. Negative/tie judgments remain valid. |
| `ops/embedding_compare.py:484`, `:527`, `:626`, `:630`, `:667` | `pf_generator`, `pf_isomorph_judge`, `pf_reference_verifier`, `grading`; `SkeletonResult`, `FreshnessVerdict`, `ValidAlternativeTraces`, `EquivalenceResult`, `BlindGradingProposal`. Empty generation can compromise the comparison; grading retains grading validators. |
| `diagnosis/grading_hardcases.py:752` | `grading`; selected grading wire model. Invalid-output-as-failed-case policy must remain explicit, not gain an unplanned retry. |
| `source_retrieval/bench.py:208`, `:245`; `source_retrieval/evaluation.py:575` | `source_query_writer`, `source_relevance_judge`, `source_query_rewrite`; `WrittenQuestions`, `SpanLabels`, `QueryRewrite`. Role mapping at `bench.py:56`; empty output affects benchmark coverage. |

**E0/E1 calls, through `experiments/contextual_embeddings/callers.py:434`**

**V:** both the direct `client.structured` branch and `execute_structured_operation` branch are **C/B**, with one ledger gate and file checkpoint identity (`:449`, `:489`, `:500`). Existing recovery reparses output but does not apply a shared semantic contract (`:529`). Routes are the explicit role pins, not `ROUTE_FOR_OPERATION` (`pins.py:418`).

| Caller | Schema |
|---|---|
| `experiments/contextual_embeddings/answers.py:127`, `:131`, `:144` | `TutorAnswer`, `AnswerScore` |
| `experiments/contextual_embeddings/bank.py:651`, `:896`, `:912`, `:1012` | `WrittenQuestions`, `LabelPass`, `SufficiencyPass`, `AdjudicatedLabels` |
| `experiments/contextual_embeddings/retrieval.py:264` | `GeneratedContexts` |
| `experiments/contextual_embeddings/e1/supplement.py:158`, `:213` | `SupplementPass`, `SupplementVerdict` |

**I:** empty generation/coverage here can silently shrink an experiment; negative scores/verdicts remain legitimate. These need operation-specific contracts before caching, but no new automatic experiment spend. The existing ambiguous-crash rule blocks an unaccounted resend (`callers.py:476`).

**The two wording hazards**

- **V:** diagnostician says “`mechanism` is optional” at `diagnosis/split/contract.py:205`; UX-41 identifies the strict-wire required-nullable ambiguity at `docs/reviews/ux41-runaway-whitespace.md:14`.
- **V:** teacher says “optionally a prediction or a check” at `teacher/doctrine/v1/99-contract.md:3`; both nullable keys are in `TeacherTurnV1` (`teacher/contracts.py:127`). UX-41 records the hazard at `docs/reviews/ux41-runaway-whitespace.md:15`.
- **I:** these are omission/schema or generation hazards, not evidence that a parsed null is invalid. Keep null legal. Fix wording only in the recovery requirement in this project; editing the first prompt would violate the byte-identical-first-request requirement.

**2. The shared step**

**I — Location and public shape.** Add `ai/structured_contracts.py`, beside `ai/execution.py`. Keep contracts out of wire models, prompt contexts and provider configuration.

```python
@dataclass(frozen=True)
class Predicate(Generic[T]):
    name: str
    holds: Callable[[T], bool]
    requirement: str               # fixed, one-line, model-safe text

Contract = tuple[Predicate[T], ...]

def checked_structured_call(
    *,
    first_prompt: str,
    contract: Contract[T],
    send: Callable[[Attempt, Callable[[T], T]], T],
    recovery: RecoveryAllowance,
    checkpoint: ModelCheckpoint[T] | None,
    failure: Callable[[ContractFailure], Exception],
) -> T: ...
```

`send` is the existing caller’s **one-attempt admission-and-send function**. The second argument is the shared validator, run inside the existing operation receipt. `RecoveryAllowance` references the caller’s existing retry slot, deadline and remaining budget; it does not contain a new independent money allowance. Its state can be restored by a durable job.

**I — Contract rules.**

1. Pure predicates examine the parsed answer and immutable, already-authorized request facts.
2. Evaluate in declared order; use the first failing requirement. This preserves UX-45’s current first-failure ordering.
3. Requirements are constants or text derived solely from permitted request facts. Never interpolate arbitrary exception text, hidden records or rejected payloads.
4. False, zero, null, “unrelated,” “unsupported,” and empty optional collections are not universally invalid.
5. Where schema validation fully expresses the operation’s obligation, explicitly declare an empty additional contract with a comment explaining the valid empty/negative case. Do not manufacture a tautological predicate.

Sources motivating these boundaries: `followup_run/authoring.py:256`, `reader/ai_contracts.py:193`, `figures/routes.py:84`, `practice_index/listwise.py:135`.

**I — Name and register the count.** Define `MAX_STRUCTURED_RECOVERIES = 1` in the new module. Register its module alias and constant in `params/parameter_registry.py`, with owner rationale: “2026-11-20 owner decision: one corrective recovery, shared by schema repair and parsed-contract re-ask; further admission remains caller-owned.” Follow the existing module registry and retry-bound registrations at `parameter_registry.py:190`, `:469`. No configuration switch.

**I — Exact correction format.** Reuse UX-45’s existing format, preserving that migration’s second prompt too:

```text
{original prompt}

The previous answer failed validation: {predicate.name}. {predicate.requirement} Write the complete answer again, satisfying all the original requirements.
```

Only the correction request receives this suffix. Do not include the rejected answer. Existing implementation: `followup_run/authoring.py:216`.

**I — Execution order.**

1. Restore recovery state and consult the original checkpoint.
2. Reparse and run the contract on a checkpoint hit.
3. If invalid, discard that exact stored value; retain the failure reason locally.
4. Send the first request unchanged when no paid answer exists.
5. Parse/normalize using today’s model parser; run the contract before saving reusable output.
6. On failure, retain the receipt, discard any reusable rejected answer, and request the caller’s remaining recovery slot.
7. If admitted, send the correction once; parse and check again.
8. Save only an accepted answer under the **original logical checkpoint key**.
9. Exhaustion, denial, cancellation or a second failure takes the existing feature failure path.

**V:** exact-value discard is essential because checkpoint slots are write-once and concurrent replacement must survive (`execution.py:257`, `:297`). `checkpointed(validate=...)` currently validates on reads, while `answer_stored` relies on its callable having checked the fresh answer (`:326`, `:314`).

**I — Receipt placement.**

- Add an optional execution-side validation hook at `transport.py:236`, after assigning `metadata["output_text"]` and before leaving `model_call`.
- A rejected parsed answer finishes the logical operation receipt as failed, with the raw answer retained and a typed contract error. Its physical provider receipt remains an honest record of the completed send.
- The correction is another ordinary operation/physical receipt under the same owner, not a child hidden beneath a new “whole recovery” wrapper.
- Annotate the correction with original request key, failed predicate and recovery ordinal. Leave successful-first receipt shape unchanged for UX-45’s preservation control.
- Receipt recovery must rerun the contract. A rejected receipt must never become a cached answer merely because its JSON parses.

**V:** only root receipts store prompt/schema/budget material, so an extra wrapper around both attempts would damage existing recovery assumptions (`execution.py:535`). PaidCalls recovers from receipts and checkpoints before sending (`practice_index/paid.py:313`, `:543`).

**I — Schema repair composition.**

Use the same recovery allowance in the plan provider’s schema-repair branch:

| First physical answer | Recovery | Outcome |
|---|---|---|
| Parses and passes | None | Return |
| Parses, fails predicate | Contract correction | Check corrected result; no provider repair afterward |
| Fails parsing/schema | Existing schema-repair prompt | Check repaired result; no further contract correction |
| Recovery also fails either check | None left | Existing failure path |

The plan repair stays tool-free and retains its validation error. Current branch: `providers/chatgpt_plan.py:271`; repair prompt: `:700`.

Do not implement this by globally entering `single_request()` around every ordinary call: that would also alter workspace/transient behavior. Instead, provider repair consumes the shared recovery credit; `single_request()` continues to prohibit hidden paid recovery where the caller owns attempts (`execution.py:105`).

**I — Budget integration.**

- **PaidCalls/PF:** correction replaces an iteration of their existing admitted loop. Estimate the **corrected** prompt, charge `calls=1,retries=1`, and reconcile actual usage. Preserve candidate/pair charging only on the first attempt. Never put a two-send helper inside one `budget.request`.
- **Request-gated owners:** teacher, router, ReviewSpend and E0 retain their physical pre-send gate. Every recovery must fit that same gate and the logical recovery credit.
- **Durable follow-up:** `jobs.py` retains ownership. Store the existing `authoring_contract_retry` event and deadline, defer, then restore shared recovery state on the next job attempt. No synchronous second call inside `author_probe`.
- **Token-budgeted synthesis:** reuse the same live cumulative budget across recovery; do not instantiate a fresh `_SynthesisBudget`. Current recreation at `source_set_synthesis.py:1849` is a migration hazard.
- **A-boundaries:** check the contract, but only re-ask if an existing enclosing authorization admits it. A timeout or `generation_limit` alone is not a spend authorization.
- Terminal contract exhaustion must bypass generic outage retries. `AIInvalidOutput` currently subclasses `AIProviderUnavailable`, which PaidCalls retries (`ai/errors.py:8`, `practice_index/paid.py:526`). Add an explicit terminal classification handled before that catch; do not permit the outer job to start a fresh contract allowance.

**I — Existing semantic loops.** Hints, figures and teacher must hand their existing recovery opportunity to this function. Their safety/render/domain checks stay local; they must not wrap the shared step in another retry for the same failure. Teacher’s current three-refusal close policy cannot remain a third attempt for a contract already exhausted after two sends; use its existing `teacher_contract_failure` close path for exhaustion (`teacher/service.py:1260`). This is a later policy adoption, not part of a five-fix preservation migration.

**I — Background/deadline behavior.** Carry one absolute logical deadline across both calls. The plan provider must use the minimum of this deadline and its existing request/background ceiling; retain the existing idle timeout and whitespace guard. Merely passing a reduced `timeout_seconds` is insufficient: background `complete()` currently selects its own ceiling (`chatgpt_plan.py:245`). Do not reset that ceiling on re-ask. Keep nested generation ceilings as minima (`execution.py:450`).

**I — Other providers.** Apply the same postparse check and recovery credit to OpenAI-compatible/OpenRouter repair (`providers/openai_chat.py:424`). E0’s direct Messages path must use the same checker before its checkpoint. Preserve isolation, workspace and images; never switch provider automatically. Legacy adapters must demonstrate that the correction reaches the model through `complete_legacy`; otherwise fail through their existing unavailable path rather than pretending an unchanged legacy context is a correction (`transport.py:249`).

**I — Terminal failure mapping.** Preserve the caller’s existing category and learner wording:

| Family | Existing destination |
|---|---|
| Follow-up | `fail_workflow`, `generation_failed`, deferred need (`followup_run/jobs.py:483`) |
| Synthesis | `StudyMapError`/existing failed-build handling; UX-43 exception discussed below (`source_set_synthesis.py:1425`) |
| Reader preset/check | `ReaderRequestError` / `ReaderQuickCheckError` (`reader_requests.py:627`, `reader_quick_check.py:469`) |
| Tutor/teach-back | Existing provider-unavailable handling; do not append an empty successful turn (`tutor/teach_back.py:388`) |
| Teacher | `teacher_contract_failure` or existing budget/provider failure (`teacher/service.py:1251`) |
| Paid retrieval/hints/figures | Existing unavailable/failed/capped feature outcome (`source_retrieval/compare.py:650`, `hints/outcome.py:399`) |
| Projects | `GenerationError`; stage remains pending (`projects/probes.py:758`) |
| Router | Failed component and existing fallback (`daily_plan/router_runtime.py:753`) |
| Owner experiments | Existing failed-case/provider-failure classification; no invented successful empty result (`experiments/contextual_embeddings/callers.py:507`) |

**3. Identity and persisted meaning**

**V — Identity surfaces affected by a correction.**

- `request_key`: purpose, prompt, schema, model settings and explicit extras (`execution.py:233`).
- Authoring, legacy-ingest windows, synthesis passes/shards, inventories, graph structuring, diagnostic-fire trials and epigraph checkpoints (`proposals.py:119`, `source_ingestion.py:517`, `source_set_synthesis.py:1853`, `source_unit_inventory.py:818`, `diagnostic_gate.py:74`, `vault_epigraphs.py:75`).
- PaidCalls checkpoint and receipt recovery identity (`practice_index/paid.py:295`, `:313`).
- PF input/checkpoint hashes (`ops/pf_calls.py:421`).
- E0 file checkpoints and settled-output recovery (`experiments/contextual_embeddings/callers.py:449`, `:529`).
- Domain judgment/content hashes, including paths and feature audits (`source_retrieval/deliverable_path.py:791`, `adaptive_difficulty/feature_audit.py:524`).

**I — Keep existing pins unmoved.**

- Do not alter first prompt builders, schema definitions, field order, defaults, task/context dataclasses, model settings, output allowance, purpose, images or isolation.
- Do not add contract/version/attempt fields to any `asdict`/`model_dump` input used by existing keys.
- Original logical keys remain unchanged. The correction’s actual prompt/receipt hash necessarily differs; link it to the original key through recovery provenance, not by lying about its prompt.
- Accepted corrected answers occupy the original reusable slot. On retry, validate that slot and reuse it without paying.
- Recover a corrected receipt only when its original-key linkage, deterministic correction prompt, schema/settings and contract all match.
- Preserve successful-first row bytes; add provenance only on the recovery path.
- Do not regenerate identity goldens to make this change pass.

**V:** the pin suite covers structured prompts and indirect serialized identities, not merely schema names (`tests/test_identity_pins.py:5`, `:258`; `tests/identity_pins_helpers.py:1369`, `:1719`). The fake does not independently enforce the real transport contract (`tests/structured_ai.py:191`).

**I — Algorithm tags.**

- Shared infrastructure, exact validator extraction, receipt linkage and the behavior-preserving five-fix steps need **no algorithm tag**: they do not reinterpret evidence, change scoring or alter admission rules.
- Output-only completeness repairs—blank tutor prose, missing generated question, missing display-path coverage—normally need no algorithm tag if terminal fallback and persisted evidence semantics remain unchanged.
- Do **not** automatically classify every new predicate as infrastructure. Rejecting previously accepted misconception identities, changing diagnostic-trial evidence, or changing feature-audit admissibility can alter persisted meaning. Those steps require a playbook decision and, where meaning changes, a named immediate-successor constant in `algorithm_versions.py`, `UPGRADES` row, and `EXPECTED_ACTIVATIONS` row.
- A tag/default change can legitimately move identity pins. Consequently “all existing pins unmoved” and “silently include a new semantic algorithm” are incompatible. Keep those semantic policy changes outside the identity-preserving migration.

Authority: `docs/algorithm-change-playbook.md:3`, `:13`, `:23`. No raw receipt or judgment rewrite.

**4. Migrating the five local fixes**

| Fix | Disposition and equality requirement |
|---|---|
| **UX-40 — review-route default** | **I: stays local.** It is a prompt correction, not proof that every `review_required` answer is invalid. Preserve legitimate held-for-review rows. A contract may enforce an existing commissioned-output obligation, but must not re-ask merely to obtain `auto_apply`. **V:** `docs/reviews/ux40-section-questions-apply.md:69`, `content/proposals/proposals.py:452`; ledger `docs/reviews/refactor-bug-ledger.md:395`. |
| **UX-41 — integration key/runaway whitespace** | **I: stays local.** Preserve the corrected first prompt at this tip and the stream guard. Parsed `integration=null` is expected; required-key omission is schema repair; whitespace never reaches a parsed predicate. **V:** `synthesis/ai_contracts.py:795`, review `ux41-runaway-whitespace.md:98`, ledger `refactor-bug-ledger.md:344`. |
| **UX-42 — anonymous create IDs** | **I: stays local.** Deterministic normalization before target validation is cheaper and preserves behavior. Replacing it with a re-ask would change generated IDs, spend and acceptance. Keep named IDs and collision reservations unchanged. **V:** `content/proposals/ai_contracts.py:798`, `content/proposals/create_ids.py:44`; ledger `refactor-bug-ledger.md:343`. |
| **UX-43 — no topic** | **I: extract the predicate, retain the aggregate controller in the preservation step.** Existing obligation is `not bootstrap_owes_a_topic(...) or holds_a_topic(merged_candidate)`. Do not apply it independently to every shard. **V:** it repeats the same request, shares the outer two-pass loop with rejected matches, and accepts a second empty aggregate (`source_set_synthesis.py:1377`, `:1384`, `:1421`). Therefore moving it directly to “corrected second request, reject second failure” is **not behavior-equivalent**. That policy change must be a separate step. Ledger `refactor-bug-ledger.md:342`. |
| **UX-45 — empty follow-up question** | **I: shrink to declarations plus existing durable-job adapter.** Preserve all six names/requirements, exact correction suffix, order, deadline, two-attempt workflow cap and terminal exclusions. Requirements remain feature-owned; retry mechanics move to the shared module. **V:** `authoring.py:42`, `:216`, `:256`; `jobs.py:464`; ledger `refactor-bug-ledger.md:341`. |

**I — UX-45 extraction detail.** Preserve the interleaved terminal checks: `prompt_equals_key` occurs before criteria validation, and `predictions_do_not_discriminate` before manipulation validation. A naïve “evaluate all six retryable predicates first” changes behavior. Retain the existing ordered validation pipeline, adapting only its retryable failures to named shared predicates (`followup_run/authoring.py:260`, `:279`). Protection failures must never become correction messages.

**5. Landable steps, tests first and proof**

All tests below are **proposed**, not executed. “Medium” means ordinary implementation tier; “High” means the stronger reasoning tier for accounting, concurrency or persisted meaning.

Each adoption must prove: valid-first request/identity unchanged; bad→good uses one admitted recovery; bad→bad cannot trigger a third send; rejected checkpoint/receipt cannot resurrect; accepted recovery survives restart; exhausted budget/deadline/cancellation sends nothing further.

| Step | Size / tier | Tests first; landable proof |
|---|---|---|
| **0. Shared module, no caller enabled** | M / High | New pure-contract/state-machine tests; checkpoint exact-value discard/race; receipt recovery; ordered failure; shared schema/semantic credit; no ambient authorization; resumed spent credit. Add inert optional hooks to transport/providers. Existing pins and successful transport behavior unchanged. Extend `test_model_work_checkpoints.py`, `test_chatgpt_plan_provider.py`, `test_practice_index_paid.py`; boundaries at `execution.py:257`, `transport.py:235`. |
| **1. UX-40 preservation** | S / Medium | Tests for valid auto-apply, legitimate review hold, no rows, invalid rows. Preserve current prompt bytes and review policy. No new retry on review status. Source: `proposals.py:452`, review `ux40-section-questions-apply.md:97`. |
| **2. UX-41 preservation** | S / Medium | Existing runaway tests plus nullable integration control and missing-key/schema-repair control. Assert semantic checker is never invoked on a cut stream. Keep first prompts unchanged. Source: review `ux41-runaway-whitespace.md:98`. |
| **3. UX-42 preservation** | S / Medium | Anonymous IDs, named IDs, collision reservations, non-mintable types, fresh/checkpoint round trip. Assert zero corrective calls for normalizable IDs. Source: `create_ids.py:44`. |
| **4. UX-43 predicate extraction only** | S / Medium | Preserve two identical requests, second-empty acceptance, narrow-adjunct/mapped-subject/append controls, rejected-match interaction and shard discard. `test_empty_first_build.py`; source `source_set_synthesis.py:1377`. No shared stricter terminal policy yet. |
| **5. UX-45 adoption** | M / High | Port `test_followup_authoring_retry.py` unchanged first; add crash between rejection/event/next attempt, already-used retry, schema-repair credit interaction. Preserve first-success full rows and second-prompt bytes. Source `jobs.py:435`. |
| **6. Blank live dialogue family**: tutor, teach-back question, teacher whitespace | M / High | Teach-back must not advance on blank; tutor final reply must contain displayed content, while tool-only intermediate response remains allowed; teacher whitespace-only turn rejected. Preserve existing error/close wording. Retire duplicate semantic retry for the same teacher turn. Sources `teach_back.py:422`, `tutor_qa.py:1326`, `teacher/service.py:1625`. |
| **7. First-build family**: inventory/bootstrap/legacy ingest | L / High | First a bounded multi-shard fixture demonstrating aggregate obligation and budget reuse. Then empty→topic, twice-empty, span-request-only first pass, adjunct/mapped subject, real per-pass receipt counts and no budget reset. **Requires the bounded UX-43 decision in section 7 before strict adoption.** Sources `source_set_synthesis.py:1831`, `:1849`, `source_unit_inventory.py:450`. |
| **8. Generated question/content family**: exercises, reader checks/presets, probe dialogue/surfaces, teach-back authoring, prerequisite drafts | M / Medium | Extract current nonblank/coverage guards before save. Add blank prerequisite-title/statement cases. Preserve `next_step`’s intentionally empty authored key and existing no-question fallback. Sources `reader/ai_contracts.py:193`, `exercise_authoring.py:648`, `text_gaps/actions.py:278`. |
| **9. Misconception identity family** | M / High | `"same"` must name a supplied candidate; `"new"` may omit ID. Test current fallback and downstream registry consequences before choosing a tag. Do not bundle this semantic change with migration. Source `diagnosis/misconceptions.py:186`. |
| **10. Diagnostic evidence family** | M / High | Requested planted/clean trials must be represented; preserve legitimate non-firing trials and terminal unavailable behavior. Test family-trial alphabet filtering separately. Decide admissibility/version before changing “trials ran.” Sources `diagnostic_gate.py:378`, `probe_instance_generation.py:1506`. |
| **11. Reading/scope/path family** | M / Medium | Exact requested section/topic coverage; preserve explicit “not addressed,” unmatched phrases, no eligible primary section and deterministic failure fallback. Verify bad raw answer is not saved before downstream fallback. Sources `reading_paths.py:467`, `deliverables.py:1103`, `deliverable_path.py:597`. |
| **12. Compare/workbench family** | M / Medium | Nonempty requested comparison coverage; per-requested-step workbench response; allow “not addressed,” “unchecked,” same method and no differences when legitimate. Preserve quote/leak/symbolic checks after contract. Sources `compare.py:660`, `workbench/check.py:338`, `compare_methods.py:367`. |
| **13. Project candidate family** | M / Medium | Nonempty requested candidate batch; exact closed-book/grade coverage moved before reusable stage completion. Verify no extra probe/candidate charges on recovery. Sources `projects/probes.py:680`, `:758`, `projects/ai_runtime.py:375`. |
| **14. Curriculum authoring family** | S / Medium | Nonempty requested rung classifications/depth candidates; preserve per-item deterministic admission and honest rejection. No auto-admission because the contract passes. Sources `rung_backfill.py:120`, `depth_edge_authoring.py:182`. |
| **15. Feature-audit and summary family** | M / High | Requested audit dimensions present, nonempty dialogue summary when summarization is owed; preserve unrequested nullable dimensions and legitimate empty individual summary lists. Audit admissibility gets a separate version decision. Sources `feature_audit.py:517`, `router_teach_back.py:191`. |
| **16. Existing paid guarded families**: listwise, rewrite, dossier, digest, forecasts | M / Medium | Reuse existing validators as predicates; explicit negative/no-pick controls; validate recovered receipts and checkpoints; ensure existing PaidCalls loop owns the only correction. Sources `paid.py:513`, `listwise.py:135`. |
| **17. Existing hint/figure recovery families** | L / High | Land separately by map, writer, outcome, figure author, rich author and prefetch. For each, prove total attempts do not multiply, protection is reread, and unsupported/unknown remains valid. Sources `map_builder.py:799`, `hints/service.py:462`, `figures/prefetch.py:420`. |
| **18. Remaining grading/diagnosis/router guards** | M / High | Move only existing coverage/validity checks; blind payload equality and no extra forbidden context; no new criterion/score semantics. Include router component fallback and per-sample grading accounting. Sources `grading.py:864`, `split/validation.py:610`, `router/requests.py:474`. |
| **19. Optional no-op families**: graph, append, epigraph, promotion, relatedness, negative verdicts | S / Medium | Explicit empty-valid controls and declarations; epigraph discard remains best effort. No forced content or positive judgment. Sources `synthesis/ai_contracts.py:579`, `vault_epigraphs.py:328`, `relatedness.py:301`. |
| **20. Owner-run PF/retrieval generation** | M / High | Coverage/nonblank generation before checkpoint; preserve failed-case policies and caps; retry cannot improve an experiment by silently spending more. Sources `pf_calls.py:407`, `source_retrieval/student_data.py:589`. |
| **21. Offline-review harness** | M / Medium | Persisted-draft recovery plus negative-verdict controls; rejected draft cannot survive as usable stage checkpoint. Source `offline_review/runner.py:1728`. |
| **22. E0/E1 and diagnostic commands** | M / High | Exercise both direct Messages and common transport branches, ledger admission, corrected-receipt recovery, ambiguous-crash blocking, zero-retry classifier command. Sources `contextual_embeddings/callers.py:476`, `cli/field_classification.py:172`. |

**I — Completion proof for the implementer.** Add a static coverage test enumerating the structured entry points and dynamic schema selectors represented in section 1. Every production call must explicitly declare its contract or an explained schema-sufficient/empty-valid contract. This catches new unregistered callers without changing request identities. Follow the repository’s existing AST-based coverage approach (`tests/test_identity_pins.py:258`).

**6. What a live-route walk must check after landing**

These are **I: required observations**, not claims established by a fake:

1. **Valid-first preservation:** one real successful request on the plan route; unchanged prompt/schema/settings hashes, one operation outcome, unchanged learner result.
2. **Parsed-empty recovery:** capture one actual schema-valid empty/defaulted response; first answer retained only as a failed receipt, correction contains exactly the safe requirement, second request separately admitted and receipted, accepted answer reused after job restart.
3. **Double failure:** two bad answers produce the existing failed/unavailable/no-topic outcome; draining the worker again produces no third corrective call.
4. **Budget/deadline:** recovery uses remaining caller funds/tokens/time. A depleted envelope refuses before send. Background work does not receive a fresh twenty-minute ceiling.
5. **Repair interaction:** malformed first output→schema repair→contract failure stops; contract failure→malformed correction stops. Observe physical requests, not merely logical call count.
6. **Learner flow:** finish a section before its build completes, then verify topics lead to questions; trigger a follow-up after partial correctness and verify either a usable question or the existing failure path, with no exposed retry machinery.
7. **Blindness:** compare actual first/correction payloads for a blind grade and follow-up author. No answer key, prior diagnosis, protected item or hidden history appears newly in the correction.
8. **Non-plan route:** repeat one empty→valid case on an already-authorized non-plan transport; same contract behavior, its own real usage receipts, no provider fallback.
9. **Runaway stream:** confirm the preparse whitespace/idle/ceiling guard still terminates and does not enter semantic recovery.

Why these observations are necessary is **V** in the five live-route records and ledger rows, especially `docs/reviews/refactor-bug-ledger.md:341`, `:342`, `:344`. Unit fakes cannot establish server streaming, cancellation or physical billing behavior (`tests/structured_ai.py:191`).

**7. What reading could not settle**

| Bounded question/test | Why it remains open |
|---|---|
| **Owner question — UX-43’s recovery unit:** should one recovery mean rerunning the aggregate synthesis, potentially several physical shard calls, or retrying one specified structured request? Recommend retaining aggregate validation, but require an explicit aggregate recovery allocation rather than pretending it is one call. | **V:** current obligation is aggregate; `_run_synthesis` includes multiple passes/shards (`source_set_synthesis.py:1831`). Per-shard topic requirements would change valid behavior. |
| **Owner question — UX-43 terminal behavior:** approve a separate change from “second empty is kept and shown as no topics” to “second empty is rejected,” and select the existing failure presentation to preserve. | **V:** current second-answer acceptance is explicit (`source_set_synthesis.py:1384`). The requested strict policy cannot be described as an equal-behavior migration. |
| **Bounded admission test:** for each A-boundary, invoke its real service adapter with a recording gate and determine whether a second request has an existing authorization. If not, stop after rejection until an envelope is supplied. | **V:** grading admission is optional (`attempts/grading_admission.py:1`); token ceilings do not themselves admit spend (`execution.py:450`). |
| **Owner question — evidence-changing predicates:** approve/version `"same"` without an ID, empty diagnostic-trial evidence, and omitted requested audit dimensions as changed admissibility, rather than hiding them in infrastructure. | **V:** current behavior persists/trusts these cases (`misconceptions.py:186`, `diagnostic_gate.py:395`, `feature_audit.py:507`); playbook applies at `docs/algorithm-change-playbook.md:3`. |
| **Bounded contract fixtures:** one substantive teaching inventory, one front-matter/noninstructional inventory, one unmatched scope request and one tool-only tutor turn. Establish the precise legitimate-empty cases before adopting those predicates. | **V:** schemas permit emptiness, and downstream behavior differs by context (`synthesis/ai_contracts.py:551`, `deliverables.py:784`, `tutor/ai_contracts.py:201`). Blanket nonempty checks are insufficient. |
| **Bounded crash test:** kill between rejected receipt, recovery reservation, corrected response and checkpoint save. Verify no rejected reuse, no duplicate recovery, and successful correction recovery under the original key. | **V:** existing receipt/checkpoint recovery paths differ (`paid.py:313`, `contextual_embeddings/callers.py:476`, `followup_run/jobs.py:435`). |
| **Bounded legacy-provider test:** inspect the actual adapter’s received request/context on correction; require a changed model-visible prompt while retaining first-request identity. | **V:** `complete_legacy` gets both a request and legacy context, but the common dispatcher cannot establish how the adapter uses them (`transport.py:255`). |
| **Bounded live stream test:** verify the shared absolute deadline interrupts the actual background socket and charges both physical attempts. | **V:** background deadline selection occurs inside the plan provider (`chatgpt_plan.py:245`); source reading and structured fakes cannot prove runtime cancellation. |