"""The phone destination may refuse a dose without changing AD's forecasting policy."""

import json

import pytest

from tests.protection_matrix_helpers import build_world, world_in_state
from tests.protection_remaining_helpers import call_dose, dose_fixture


@pytest.fixture(scope="module")
def dose_world(tmp_path_factory):
    return build_world(tmp_path_factory.mktemp("dose") / "vault")


@pytest.mark.parametrize("stored", [False, True], ids=["fresh", "kept"])
def test_exam_only_question_never_leaves_phone(dose_world, tmp_path, stored):
    world = world_in_state(dose_world, "base", tmp_path / "vault")
    target = world.targets["1.paper"]
    params, question, mapping = dose_fixture(world, target, stored=stored)
    with world.repository.connection() as connection:
        before = [dict(row) for row in connection.execute("SELECT * FROM ad_dose_offers ORDER BY id")]
    result = call_dose(world, params, mapping)
    assert result["offer"] is None
    assert target.mark not in json.dumps(result)
    with world.repository.connection() as connection:
        assert [dict(row) for row in connection.execute("SELECT * FROM ad_dose_offers ORDER BY id")] == before
    # The identical decision remains eligible on the desktop, with its real seeded draw and AD view.
    desktop = call_dose(world, params, mapping, phone=False)
    assert desktop["offer"]["question"]["questionId"] == question
    assert desktop["offer"]["question"]["prompt"].startswith(target.mark)
    assert desktop["offer"]["question"]["expectedAnswer"] == target.mark + "KEY"


def test_clean_question_still_leaves_phone(dose_world, tmp_path):
    world = world_in_state(dose_world, "base", tmp_path / "vault")
    target = world.targets["0.control"]
    params, question, mapping = dose_fixture(world, target, stored=False)
    result = call_dose(world, params, mapping)
    assert result["offer"]["question"]["questionId"] == question


@pytest.mark.parametrize("column", ["anchor_span_ids_json", "span_ids_json"])
@pytest.mark.parametrize("value", ['["ext_g6p1:s2"]', '{"broken": true}', 'not json'])
def test_question_dependencies_fail_closed(dose_world, tmp_path, column, value):
    world = world_in_state(dose_world, "base", tmp_path / "vault")
    params, question, mapping = dose_fixture(world, world.targets["0.control"], stored=False)
    with world.repository.connection() as connection:
        connection.execute(f"UPDATE reader_authored_questions SET {column} = ? WHERE id = ?", (value, question))
        connection.commit()
    result = call_dose(world, params, mapping)
    assert result["offer"] is None
    with world.repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM ad_dose_offers").fetchone()[0] == 0
