"""Deterministic writer-boundary snapshots on the protection matrix's real fixtures."""

import json
from types import SimpleNamespace
from unittest.mock import patch

from tests.protection_matrix_helpers import CLOCK, LO, sentence


def display_snapshot(world):
    from learnloop.attempts import reveal_ledger
    from learnloop.instructional.interventions import record_shown_spans
    from learnloop.source_retrieval.compare import _debit_shown_own_passages
    from learnloop.source_retrieval.find_sources import _record_post_attempt_reveal
    from learnloop.source_retrieval.policy import CallerContext
    from learnloop.teacher.brief import SourceBook
    from learnloop.teacher.service import LessonState, _record_reveals
    from learnloop.tutor import tutor_qa
    from tests.library_ask_fixtures import tutor_with_citations

    vault, repository = world.vault(), world.repository
    item = vault.practice_items["pi_g6_grade"]
    target = world.targets["6.held-grade"]
    calls = []

    def record(_repository, **fields):
        assert fields.pop("clock") == CLOCK
        calls.append(fields)
        return f"reveal-{len(calls)}"

    def exposure(fields, *, clock):
        assert clock == CLOCK
        calls.append(fields)
        return f"exposure-{len(calls)}"

    results = {}
    with patch.object(reveal_ledger, "record_reveal", record), \
            patch.object(reveal_ledger, "record_reveal_strict", record), \
            patch.object(tutor_qa, "record_reveal", record, create=True), \
            patch.object(repository, "insert_source_exposure_event", exposure):
        shown = {"extraction_id": target.extraction_id, "span_id": target.span_id,
                 "text": sentence(target.mark)}
        caller = CallerContext(kind="reader", item_id=item.id, post_attempt_requested=True, window_open=False)
        comparison = SimpleNamespace(policy="post_attempt", sources=[shown], manifest={})
        _debit_shown_own_passages(vault, repository, caller, comparison, clock=CLOCK)
        results["comparison"] = comparison.manifest
        results["retrieval"] = _record_post_attempt_reveal(repository, item, [shown], clock=CLOCK)
        results["empty_retrieval"] = _record_post_attempt_reveal(repository, item, [], clock=CLOCK)
        results["library"] = record_shown_spans(repository, [":".join(target.key)] * 2,
                                                context="library", entity_type="library_ask", entity_id="ask-fixed",
                                                clock=CLOCK)
        book = SourceBook()
        book.alias_for(target.extraction_id, target.span_id, str(item.expected_answer))
        state = LessonState(lesson={"id": "lesson-fixed"}, brief={"nodes": [{"id": LO}]}, book=book,
                            turns=[], checks=[], plans=[])
        with patch.object(vault, "practice_items", {item.id: item}):
            results["teacher"] = _record_reveals(vault, repository, state, str(item.expected_answer) + " [S1]", clock=CLOCK)
        control = world.targets["0.control"]
        tutor = tutor_with_citations([control.key], answer_md="Think about the definition.")
        provider = lambda *a, **k: ([{"extraction_id": control.extraction_id, "span_id": control.span_id,
                                    "text": sentence(control.mark), "relation": "retrieved"}], {})
        with patch.object(tutor_qa, "new_ulid", lambda: "run-fixed"), \
                patch("learnloop.db.stores.questions.new_ulid", lambda: "question-fixed"):
            answer = tutor_qa.ask_question(vault, repository, tutor, context="practice", question_md="Why?",
                                           practice_item_id=item.id, source_span_provider=provider, clock=CLOCK)
        results["tutor"] = {key: answer.get(key) for key in ("answer_md", "citations", "event_id")}
    return json.dumps({"calls": calls, "results": results}, sort_keys=True, indent=2, default=str) + "\n"
