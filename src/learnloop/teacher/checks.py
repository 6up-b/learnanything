"""Lesson checks (spec_teacher_v1 §12, §12.1, §12.2): minted, held, graded blind, entered at a learned mass.

* **Minted held items.** A check the teacher poses becomes a practice item
  (``origin = codex_proposal``, ``mechanism = teacher_lesson_v1``, the lesson and
  node ids, span ``source_refs`` for its anchors), its committed solution the
  expected answer and its criteria (named by fact) the rubric. It is held from
  every routine selection outside its lesson (``vault.lifecycle``'s lesson hold).
* **Graded blind.** The learner's answer (never their "your thinking" note, never
  the lesson, the teacher's reasoning or their history) goes to the blind grader
  (``attempts.grading.request_vault_grading_proposal``) against the committed
  solution and rubric. The teacher never grades.
* **Recorded** as one ``reconstruction_after_walkthrough`` attempt (assisted: it
  never certifies and never answers a Check once; not primed: no double discount)
  through the shared attempt step, and one ``lesson_checks`` row with the mass it
  enters mastery at and every weight input (§8.3 ``weight_inputs``).
* **The mass** (:func:`check_mass`): §12.1's learned mass as of the check (the
  posterior mean of σ(η)), the pool-implied mass when the teacher already
  forecast this node's retention (§12.2).
* **Withdrawn** (:func:`withdraw_check`): help during an open check that gave the
  solution away (overlap at the auto-prime threshold) ends the check with no
  attempt: an answer after the solution was shown is not the learner's effort.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from learnloop.ai.execution import content_key
from learnloop.algorithm_versions import LESSON_WEIGHT_CURVE_VERSIONS
from learnloop.clock import Clock, utc_now_iso
from learnloop.ids import new_ulid
from learnloop.learner import lesson_weight as LW
from learnloop.teacher.brief import SourceBook, lo_prediction
from learnloop.teacher.contracts import CheckV1

#: The mechanism a minted check item carries (``vault.lifecycle`` holds it to its lesson).
LESSON_MECHANISM = "teacher_lesson_v1"
CHECK_ATTEMPT_TYPE = "reconstruction_after_walkthrough"
ENTRY_SURFACE = "lesson"
EVIDENCE_ORIGIN = "lesson_check"


class CheckError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def check_item_id(lesson_id: str, check_ref: str) -> str:
    return f"pi_lesson_{content_key(['teacher_lesson_check', lesson_id, check_ref])[:24]}"


def render_prompt(check: CheckV1) -> str:
    """The item's prompt: the question, and its options for a choices check."""

    if check.form == "choices" and check.choices:
        options = "\n".join(f"{chr(ord('A') + index)}. {choice}" for index, choice in enumerate(check.choices))
        return f"{check.question}\n\n{options}"
    return check.question


def mint_check_item(root: Path, *, lesson_id: str, check_ref: str, check: CheckV1, learning_object_id: str,
                    book: SourceBook, clock: Clock | None = None, loaded_vault: Any = None) -> Any:
    """Write the check's held item (vault YAML) and return it as written. ``loaded_vault``: the caller's vault, which
    already knows the item's learning object, so the writer resolves it there instead of loading the whole vault."""

    from learnloop.ingest.locators import BLOCK_SPAN_V1, format_block_span
    from learnloop.vault.writer import upsert_practice_item

    item_id = check_item_id(lesson_id, check_ref)
    source_refs = []
    for alias in check.anchors:
        passage = book.passages.get(alias)
        if passage is None:
            continue
        source_refs.append({"ref_type": "canonical_source", "ref_id": str(passage["extraction_id"]),
                            "locator": format_block_span(str(passage["extraction_id"]), str(passage["span_id"])),
                            "locator_scheme": BLOCK_SPAN_V1})
    now = utc_now_iso(clock)
    payload: dict[str, Any] = {
        "id": item_id,
        "learning_object_id": learning_object_id,
        "practice_mode": "short_answer",
        "attempt_types_allowed": [CHECK_ATTEMPT_TYPE],
        "evidence_facets": [],
        "prompt": render_prompt(check),
        "expected_answer": check.committed_solution,
        "hints": [],
        "grading_rubric": {
            "max_points": sum(criterion.points for criterion in check.rubric),
            "criteria": [{"id": criterion.id, "points": criterion.points, "description": criterion.fact}
                         for criterion in check.rubric],
        },
        "provenance": {"origin": "codex_proposal", "mechanism": LESSON_MECHANISM, "lesson_id": lesson_id,
                       "node_id": check.node, "check_ref": check_ref, "anchored": bool(source_refs),
                       "source_refs": source_refs},
        "created_at": now,
        "updated_at": now,
    }
    from learnloop.vault.loader import load_practice_item_file

    path = upsert_practice_item(root, payload, clock=clock, loaded_vault=loaded_vault)
    written = load_practice_item_file(path, loaded_vault, issues=[]) if loaded_vault is not None else None
    if written is None:
        from learnloop.vault.models import PracticeItem

        written = PracticeItem.model_validate(payload)
    return written


def lesson_item(item: Any) -> bool:
    extra: dict[str, Any] = getattr(getattr(item, "provenance", None), "model_extra", None) or {}
    return extra.get("mechanism") == LESSON_MECHANISM


# --- the mass ---------------------------------------------------------------------


#: :func:`cold_reference`'s default: the node closes now, so its vault-or-generated draw is taken (TE6).
DRAW_AT_LANDING = object()


def cold_reference(vault: Any, repository: Any, learning_object_id: str, *, lesson_id: str,
                   exclude: Sequence[str], lesson_item_ids: Sequence[str], node_id: str | None = None,
                   prior_nodes: Sequence[Mapping[str, Any]] = (), draw: Any = DRAW_AT_LANDING,
                   fixed: Mapping[str, str | None] | None = None) -> dict[str, Any]:
    """The committed cold item a node's retention forecast is about, as of now (§12.2; review F5): the
    item the delayed retention check would commit (``teacher.delayed``'s candidate rule and picker,
    excluding the lesson's own and shown items and their lineage), its IRT parameters (the LO's when no
    item fits), and the horizon the check would be dated at (``delayed.due_days``).

    ``prior_nodes``: the nodes landed before this one, in landing order (``{"id", "lo_id"}``). From the outcome fixes'
    tag (FR3-15) the item is the one the commitment's allocation (``delayed.retention_picks``) gives this node after
    them, and the reference carries its pick receipt (the logged propensity); below it the node's pick alone.

    ``draw`` (TE6): at the node's landing (the default) its draw is taken; read later (an inline check answered after
    it landed), the draw its landing committed, or None for a node landed below the tag, whose reference stays its
    predecessor's allocation (a draw taken now would read an allocation its forecast never had).

    ``fixed`` (TE8a): the nodes a partial receipt committed, with the vault item each holds
    (``delayed.retention_picks``): the allocation keeps them, as the next commitment will."""

    from learnloop.algorithm_versions import delayed_generated_on, retention_forecast_shares_allocation
    from learnloop.learner.mastery import resolve_item_irt_params
    from learnloop.learner_protection import withheld_items
    from learnloop.teacher import delayed as D

    shown = [vault.practice_items[i] for i in exclude if i in vault.practice_items]
    lineage: set[str] = set().union(*(D.lineage(i) for i in shown)) if shown else set()
    withheld = withheld_items(vault, repository)
    attempted, revealed = D._attempted(repository), D._revealed(repository, lesson_id)
    # TE8a: the items unanswered lesson checks are committed on are no candidates (by id; empty below the tag).
    exclude = [*exclude, *sorted(D.reserved_check_items(vault, repository) - set(exclude))]
    pick: dict[str, Any] | None = None
    if retention_forecast_shares_allocation(vault.config.algorithms.algorithm_version):
        nodes = [*(node for node in prior_nodes if node.get("lo_id") == learning_object_id and node.get("id") != node_id),
                 {"id": node_id, "lo_id": learning_object_id}]
        picks = D.retention_picks(vault, repository, lesson_id=lesson_id, nodes=nodes, exclude=exclude,
                                  withheld=withheld, attempted=attempted, revealed=revealed, excluded_lineage=lineage,
                                  fixed=fixed)
        # Every node here is on this LO, so the last pick is this node's (none when the LO is not in the vault).
        found, pick = (picks[-1][2], picks[-1][3]) if picks else (None, None)
    else:
        found = D.pick(vault, repository, D.candidates(
            vault, repository, learning_object_id, exclude=exclude, withheld=withheld, attempted=attempted,
            revealed=revealed, excluded_lineage=lineage),
            seed_key=D.retention_seed_key(lesson_id, learning_object_id, D.node_seed(vault, node_id)))
    taken = None
    if node_id is not None and delayed_generated_on(vault.config.algorithms.algorithm_version):
        # TE6: the node's check is the vault item or a generated question by the logged draw; a generated one is
        # unknown until written, so the reference is the LO's own item parameters (an uncalibrated single use).
        from learnloop.teacher.delayed_draw import GENERATED, source_draw

        taken = (source_draw(lesson_id, str(node_id), vault_item_id=found.id if found is not None else None)
                 if draw is DRAW_AT_LANDING else (dict(draw) if draw else None))
        if taken is not None and taken["source"] == GENERATED:
            found, pick = None, None
    draw = taken
    a, b = resolve_item_irt_params(found, vault.learning_objects.get(learning_object_id), vault.config.mastery,
                                   algorithm_version=vault.config.algorithms.algorithm_version)
    days, basis = D.due_days(vault, repository, purpose="retention", lesson_item_ids=list(lesson_item_ids))
    return {"item_id": found.id if found is not None else None, "a": float(a), "b": float(b),
            "days": float(days), "dated_by": basis, **({"pick": pick} if pick is not None and found is not None else {}),
            **({"draw": draw} if draw is not None else {})}


def check_mass(vault: Any, repository: Any, *, learning_object_id: str, tap: int | None, hedge: str | None,
               correctness: float, item: Any, as_of: str, p_teacher_retained: float | None,
               family: str, reference: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The mass this check enters mastery at, with every input (``weight_inputs``). ``reference``: the
    committed cold item and horizon of the node's retention forecast (:func:`cold_reference`): the
    pool's ``p_A`` and its inversion are both computed for it, never for the check's own item."""

    from learnloop.attempts.evidence import attempt_evidence_mass
    from learnloop.learner.mastery import resolve_item_irt_params

    fixed = float(attempt_evidence_mass(CHECK_ATTEMPT_TYPE, vault.config.evidence))
    frozen = vault.config.algorithms.algorithm_version in LESSON_WEIGHT_CURVE_VERSIONS
    state = LW.replay_state(vault, repository, as_of=as_of)
    z_c, z_source = LW.confidence_term(state, tap, hedge)
    prediction = lo_prediction(vault, repository, learning_object_id)
    band = tuple(getattr(vault.config.adaptive_difficulty, "practice_band", (0.70, 0.80)))
    z_p = LW.prediction_term(prediction.get("p"), band)
    learned = state.learned_mass(learning_object_id, z_c, z_p)
    learning_object = vault.learning_objects.get(learning_object_id)
    a, b = resolve_item_irt_params(item, learning_object, vault.config.mastery,
                                   algorithm_version=vault.config.algorithms.algorithm_version)
    state_row = repository.mastery_state(learning_object_id)
    if state_row is not None:
        mu, var, last = float(state_row.logit_mean), float(state_row.logit_variance), state_row.last_evidence_at
    else:
        from learnloop.learner.mastery import initial_mastery_state_for_learning_object

        cold = initial_mastery_state_for_learning_object(vault, repository, learning_object_id, as_of)
        mu, var, last = float(cold.logit_mean), float(cold.logit_variance), cold.last_evidence_at
    sensitivity = LW.CheckSensitivity(mu=mu, variance=var, last_evidence_at=last, item_a=float(a), item_b=float(b),
                                      correctness=float(correctness), observed_at=as_of)
    pool: dict[str, Any] | None = None
    if p_teacher_retained is not None:
        lam = state.pool_lambda(family)
        ref = dict(reference or {})
        ref_a, ref_b = float(ref.get("a", a)), float(ref.get("b", b))
        days = float(ref.get("days") or 0.0)
        drift = float(getattr(vault.config.mastery, "sigma2_drift", 0.0))
        mu_l, var_l = LW.posterior_after(sensitivity, learned, vault.config.mastery, frozen=frozen)
        p_a = LW.predicted_success(mu_l, var_l, a=ref_a, b=ref_b, drift=drift, days=days)
        target = lam * float(p_teacher_retained) + (1.0 - lam) * p_a
        implied = learned if lam <= 0.0 else LW.pool_implied_mass(sensitivity, target, vault.config.mastery,
                                                                  a=ref_a, b=ref_b, days=days, frozen=frozen)
        rule = LW.RULE_POOL
        pool = {"family": family, "lambda": lam, "p_b": float(p_teacher_retained), "p_a": p_a, "target": target,
                "reference": ref}
        # A flat response identifies no mass: the learned one stands, and the record says the pool supplied none.
        applied = learned if implied is None else implied
        if implied is None:
            pool["implied"] = "flat_response"
    else:
        rule, applied = LW.RULE_LEARNED, learned
    return {
        "rule": rule, "mass_learned": learned, "mass_applied": float(applied), "fixed_mass": fixed,
        "z_c": z_c, "z_c_source": z_source, "z_p": z_p, "band": list(band),
        "predicted_success": prediction.get("p"), "predicted_source": prediction.get("source"),
        "adaptive_difficulty": None, "sensitivity": sensitivity.as_dict(), "pool": pool,
        "tau_weights": [float(w) for w in state.tau_weights()], "priors_version": LW.PRIORS_VERSION,
        "tap": tap, "hedge": hedge,
    }


# --- grading ---------------------------------------------------------------------


def _validated(proposal: Any, *, attempt_id: str, item: Any, vault: Any, answer: str) -> Any:
    from learnloop.attempts.attempts import AttemptValidationError
    from learnloop.attempts.grading import GradingValidationError, validate_codex_grading_proposal

    try:
        return validate_codex_grading_proposal(proposal, attempt_id=attempt_id, item=item, vault=vault,
                                               learner_answer_md=answer)
    except GradingValidationError as exc:
        raise AttemptValidationError(str(exc)) from exc


#: The checkpoint purpose of a lesson answer's grader proposal.
GRADE_CHECKPOINT_PURPOSE = "lesson_answer_grade"


def grade_checkpoint_key(attempt_id: str, item_id: str, answer: str) -> str:
    return f"{GRADE_CHECKPOINT_PURPOSE}:{attempt_id}:{content_key({'item': str(item_id), 'answer': answer})}"


def grade_capture(vault: Any, repository: Any, client: Any, *, recovery: Any, context: Any, run_id: str,
                  legacy_key: str, revisions: Mapping[str, Any]) -> Any:
    """The capture of one lesson grade (lesson steps spec §8.1): at the capture tag the paid-result row
    (``lesson_check:<attempt>``, the complete request's hash, binding ``run_id``) in state ``retained``; below it the
    grade under the answer's identity, as it was kept. Retried while busy within the grader's own request allowance."""

    from learnloop.attempts import grading_support, paid_results
    from learnloop.attempts.grading import vault_request_context
    from learnloop.db.stores.model_calls import PaidCapture, capture_window

    request = None if recovery is None else grading_support.grading_request(
        vault_request_context(context), sample_count=1, client=client, revisions=revisions)

    def envelope(proposal: Any) -> tuple[str, str, dict[str, Any]]:
        result = {"proposal": proposal.model_dump(mode="json")}
        if recovery is None:
            return legacy_key, GRADE_CHECKPOINT_PURPOSE, {**result, "run_id": run_id}
        row = paid_results.retained_row(recovery, request=request, binding={"run_id": run_id}, result=result)
        return row.key, paid_results.PURPOSE, row.stored

    profile = getattr(client, "profile", None)
    seconds = getattr(profile, "timeout_seconds", None) or vault.config.ai.timeout_seconds
    return PaidCapture(repository.sqlite_path, envelope=envelope, window_s=capture_window(seconds))


def _refused_grade(repository: Any, paid: Any, key: str, saved: Mapping[str, Any] | None, *, reason: str) -> None:
    """The door's validation refused a kept grade: never restored again (a paid row ``rejected``; one kept under the
    answer's identity dropped, by its exact stored value)."""

    from learnloop.attempts import paid_results

    paid_results.reject(repository, paid, reason=reason)
    if saved is not None:
        repository.discard_model_checkpoint(key, result=saved["result"])


def grade_answer(vault: Any, repository: Any, client: Any, *, item: Any, attempt_id: str, answer: str,
                 runtime: Any = None, clock: Clock | None = None) -> tuple[Any, str]:
    """The blind grader's validated grade of ``answer`` (the answer only), as a ResolvedGrade, and its run id."""

    from learnloop.ai.runs import finish_agent_run
    from learnloop.attempts.attempts import GradeAttribution, ResolvedGrade, agent_run_provider_fields
    from learnloop.attempts.grading import (
        build_grading_context,
        request_vault_grading_proposal,
        vault_grading_run_identity,
        vault_request_context,
    )

    from learnloop.attempts.ai_contracts import GradingProposal

    # The grade is kept under the answer's identity (the attempt id it is graded for, the item, the exact text) the
    # moment it returns, in the transaction that finishes its receipt (LS4), before the answer's write: a crash between
    # the two reuses it, so one answer is graded (and paid for) once. Another text is another identity, graded on its own.
    from learnloop.attempts import grading_support, paid_grades, paid_results

    # At the capture tag the grade is kept by the one paid-result mechanism, under the answer's attempt and the
    # complete request (an edited rubric is another request, never this grade). A grade kept below the tag under the
    # answer's identity is still read as it was kept.
    recovery = paid_grades.operation(vault, "lesson_check", attempt_id)
    request = {"client": client, "sample_count": 1, "revisions": paid_grades.revisions(vault, None)}
    graded = build_grading_context(vault, item, attempt_id=attempt_id, learner_answer_md=answer)
    # LS4 (§8.1): a grade captured but not validated (``retained``) is validated again, never asked for again.
    paid = grading_support.find_paid(repository, recovery, lambda _binding: vault_request_context(graded),
                                     retained=True, **request)
    key = grade_checkpoint_key(attempt_id, item.id, answer)
    saved = None if paid is not None else repository.model_checkpoint(key)
    proposal = None
    if paid is not None:
        proposal, run_id = paid_grades.restored_proposal(paid), str(paid.binding["run_id"])
    if saved is not None:
        try:
            proposal = GradingProposal.model_validate(saved["result"]["proposal"])
            run_id = str(saved["result"]["run_id"])
        except (ValueError, KeyError, TypeError):
            repository.discard_model_checkpoint(key, result=saved["result"])
            proposal = None
    if proposal is None:
        context = build_grading_context(vault, item, attempt_id=attempt_id, learner_answer_md=answer)
        run_id = repository.insert_agent_run({
            "id": new_ulid(), "purpose": "grading", **agent_run_provider_fields(client, runtime),
            "prompt_template": "grading", **vault_grading_run_identity(context),
            "started_at": utc_now_iso(clock), "status": "running",
        })
        # LS4 (§8.1): the grade is stored (``retained``) in the transaction that finishes its receipt, before it is
        # validated; a capture that cannot commit raises ``ResultNotSaved`` past every handler here.
        capture = grade_capture(vault, repository, client, recovery=recovery, context=context, run_id=run_id,
                                legacy_key=key, revisions=request["revisions"])
        try:
            proposal = request_vault_grading_proposal(vault, client, context, capture=capture)
        except Exception as exc:
            finish_agent_run(repository, run_id, client, status="failed", error_message=str(exc), clock=clock)
            raise
        assert capture.row is not None
        paid = paid_results.Paid(capture.row[0], capture.row[2]) if recovery is not None else None
        saved = None if recovery is not None else {"result": capture.row[2]}
        try:
            validated = _validated(proposal, attempt_id=attempt_id, item=item, vault=vault, answer=answer)
        except Exception as exc:
            _refused_grade(repository, paid, key, saved, reason=str(exc))
            finish_agent_run(repository, run_id, client, status="failed", error_message=str(exc), clock=clock)
            raise
        finish_agent_run(repository, run_id, client, clock=clock)
        paid_results.validated(repository, paid)
    else:
        # Validation is pure: the saved proposal is validated again exactly as it was when it returned.
        try:
            validated = _validated(proposal, attempt_id=attempt_id, item=item, vault=vault, answer=answer)
        except Exception as exc:
            # A restored grade this validation refuses is never restored again.
            _refused_grade(repository, paid, key, saved, reason=str(exc))
            raise
        paid_results.validated(repository, paid)
    now = utc_now_iso(clock)
    criterion_points = {evidence.criterion_id: evidence.points_awarded for evidence in validated.criterion_evidence}
    grade = ResolvedGrade(
        rubric_score=validated.rubric_score,
        criterion_points=criterion_points,
        evidence_rows=[{
            "id": new_ulid(), "criterion_id": evidence.criterion_id, "points_awarded": evidence.points_awarded,
            "evidence": evidence.evidence, "notes": evidence.notes, "agent_run_id": run_id, "local_grader_id": None,
            "grader_tier": 3, "learner_confidence": evidence.learner_confidence, "created_at": now,
        } for evidence in validated.criterion_evidence],
        error_attributions=[GradeAttribution(
            error_type=attribution.error_type, severity=attribution.severity, evidence=attribution.evidence,
            is_misconception=attribution.is_misconception,
            target_evidence_families=list(attribution.target_evidence_families or []),
            target_criterion_ids=list(attribution.target_criterion_ids or []),
        ) for attribution in validated.error_attributions],
        grader_confidence=validated.grader_confidence,
        confidence=None,
        manual_review_reason=validated.manual_review_reason,
        feedback_md=validated.feedback_md,
        repair_suggestions=list(validated.repair_suggestions or []),
        fatal_errors=list(validated.fatal_errors),
    )
    return grade, run_id


def prepare_check_attempt(vault: Any, repository: Any, *, item: Any, attempt_id: str, answer: str,
                          grade: Any, grading_source: str, grading_run_id: str, tap: int | None,
                          clock: Clock | None) -> Any:
    from learnloop.attempts.attempts import with_grade_forecast, ApplyAttemptInput, AttemptDraft
    from learnloop.attempts.grading import vault_grading_calibration_identity

    return with_grade_forecast(vault, repository, ApplyAttemptInput(
            draft=AttemptDraft(practice_item_id=item.id, learner_answer_md=answer, attempt_type=CHECK_ATTEMPT_TYPE,
                               hints_used=0, answer_confidence=tap, entry_surface=ENTRY_SURFACE,
                               evidence_origin=EVIDENCE_ORIGIN, awaits_completion=False),
            attempt_id=attempt_id, grade=grade, grading_source=grading_source,
            grading_agent_run_id=grading_run_id, grader_identity=vault_grading_calibration_identity(),
        ), clock=clock)


def record_answered_check(vault: Any, repository: Any, *, lesson_id: str, node_id: str, check_ref: str,
                          item: Any, prepared: Any, tap: int | None, mass: Mapping[str, Any], created_at: str,
                          forecast_correct_key: str | None, forecast_retained_key: str | None,
                          clock: Clock | None = None) -> Any:
    """One transaction: the ``lesson_checks`` row (the mass the attempt step reads), then the attempt."""

    from learnloop.attempts.attempts import apply_attempt
    from learnloop.db.stores import lessons as store

    max_points = max(int(getattr(vault.rubric_for_item(item), "max_points", 1) or 1), 1)
    correctness = max(0.0, min(1.0, float(prepared.grade.rubric_score) / max_points))
    with repository.atomic():
        connection = repository.connection()
        store.insert_check(connection, {
            "lesson_id": lesson_id, "node_id": node_id, "check_ref": check_ref,
            "learning_object_id": item.learning_object_id, "minted_item_id": item.id, "status": "answered",
            "attempt_id": prepared.attempt_id, "correctness": correctness, "tap": tap, "hedge": mass.get("hedge"),
            "predicted_success": mass.get("predicted_success"), "predicted_source": mass.get("predicted_source"),
            "mass_learned": mass["mass_learned"], "mass_applied": mass["mass_applied"],
            "forecast_correct_key": forecast_correct_key, "forecast_retained_key": forecast_retained_key,
            "weight_inputs": dict(mass), "created_at": created_at,
        })
        result = apply_attempt(vault, repository, prepared, forecast_prepared=True, clock=clock)
        from learnloop.attempts import paid_grades, paid_results

        # The kept grade is published with the check's attempt, or not at all.
        paid_results.published(connection, paid_grades.operation(vault, "lesson_check", prepared.attempt_id))
    return result


def withdraw_check(repository: Any, *, lesson_id: str, node_id: str, check_ref: str, item: Any,
                   overlap: float, created_at: str) -> str:
    from learnloop.db.stores import lessons as store

    with repository.atomic():
        return store.insert_check(repository.connection(), {
            "lesson_id": lesson_id, "node_id": node_id, "check_ref": check_ref,
            "learning_object_id": item.learning_object_id, "minted_item_id": item.id, "status": "withdrawn",
            "weight_inputs": {"withdrawn_overlap": overlap}, "created_at": created_at,
        })


__all__ = [
    "CHECK_ATTEMPT_TYPE",
    "CheckError",
    "LESSON_MECHANISM",
    "check_item_id",
    "check_mass",
    "grade_answer",
    "lesson_item",
    "mint_check_item",
    "record_answered_check",
    "render_prompt",
    "withdraw_check",
]
