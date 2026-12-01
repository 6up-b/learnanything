"""A correction resends a prompt built before its first answer: it is sent only under the protection it was built
under. When protection changed while the first answer was out, nothing more is sent and each family fails the way it
fails for an unavailable model.

The protection change is a newly reserved item, added through the one protection read every family uses
(``learner_protection.withheld_items``); the doubles never read the correction's instruction.
"""

from __future__ import annotations

import pytest

from learnloop import learner_protection as protection
from tests.compare_contract_helpers import ComparisonSequence, comparison_case
from tests.generated_content_helpers import AnswerSequence
from tests.paid_guard_contract_helpers import paid_guard_case
from tests.path_contract_helpers import path_case


@pytest.fixture
def reserve_later(monkeypatch):
    """``reserve()`` makes protection read one more reserved item from then on."""

    real = protection.withheld_items
    reserved: list[bool] = []

    def withheld(vault, repository):
        found = real(vault, repository)
        if not reserved:
            return found
        return protection.Withheld(reasons={**found.reasons, "newly_reserved": protection.WITHHELD_RESERVED},
                                   known_items=found.known_items, exam=found.exam)

    monkeypatch.setattr(protection, "withheld_items", withheld)
    return lambda: reserved.append(True)


def test_the_snapshot_reads_exam_material_holds_and_fails_closed(tmp_path):
    repository, *_rest = path_case(tmp_path / "vault", "reading")
    from learnloop.vault.loader import load_vault

    vault = load_vault(tmp_path / "vault")
    before = protection.protection_snapshot(vault, repository, ["attempt_never_made"])
    assert protection.protection_unchanged(before, protection.protection_snapshot(vault, repository,
                                                                                   ["attempt_never_made"]))
    assert not protection.protection_unchanged(before, (None, before[1]))
    assert not protection.protection_unchanged((None, ()), (None, ()))


@pytest.mark.parametrize("kind", ["reading", "deliverable"])
def test_a_path_correction_is_not_sent_after_protection_changed(tmp_path, reserve_later, kind):
    repository, good, empty, judge, _prompt, _purpose = path_case(tmp_path / "vault", kind)
    client = AnswerSequence(empty, good, after_send=reserve_later)
    result = judge(client)
    assert len(client.requests) == 1
    assert result.status != "ready"


@pytest.mark.parametrize("by_point", [False, True])
def test_a_comparison_correction_is_not_sent_after_protection_changed(tmp_path, reserve_later, by_point):
    _vault, _repository, empty, run = comparison_case(tmp_path / "vault", by_point)
    client = ComparisonSequence(empty, "good", after_send=reserve_later)
    result = run(client)
    assert len(client.requests) == 1
    assert result.status == "failed: ProtectionChanged" and result.comparison_id is None


@pytest.mark.parametrize("kind", ["dossier", "listwise"])
def test_a_paid_guard_correction_is_not_sent_after_protection_changed(tmp_path, reserve_later, kind):
    _repo, bad, good, run, _purpose = paid_guard_case(tmp_path / "vault", kind)
    client = AnswerSequence(bad, good, after_send=reserve_later)
    result = run(client)
    if kind == "dossier":
        assert result["status"] == "provider_failed" and result["error_type"] == "ProtectionChanged"
    else:
        assert result.status == "failed"
    assert len(client.requests) == 1


@pytest.mark.parametrize("kind", ["dossier", "listwise", "rewrite"])
def test_unchanged_protection_still_admits_the_correction(tmp_path, kind):
    _repo, bad, good, run, _purpose = paid_guard_case(tmp_path / "vault", kind)
    client = AnswerSequence(bad, good)
    run(client)
    assert len(client.requests) == 2
