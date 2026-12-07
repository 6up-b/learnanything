"""The agreement report reads a vault copy without writing it and prints counts only."""

from __future__ import annotations

import hashlib
import json

import pytest

from learnloop.db.copies import copy_tree_with_databases
from scripts import reveal_verdict_agreement as script

from tests.reveal_verdict_fakes import SVD_ITEM, SVD_KEY, RevealDecider, Verdict, ask, judge, reveal_vault, submit


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_report_counts_both_tiers_and_late_verdicts_without_writing(tmp_path, capsys):
    paths, vault, repository = reveal_vault(tmp_path)
    shared = f"Roughly: {SVD_KEY}"
    agree = ask(vault, repository, shared, minutes=1, item=SVD_ITEM)
    judge(vault, repository, agree, RevealDecider(Verdict(gave_away=True, criteria={
        "correctness": ("true", shared)})), minutes=2)
    vocabulary = ask(vault, repository, "Think about what a matrix factorization into U and V does.", minutes=3,
                     item=SVD_ITEM)
    submit(vault, repository, minutes=4, item=SVD_ITEM, answer="U Sigma V transpose")  # before its verdict
    judge(vault, repository, vocabulary, RevealDecider(Verdict()), minutes=5)
    paraphrase = ask(vault, repository, "Two aces in thirteen: the chance is their share.", minutes=6)
    judge(vault, repository, paraphrase, RevealDecider(error=RuntimeError("down")), minutes=7)
    copy = tmp_path / "copy"
    copy_tree_with_databases(paths.root, copy)
    database = copy / paths.sqlite_path.relative_to(paths.root)
    before = _digest(database)
    out = tmp_path / "report.json"
    assert script.main([str(copy), "--json", str(out)]) == 0
    assert _digest(database) == before
    assert not any(database.parent.glob(database.name + "-*"))
    counts = json.loads(out.read_text())
    assert counts == json.loads(capsys.readouterr().out)
    assert counts["verdicts"] == 3 and counts["statuses"] == {"failed": 1, "ok": 2}
    assert counts["answer_given"]["both_yes"] == 1 and counts["answer_given"]["count_yes_verdict_no"] == 1
    assert counts["late_verdicts"] == {"after_the_next_submit": 1, "would_have_decided_it_otherwise": 1}
    assert counts["receipts"]["calls"] == 3
    text = out.read_text()
    for private in (shared, agree, vocabulary, paraphrase, SVD_ITEM, str(tmp_path)):
        assert private not in text


def test_the_report_refuses_a_live_location_and_a_new_file_inside_the_copy(tmp_path):
    live = tmp_path / "learnloop-vaults" / "v"
    live.mkdir(parents=True)
    with pytest.raises(SystemExit, match="live vault"):
        script.main([str(live)])
    paths, _vault, _repository = reveal_vault(tmp_path)
    copy = tmp_path / "copy"
    copy_tree_with_databases(paths.root, copy)
    with pytest.raises(SystemExit, match="outside the copy"):
        script.main([str(copy), "--json", str(copy / "out.json")])
