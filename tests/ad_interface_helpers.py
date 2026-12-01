"""Plain inputs for the adaptive update and memory interfaces."""

from learnloop.adaptive_difficulty import model as M
from learnloop.adaptive_difficulty import priors as P
from learnloop.adaptive_difficulty import replay as RP
from learnloop.adaptive_difficulty.state import ItemSpec, View
from learnloop.vault.models import HintPolicy, PracticeItem


def attempt(**changes):
    values = dict(attempt_id="a", created_at="2026-01-03T00:00:00Z", at=2.0,
                  learning_object_id="lo", practice_item_id="i", subject="s",
                  attempt_type="independent_attempt", eligible=True, reason=None, input_status="frozen",
                  spec=ItemSpec("i", "lo", "s", "retrieval", {"f": 1.0}, loadings={"g": 0.25}),
                  category=2, warmth=0.5, served_at="2026-01-02T23:59:00Z",
                  plan_presentation_id="p", content_hash="revision", closes=("f",), first_surface=True)
    return RP.AttemptEvent(**(values | changes))


def view(*, subject, joint=False, reading=False):
    return View(M.Bank(P.hyper_grid() if subject else (P.LO_VIEW_POINT,), rating=joint, timing=joint,
                       reading=reading), subject_view=subject, reading=reading)


def item(item_id="i", cap=None):
    return PracticeItem(id=item_id, learning_object_id="lo", practice_mode="retrieval", prompt="Question",
                        created_at="2026-01-01T00:00:00Z", updated_at="2026-01-01T00:00:00Z",
                        expected_answer="Answer", hint_policy=HintPolicy(fsrs_rating_cap_by_hint=cap or {}))
