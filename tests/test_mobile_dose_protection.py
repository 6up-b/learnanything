"""Phone host coverage for dose destination admission; requires TestClient sockets."""

import json

import pytest
from starlette.testclient import TestClient

from tests.mobile_host_helpers import HOSTNAME, Phone, pair
from tests.mobile_v4_reader_helpers import READER_APP, host
from tests.protection_matrix_helpers import build_world
from tests.protection_remaining_helpers import dose_fixture


@pytest.mark.parametrize("row", ["1.paper", "0.control"])
def test_phone_host_dose_destination(tmp_path, monkeypatch, row):
    world = build_world(tmp_path / "vault")
    target = world.targets[row]
    params, question, mapping = dose_fixture(world, target, stored=False)
    monkeypatch.setattr("learnloop.adaptive_difficulty.reading.VaultReadingMap", lambda *a: mapping)
    device = pair(world.repository)
    with TestClient(host(world.root, tmp_path / "pages"), base_url=f"https://{HOSTNAME}") as client:
        phone = Phone(client, device, READER_APP)
        result = phone.rpc("reader.dose_offer", {"extractionId": params["extraction_id"],
                                                 "sectionId": params["section_id"], "visitId": params["visit_id"]})
    if row == "1.paper":
        assert result["offer"] is None and target.mark not in json.dumps(result)
        with world.repository.connection() as connection:
            assert connection.execute("SELECT count(*) FROM ad_dose_offers").fetchone()[0] == 0
    else:
        assert result["offer"]["question"]["questionId"] == question
