"""Teacher TE6: what an author writes stays inside the seal, its labels included (spec_teacher_v2 §7.2).

The author names its rubric's criteria and its question's surface family, and a name can carry the answer
(``eigenvalue_is_four``). Until the check is served those names are the question's content: the ordinary ledger (the
``admitted`` event), the sealed store's open index and every other table and vault file carry server-assigned names or
counts only, and the sealed question itself still grades by its own criteria. The author's predictions follow the
renaming, so each hypothesis still predicts failure on the criterion it named.
"""

from __future__ import annotations

import json
from typing import Any

from learnloop.scheduling import lesson_delayed as LD
from tests.teacher_fakes import close_turn, landed_turn, plan_turn
from tests.teacher_te6_helpers import DelayedAuthor, DelayedLesson, force_arm, is_sealed

LABELS = ("eigenvalue_is_four", "stretch_by_four")


class LabelledAuthor(DelayedAuthor):
    """FG1's author naming a criterion and the surface family after the answer."""

    def run_followup_probe_authoring(self, context: Any) -> Any:
        authored = super().run_followup_probe_authoring(context)
        rename = {"names_factor": "eigenvalue_is_four"}
        return authored.model_copy(update={
            "surface_suffix": "stretch_by_four",
            "criteria": [criterion.model_copy(update={"id": rename.get(criterion.id, criterion.id)})
                         for criterion in authored.criteria],
            "predictions": [prediction.model_copy(update={
                "fails_criteria": [rename.get(value, value) for value in prediction.fails_criteria]})
                for prediction in authored.predictions],
        })


def _carries(value: Any) -> list[str]:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return [label for label in LABELS if label in text]


def test_the_authors_labels_stay_inside_the_seal(tmp_path, monkeypatch):
    from learnloop.followup_run import admission

    force_arm(monkeypatch, "generated")
    gated: list[Any] = []
    real_gate = admission.gated_item

    def gate(vault: Any, repository: Any, probe: Any, **kwargs: Any) -> Any:
        gated.append(probe)
        return real_gate(vault, repository, probe, **kwargs)

    monkeypatch.setattr(admission, "gated_item", gate)
    lesson = DelayedLesson(tmp_path, [plan_turn], author=LabelledAuthor())
    lesson.act("reply", {"text": "Yes, go on."}, turns=[landed_turn("n1")])
    lesson.run_jobs()
    lesson.act("reply", {"text": "Thanks."}, turns=[close_turn("That is all for today.")])
    check = lesson.check()
    assert LD.READY in check.events and is_sealed(lesson, check.item_id)
    seen: dict[str, list[str]] = {}
    with lesson.repository.connection() as connection:
        tables = [row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        for table in tables:
            cursor = connection.execute(f'SELECT * FROM "{table}"')
            names = [column[0] for column in cursor.description]
            rows = [{name: value for name, value in zip(names, row, strict=True)
                     if not (table == "lesson_delayed_sealed" and name == "sealed_json")} for row in cursor]
            found = _carries(rows)
            if found:
                seen[f"table {table}"] = found
        [(sealed_json,)] = connection.execute("SELECT sealed_json FROM lesson_delayed_sealed").fetchall()
    for path in sorted(lesson.paths.root.rglob("*")):
        if path.is_file() and not path.name.startswith("state.sqlite"):
            found = _carries(path.read_bytes().decode("utf-8", errors="ignore"))
            if found:
                seen[f"file {path.relative_to(lesson.paths.root)}"] = found
    assert not seen, f"an author's label left the seal: {seen}"
    # The ledger keeps how many criteria the question has, not their names.
    assert check.events[LD.ADMITTED]["detail"]["criteria"] == 2
    # Inside the seal the rubric keeps the author's descriptions under server-assigned ids, consistently.
    rubric = json.loads(sealed_json)["payload"]["grading_rubric"]["criteria"]
    assert [criterion["description"] for criterion in rubric] == ["A criterion.", "A criterion."]
    assert len({criterion["id"] for criterion in rubric}) == 2 and not _carries(rubric)
    # The predictions follow the renaming: each hypothesis still predicts failure on the criterion the author meant
    # (its second, ``eigenvalue_is_four``, now ``c2``), in the authored predictions and in the failing map alike.
    [probe] = gated
    ids = [criterion.id for criterion in probe.authored.criteria]
    assert ids == ["c1", "c2"]
    assert probe.authored.predictions and all(prediction.fails_criteria == ["c2"]
                                              for prediction in probe.authored.predictions)
    assert probe.failing and all(values == ("c2",) for values in probe.failing.values())
    assert not _carries([prediction.model_dump() for prediction in probe.authored.predictions])
