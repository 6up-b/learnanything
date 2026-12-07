"""A local Decider double for the reveal judgment, and the vault the reveal verdict tests share.

``RevealDecider`` answers the judgment's questions from a scripted verdict (per criterion id: a level and the quote,
which must be one of the offered passages), with a unique top probability unless the script asks for a tie. No
network: it is an in-process object with the Decisions client's ``decide`` shape, and it records every call.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from learnloop.ai.decisions import ChoiceAnswer, DecisionResult
from learnloop.ai.execution import model_call, report_call_usage
from learnloop.clock import FrozenClock, utc_now_iso
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault

from tests.helpers import NOW, NOW_ISO, create_basic_vault, seed_due_item
from tests.structured_ai import StructuredClientFake

#: An item with a two-criterion rubric and a short key the token share cannot see.
ITEM = "pi_reveal_ratio"
LO = "lo_svd_definition"
KEY = "2/13"
CRITERIA = ("setup", "result")
#: The basic vault's own item (one criterion, a long key).
SVD_ITEM = "pi_svd_define_001"
SVD_KEY = "A matrix factorization into U, Sigma, and V transpose."
#: Every content token of the SVD key, not the key itself: the count reads it as a full reveal (1.0, the 0.8 flag
#: set), and it is no exact statement of the key.
SVD_VOCABULARY = "U Sigma V transpose: a matrix factorization into its factors and their shapes."


@dataclass
class Verdict:
    """One scripted response: ``criteria`` maps a criterion id to ``(level, quote)``; ``tie`` makes every
    distribution flat (no answer); ``drop`` leaves a question out (a broken contract)."""

    gave_away: bool = False
    criteria: dict[str, tuple[str, str | None]] = field(default_factory=dict)
    tie: bool = False
    drop: str | None = None


class RevealDecider:
    provider_name = "fake_decider"
    provider_type = "decider"
    model = "perplexity/pplx-decider-v1.2"

    def __init__(self, *responses: Verdict, error: BaseException | None = None) -> None:
        self.responses = list(responses) or [Verdict()]
        self.error = error
        self.calls: list[dict[str, Any]] = []
        self.settings = type("S", (), {"price_per_million_input": 0.02})()

    def estimated_cost(self, input_tokens: int) -> float:
        return input_tokens * 0.02 / 1_000_000

    def decide(self, state, questions, *, purpose: str, timeout_seconds: float | None = None) -> DecisionResult:
        from learnloop.ai.decisions import request_body

        body = json.dumps(request_body(self.model, state, questions), sort_keys=True, default=str)
        with model_call(self, purpose=purpose, prompt=body):
            self.calls.append({"state": state, "questions": dict(questions), "purpose": purpose})
            if self.error is not None:
                raise self.error
            report_call_usage({"input_tokens": 300, "output_tokens": 3, "cost": 0.0001,
                               "resolved_model": self.model + "-dated"})
            response = self.responses[min(len(self.calls), len(self.responses)) - 1]
            ids = [criterion["id"] for criterion in state["rubric_criteria"]]
            answers: dict[str, Any] = {}
            for name, question in questions.items():
                options = list(question.options)
                if name == "gave_away_answer":
                    chosen = "true" if response.gave_away else "false"
                else:
                    level, quote = response.criteria.get(ids[int(name.split("_")[1])], ("false", None))
                    chosen = "false" if level == "false" else next(
                        key for key, text in question.options.items() if text == f"{level}: {quote}")
                if response.tie:
                    probabilities = {option: 1.0 / len(options) for option in options}
                else:
                    rest = 0.1 / max(1, len(options) - 1)
                    probabilities = {option: (0.9 if option == chosen else rest) for option in options}
                answers[name] = ChoiceAnswer(choice=chosen, probabilities=probabilities, confidence=0.5)
            if response.drop is not None:
                answers.pop(response.drop, None)
            return DecisionResult(answers=answers, model=self.model + "-dated", input_tokens=300, output_tokens=3,
                                  cost=0.0001, response_id="r", provider="Fake")


class Tutor(StructuredClientFake):
    """A tutor that replies with fixed text."""

    provider_name = "fake_tutor"
    provider_type = "fake"
    model = "fake-model"

    def __init__(self, answer_md: str, *, question_type: str = "mechanism") -> None:
        self.answer_md = answer_md
        self.question_type = question_type

    def run_tutor_qa(self, context):
        from learnloop.tutor.ai_contracts import TutorAnswer

        return TutorAnswer(answer_md=self.answer_md, question_type=self.question_type,
                           facets=list(context.candidate_facets))


def at(minutes: float) -> FrozenClock:
    return FrozenClock(NOW + timedelta(minutes=minutes))


def reveal_vault(tmp_path, *, version: str | None = None):
    """The basic vault with :data:`ITEM` added, its LO seeded; at ``version`` when given (else the head)."""

    from learnloop.vault.writer import upsert_practice_item

    paths = create_basic_vault(tmp_path / "vault")
    upsert_practice_item(paths.root, {
        "id": ITEM, "learning_object_id": LO, "subjects": None, "practice_mode": "short_answer",
        "attempt_types_allowed": ["independent_attempt", "hinted_attempt"], "evidence_facets": ["recall"],
        "evidence_weights": {"recall": 1.0},
        "prompt": "Two of thirteen cards are aces. What is the chance the top card is an ace?",
        "expected_answer": KEY,
        "grading_rubric": {"max_points": 4, "criteria": [
            {"id": "setup", "points": 2, "description": "Counts the favourable and the possible cards."},
            {"id": "result", "points": 2, "description": "States the probability as a fraction."},
        ], "fatal_errors": []},
        "created_at": NOW_ISO, "updated_at": NOW_ISO,
    }, clock=FrozenClock(NOW))
    seed_due_item(paths, version=version)
    return paths, load_vault(paths.root), Repository(paths.sqlite_path)


def ask(vault, repository, answer_md: str, *, minutes: float, item: str = ITEM, context: str = "practice",
        attempt_id: str | None = None, draft: str | None = None) -> str:
    """A tutor reply on ``item`` shown at ``minutes`` (its judgment input recorded as shown); its question event id."""

    from learnloop.tutor.tutor_qa import ask_question

    return ask_question(vault, repository, Tutor(answer_md), context=context, question_md="How do I start?",
                        practice_item_id=item if context == "practice" else None, attempt_id=attempt_id,
                        learner_draft_md=draft, clock=at(minutes))["event_id"]


def envelope(vault, repository):
    """The shared daily envelope the sidecar's worker admits every reveal judgment under."""

    from learnloop.source_retrieval.service_spend import daily_envelope

    return daily_envelope(vault, repository)


def judge(vault, repository, event_id: str, decider: RevealDecider, *, minutes: float):
    from learnloop.attempts.reveal_verdict_job import judge_display

    return judge_display(vault, repository, event_id, envelope=envelope(vault, repository),
                         client_factory=lambda: decider, owner="test-worker", clock=at(minutes))


def submit(vault, repository, *, minutes: float, item: str = ITEM, answer: str = "two over thirteen"):
    """An unassisted self-graded answer on ``item`` at ``minutes``; its stored row and debug payload."""

    from learnloop.attempts.attempts import AttemptDraft, SelfGradeInput, complete_self_graded_attempt

    points = {"setup": 2, "result": 2} if item == ITEM else {"correctness": 4}
    result = complete_self_graded_attempt(
        vault, repository,
        AttemptDraft(practice_item_id=item, learner_answer_md=answer, attempt_type="independent_attempt"),
        SelfGradeInput(criterion_points=points, fatal_errors=[], confidence=4), clock=at(minutes))
    return repository.fetch_practice_attempt(result.attempt_id), repository.attempt_debug_payload(result.attempt_id)


def exposure(repository, *, minutes: float, item: str = ITEM):
    """Submit's exposure on ``item`` read live at ``minutes``."""

    from learnloop import serve_eligibility as se

    return se.submit_exposure(se.gather(repository, practice_item_id=item, learning_object_id=LO,
                                        at=utc_now_iso(at(minutes))))


def parse_iso(value: str):
    from datetime import datetime

    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
