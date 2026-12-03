"""Gap job publication must belong to the worker that obtained the reading."""

import pytest

from learnloop.db.stores import learner_gaps
from learnloop.db import writer_fence
from learnloop.diagnosis.text_gaps import pipeline
from learnloop.diagnosis.text_gaps.jobs import enqueue, process_next_gap_job

from tests.learner_text_gaps_review_helpers import (
    BELIEF, _StuckSource, _at, _clients, _gaps, _jobs, _vault,
)
from tests.text_gap_fakes import GapLLMFake


def test_gap_call_straddling_upgrade_cannot_publish(tmp_path):
    from learnloop.algorithm_versions import REVISED_PROBE_READING_ALGORITHM_VERSION, WB3_ALGORITHM_VERSION
    from learnloop.vault.loader import load_vault
    from tests.helpers import set_config_switch

    root, repository = _vault(tmp_path, version=WB3_ALGORITHM_VERSION)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")

    class Reader(GapLLMFake):
        def complete(self, request):
            result = super().complete(request)
            if request.purpose == "learner_gap_reading":
                with repository.atomic():
                    writer_fence.advance(repository.connection(), predecessor=WB3_ALGORITHM_VERSION,
                                         target=REVISED_PROBE_READING_ALGORITHM_VERSION, recorded_at="upgraded")
                set_config_switch(root, "algorithms.algorithm_version", REVISED_PROBE_READING_ALGORITHM_VERSION)
                load_vault(root)
            return result

    with pytest.raises(writer_fence.WriterFenceRefusal):
        process_next_gap_job(root, repository, owner="original", clients=_clients(Reader(reading=BELIEF)),
                             clock=_at(1), stuck_source=_StuckSource(stuck=True))
    assert _gaps(repository) == []
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM misconception_candidates").fetchone()[0] == 0


@pytest.mark.parametrize("lose_at", ["reading", "publication"])
def test_lost_gap_lease_cannot_publish_candidate(tmp_path, monkeypatch, lose_at):
    root, repository = _vault(tmp_path)
    enqueue(repository, source_kind="stuck_answer", source_id="stuck")

    def steal():
        with repository.atomic():
            reclaimed = learner_gaps.lease_next_job(
                repository.connection(), owner="replacement", now="2099-01-01T00:00:00Z", lease_seconds=60,
            )
            assert reclaimed is not None

    class Reader(GapLLMFake):
        def complete(self, request):
            result = super().complete(request)
            if lose_at == "reading" and request.purpose == "learner_gap_reading":
                steal()
            return result

    if lose_at == "publication":
        original = pipeline._read_and_act

        def after_read(*args, **kwargs):
            result = original(*args, **kwargs)
            steal()
            return result

        monkeypatch.setattr(pipeline, "_read_and_act", after_read)
    result = process_next_gap_job(
        root, repository, owner="original", clients=_clients(Reader(reading=BELIEF)),
        clock=_at(1), stuck_source=_StuckSource(stuck=True),
    )
    assert result.state == "lease_lost"
    assert _gaps(repository) == []
    with repository.connection() as connection:
        assert connection.execute("SELECT count(*) FROM misconception_candidates").fetchone()[0] == 0
        assert connection.execute("SELECT count(*) FROM text_write_provenance").fetchone()[0] == 0
    assert _jobs(repository)[0]["lease_owner"] == "replacement"
