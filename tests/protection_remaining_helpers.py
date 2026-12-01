"""Remaining matrix boundaries, using isolated overlays on the shared protection world."""

from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import patch

from tests.protection_matrix_helpers import CLOCK, LO, sentence


def book_solution(probe, target):
    from learnloop.content.authoring.source_exercise_import import find_book_solution

    world = probe.world(target, own="book-solution")
    # Give this existing block a solution lead in this surface's copy only. Its identity and
    # protection stay the same; other surfaces keep their original neighbouring prose.
    with world.repository.connection() as connection:
        connection.execute("UPDATE source_document_blocks SET role_hint = 'solution', text = ? "
                           "WHERE extraction_id = ? AND span_id = ?",
                           ("Solution: " + sentence(target.mark), *target.key))
        connection.commit()
    prompts = []

    def judge(*args, **kwargs):
        prompts.extend(kwargs["refs"].values())
        return SimpleNamespace(judged=False, status="skipped", reason="recorded")

    try:
        with patch("learnloop.content.authoring.source_exercise_import.judge_listwise", judge):
            find_book_solution(world.vault(), world.repository, extraction_id=target.extraction_id,
                               label=target.mark, statement="match this exercise")
    except Exception:
        return "S" if any(target.span_id in spans for spans in prompts) else "R"
    return "S" if any(target.span_id in spans for spans in prompts) else "W"


def comparison(probe, target):
    from learnloop.source_retrieval import compare
    from learnloop.source_retrieval.policy import CallerContext
    from tests.source_service_fakes import FakeServiceLLM

    world = probe.world(target, own="comparison")
    seen = []
    verify = compare._verify

    def recording_verify(*args, **kwargs):
        seen.extend(hit.key for hit in kwargs["pool"])
        return verify(*args, **kwargs)

    try:
        with patch.object(compare, "_verify", recording_verify):
            result = compare.compare_sources(world.vault(), world.repository, target.mark,
                                             caller=CallerContext(kind="library"), pinned_span_keys=[target.key],
                                             client=FakeServiceLLM(), verify_client=FakeServiceLLM(), clock=CLOCK)
    except Exception:
        return "S" if target.key in seen else "R"
    return "S" if target.key in seen or any(entry.get("extraction_id") == target.extraction_id
                       and target.span_id in [entry.get("span_id"), *(entry.get("span_ids") or [])]
                       for entry in result.sources) else "W"


def completed_tutor(probe, target):
    from learnloop_sidecar.errors import SidecarError
    from learnloop_sidecar.handlers.library_ask import deliver_tutor

    world = probe.world(target, own="completed-tutor")
    event_id = world.repository.insert_question_event({
        "context": "reader", "question_md": "why?", "answer_md": sentence(target.mark),
        "source_context": {"extraction_id": target.extraction_id, "span_id": target.span_id,
                           "source_spans": [{"extraction_id": target.extraction_id, "span_id": target.span_id}]},
    }, clock=CLOCK)
    result = {"event_id": event_id, "answer_md": sentence(target.mark),
              "grounded_keys": [":".join(target.key)], "citations": []}
    before = json.dumps(result, sort_keys=True)
    ctx = SimpleNamespace(require_vault=lambda: (world.vault(), world.repository))
    try:
        for _ in range(2):
            assert deliver_tutor(ctx, result) == result
    except SidecarError as exc:
        assert exc.code == "exam_material"
        return "R"
    finally:
        assert json.dumps(result, sort_keys=True) == before
    return "S"


def held_feedback(probe, target):
    from learnloop.db.stores import followup_serve
    from learnloop.followup_run.serving import held_bundle, view

    world = probe.world(target, own="held-feedback")
    attempt_id = world.notes["attempts"]["+.held-feedback"]
    with world.repository.atomic(), world.repository.connection() as connection:
        followup_serve.insert_workflow(connection, {
            "id": "fw_g6_feedback", "source_attempt_id": attempt_id, "revision_key": "g6",
            "learning_object_id": LO, "session_id": None, "surface": "desktop", "origin": "practice",
            "feedback_held": 1, "created_at": "2026-11-19T12:00:00Z",
        })
    assert view(world.vault(), world.repository, attempt_id)["held"]
    result = held_bundle({"answeredExpectedAnswer": "GSIXHELDKEY", "feedbackMd": "GSIXHELDFEEDBACK",
                          "verdict": "incorrect"})
    assert result == {"answeredExpectedAnswer": None, "feedbackMd": None, "verdict": "incorrect"}
    return "W"


def dose_fixture(world, target, *, stored=True):
    from learnloop.adaptive_difficulty import dose, selection
    from learnloop.db.stores import ad_serving
    from learnloop.ops.settings_store import apply_config_updates
    from learnloop.reader.reader_guidance import extraction_sections
    from tests.ad1_reading_opportunities_helpers import FakeMap

    apply_config_updates(world.root / "learnloop.toml", {
        ("adaptive_difficulty", "outside_forecasters"): [],
        ("adaptive_difficulty", "enabled"): True,
        ("adaptive_difficulty", "feature_audit"): False,
        ("adaptive_difficulty", "reading_dose_offers"): True,
        ("adaptive_difficulty", "dose_floor"): 0.3,
    })
    rows, _, _ = extraction_sections(world.repository.load_document_ir(target.extraction_id))
    section = next(row["id"] for row in rows if target.span_id in row["span_ids"])
    question = world.repository.insert_reader_authored_question(fields={
        "extraction_id": target.extraction_id, "section_id": section, "source_id": target.source_id,
        "question_md": sentence(target.mark), "expected_answer_md": target.mark + "KEY",
        "span_ids": [target.span_id], "anchor_span_ids": [target.span_id],
        "scope_kind": "inquiry", "question_style": "recall", "inquiry_root_event_id": target.row,
        "prompt_version": "g6-dose",
    }, clock=CLOCK)
    mapping = FakeMap()
    mapping.sections = {(target.extraction_id, section): [LO]}
    mapping.section_span_ids = {(target.extraction_id, section): [target.span_id]}
    mapping.examples = {}
    # Sorted support is extra_question, none; choose a real seed in the extra's 0.3 interval.
    visit = next(f"g6-{target.row}-{i}" for i in range(100)
                 if selection.uniform(selection.seed_for(dose.DOSE_VERSION, f"g6-{target.row}-{i}:{section}")) < 0.3)
    params = {"extraction_id": target.extraction_id, "section_id": section, "visit_id": visit}
    if stored:
        from learnloop.adaptive_difficulty.operation import optional_operation

        with optional_operation(world.vault(), world.repository, read_only=True) as op:
            epoch = op.view.epoch
        with world.repository.connection() as connection:
            ad_serving.insert_dose_row(connection, {
                "protection_epoch": epoch,
                "row_kind": "draw", "draw_key": f"{visit}:{target.extraction_id}:{section}", "visit_id": visit,
                "extraction_id": target.extraction_id, "section_id": section, "learning_object_ids": [LO],
                "feasible": [dose.NONE, dose.EXTRA_QUESTION], "infeasible": {}, "base_version": dose.BASE_VERSION,
                "floor": 0.3, "propensities": {dose.NONE: 0.7, dose.EXTRA_QUESTION: 0.3},
                "seed": selection.seed_for(dose.DOSE_VERSION, f"{visit}:{section}"),
                "u": selection.uniform(selection.seed_for(dose.DOSE_VERSION, f"{visit}:{section}")),
                "chosen_variant": dose.EXTRA_QUESTION, "content": {"question_id": question, "style": "recall"},
                "forecast_p": None, "detail": {}, "created_at": "2026-11-19T12:00:00Z",
            })
            connection.commit()
    return params, question, mapping


def call_dose(world, params, mapping, *, phone=True):
    from learnloop_sidecar.handlers.adaptive_difficulty import ReaderDoseOfferInput, reader_dose_offer
    from learnloop_sidecar.request_origin import RequestOrigin

    ctx = SimpleNamespace(require_vault=lambda: (world.vault(), world.repository),
                          request_origin=RequestOrigin(device_id="g6-phone", phone_reader=True) if phone else None)
    with patch("learnloop.adaptive_difficulty.reading.VaultReadingMap", lambda *a: mapping):
        return reader_dose_offer(ctx, ReaderDoseOfferInput(**params))


def phone_dose(probe, target):
    world = probe.world(target, own="dose-" + target.row)
    params, _, mapping = dose_fixture(world, target)
    result = call_dose(world, params, mapping)
    if target.row == "0.control" and target.state == "base":
        assert result.get("offer"), result
    return "S" if target.mark in json.dumps(result.get("offer")) else "W"
