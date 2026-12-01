"""A past-only, value-only memory fold, still unreachable from the runtime."""

from dataclasses import replace
from pathlib import Path

import pytest

from learnloop.adaptive_difficulty.memory import MemoryAttempt, memory_fold
from learnloop.attempts.attempts import fsrs_rating_for_attempt
from learnloop.clock import parse_utc
from learnloop.db.evidence_cutoff import Cutoff
from learnloop.scheduling.fsrs import FSRS6_DEFAULT_WEIGHTS, Rating, apply_review
from scripts.refactor_measures import module_name, reachable, sweep_files
from tests.ad_interface_helpers import item


def review(name="a", at="2026-01-01T00:00:00Z", *, rubric_score=4, hints_used=0, **changes):
    resolved_item = changes.pop("item", item())
    rating = None if rubric_score is None else fsrs_rating_for_attempt(resolved_item, rubric_score, 4, hints_used)
    return MemoryAttempt(**(dict(attempt_id=name, created_at=at, practice_item_id=resolved_item.id,
                                 surface_group="family", rating=rating, admitted=True) | changes))


def fold(reviews, *, served_at="2026-01-10T00:00:00Z", as_of=None, weights=FSRS6_DEFAULT_WEIGHTS):
    return memory_fold(reviews, weights, served_at=served_at, as_of=as_of)


def test_item_and_surface_use_the_live_rating_rule_and_their_own_gaps():
    a = review(item=item("i", {1: "hard"}), hints_used=1)
    b = review("b", "2026-01-03T00:00:00Z", item=item("sibling"), rubric_score=0)
    c = review("c", "2026-01-06T00:00:00Z", rubric_score=3)
    result = fold([c, a, b])
    first = apply_review(None, Rating.HARD, 0, FSRS6_DEFAULT_WEIGHTS)
    family_second = apply_review(first, Rating.AGAIN, 2, FSRS6_DEFAULT_WEIGHTS)
    assert result.items["i"].state == apply_review(first, Rating.GOOD, 5, FSRS6_DEFAULT_WEIGHTS)
    assert result.items["sibling"].state == apply_review(None, Rating.AGAIN, 0, FSRS6_DEFAULT_WEIGHTS)
    assert result.surfaces["family"].state == apply_review(family_second, Rating.GOOD, 3, FSRS6_DEFAULT_WEIGHTS)
    assert result.items["i"].review_count == 2 and result.surfaces["family"].review_count == 3
    assert result.items["i"].last_review_at == parse_utc(c.created_at)
    assert a.rating == Rating.HARD


def test_protected_ungraded_equal_and_future_reviews_are_invisible():
    past = review()
    equal = review("equal", "2026-01-10T00:00:00Z", rubric_score=0)
    future = review("future", "2026-01-11T00:00:00Z", rubric_score=0)
    protected = review("protected", "2026-01-05T00:00:00Z", admitted=False, rubric_score=0)
    ungraded = review("ungraded", "2026-01-06T00:00:00Z", rubric_score=None)
    malformed = review("malformed", "not a time")
    baseline = fold([past])
    assert fold([past, equal, future, protected, ungraded, malformed]) == baseline
    assert fold([past, replace(equal, rating=Rating.EASY), replace(future, rating=Rating.EASY)]) == baseline
    assert fold([protected, ungraded, malformed]).items == {}


def test_protection_does_not_reset_elapsed_time_or_create_a_family():
    first = review()
    last = review("last", "2026-01-07T00:00:00Z", rubric_score=0)
    hidden = review("hidden", "2026-01-06T00:00:00Z", admitted=False)
    stranger = replace(hidden, practice_item_id="hidden", surface_group="hidden-family")
    assert fold([first, hidden, stranger, last]) == fold([first, last])


def test_replay_horizon_is_inclusive_but_serve_boundary_is_strict():
    a, b = review(), review("b", "2026-01-03T00:00:00Z")
    result = fold([a, b], as_of=b.created_at)
    assert result.items["i"].review_count == 2
    assert result.cutoff == Cutoff.ad_replay(b.created_at)
    assert result.cutoff.corrections == "now"
    assert fold([a, b], served_at=b.created_at, as_of=b.created_at).items["i"].review_count == 1


def test_current_corrections_and_explicit_weights_change_only_the_new_fold():
    a = review()
    ordinary = fold([a])
    corrected = fold([replace(a, rating=Rating.AGAIN)])
    weights = (9.0,) + FSRS6_DEFAULT_WEIGHTS[1:]
    changed = fold([replace(a, rating=Rating.AGAIN)], weights=weights)
    assert ordinary.items != corrected.items
    assert changed.items["i"].state.stability == 9.0
    assert changed.weights_digest != ordinary.weights_digest
    assert ordinary.weights_digest == corrected.weights_digest
    assert len(ordinary.weights_digest) == 64


def test_singleton_surface_matches_item_and_ties_keep_supplied_application_order():
    a = review(surface_group="item:i", rubric_score=0)
    b = replace(a, attempt_id="b", rating=Rating.EASY)
    result = fold([a, b])
    assert result.items["i"] == result.surfaces["item:i"]
    first = apply_review(None, Rating.AGAIN, 0, FSRS6_DEFAULT_WEIGHTS)
    assert result.items["i"].state == apply_review(first, Rating.EASY, 0, FSRS6_DEFAULT_WEIGHTS)
    assert fold([b, a]).items != result.items


def test_empty_history_still_records_policy_and_validates_times():
    assert fold([]).items == fold([]).surfaces == {}
    assert fold([]).cutoff == Cutoff.ad_replay(None)
    with pytest.raises(ValueError):
        fold([], served_at="not a time")
    with pytest.raises(ValueError):
        fold([], as_of="not a time")


def test_no_production_module_can_reach_the_memory_fold():
    root = Path(__file__).resolve().parents[1] / "src"
    files = list(root.rglob("*.py"))
    records = sweep_files(files, parallel=False)
    edges = {module_name(path): set(record["top"]) | set(record["local"])
             for path, record in records.items()}
    target = "learnloop.adaptive_difficulty.memory"
    assert target in edges
    assert not {name for name in edges if name != target and target in reachable([name], edges)}
