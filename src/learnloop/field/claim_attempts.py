"""Later work on a claim's skill, as the learner field derives it at read (evidence packets §4.2, step EP1).

A claim card's ``since`` lists every later attempt that shares a target facet with the hypothesis (or its learning
object where it names none). Which facets an attempt measured, and its surface group, are the field's derivation
(:func:`learnloop.field.outcomes.load_attempt_rows` and its facet rows): read here at the call, never from the rebuilt
cache (``facet_outcome_observations``), so an attempt made after the last rebuild is there. The diagnosis package
may not import the field, so a card's reader passes :func:`skill_attempt_source` in.

The derivation reads the whole attempt table under the field's own rules; its cost on the Next path is measured in
``docs/reviews/ep1-claims.md`` before any rendering asks for it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from learnloop.diagnosis.claims import SkillAttempt, SkillAttemptSource
from learnloop.field import outcomes


def skill_attempts(connection: Any, vault: Any, *, as_of: str | None = None) -> tuple[SkillAttempt, ...]:
    """Every attempt the field derives (``as_of``: its ``completed_by`` rule), with the facets its graded criteria
    measured (canonical, after settled merges) and its surface group, in ``(created_at, id)`` order."""

    attempts, facet_rows = outcomes.load_rows(connection, vault, as_of=as_of)
    facets: dict[str, set[str]] = {}
    for row in facet_rows:
        facets.setdefault(row.attempt_id, set()).add(row.facet_id)
    received = {str(row[0]): row[1] for row in connection.execute(
        "SELECT id, received_at FROM practice_attempts WHERE received_at IS NOT NULL")} if _has_received(connection) else {}
    return tuple(SkillAttempt(
        attempt_id=row.attempt_id, created_at=row.observed_at, learning_object_id=row.lo_id,
        item_id=row.features.item_id, surface_group_id=row.surface_group_id,
        facets=frozenset(facets.get(row.attempt_id, ())), outcome=row.outcome, revision_status=row.revision_status,
        received_at=received.get(row.attempt_id)) for row in attempts)


def _has_received(connection: Any) -> bool:
    return any(row[1] == "received_at" for row in connection.execute("PRAGMA table_info(practice_attempts)"))


def skill_attempt_source(connection: Any, vault: Any, *, as_of: str | None = None) -> SkillAttemptSource:
    """A claim card's ``since`` source over one derivation: read once, on the first card that asks."""

    derived: list[tuple[SkillAttempt, ...]] = []

    def source(learning_object_ids: Sequence[str], facet_ids: Sequence[str]) -> Sequence[SkillAttempt]:
        if not derived:
            derived.append(skill_attempts(connection, vault, as_of=as_of))
        los, facets = set(learning_object_ids), set(facet_ids)
        return [attempt for attempt in derived[0] if attempt.learning_object_id in los or attempt.facets & facets]

    return source


__all__ = ["skill_attempt_source", "skill_attempts"]
