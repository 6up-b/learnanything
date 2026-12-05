"""AD's ``z_panel`` is the solver panel's recorded rates (``pf_candidates.panel_json``), so its availability comes
from those rates, not from the item's ``difficulty_source = "solver_panel"`` marker. The label-writing publisher set
the marker exactly when the candidate had both rates; a PF item published without a label carries no marker. The
signal must be the same for both (value, availability and reason), and for every item the label-writing publisher
produced it must be what it always was: the rule that keyed on the marker is written out below and compared."""

from __future__ import annotations

import json
import math
from contextlib import closing

import pytest

from learnloop.adaptive_difficulty.feature_audit import item_revision
from learnloop.adaptive_difficulty.operation import ad_operation
from learnloop.adaptive_difficulty.serve_inputs import signal_vector
from learnloop.content.authoring.pf_sandbox import sandbox_available
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.vault.loader import load_vault

from tests.pf_fakes import seed_pf_vault
from tests.pf_generation_helpers import run

pytestmark = pytest.mark.skipif(not sandbox_available(), reason="bubblewrap is not installed")

AFTER_PUBLISH = "2026-10-14T12:00:00Z"
BEFORE_PUBLISH = "2026-10-01T12:00:00Z"


def _published(tmp_path):
    _, repository, paths = seed_pf_vault(tmp_path / "vault")
    report = run(paths)
    assert report["status"] == "complete" and report["published_item_ids"]
    return paths, repository, list(report["published_item_ids"])


def _z_panel(paths, item, served_at):
    vault, repository = load_vault(paths.root), Repository(paths.sqlite_path)
    content_hash, _ = item_revision(item)
    with ad_operation(vault, repository, read_only=True) as op, \
            closing(connect(repository.sqlite_path, read_only=True)) as connection:
        signals, _ = signal_vector(connection, item, content_hash, served_at, view=op.view, label_signal=False)
    return signals["z_panel"]


def _marked(item):
    """The item as the label-writing publisher wrote it: a panel offset and the marker."""
    return item.model_copy(update={"difficulty": 0.5, "difficulty_source": "solver_panel"})


def _unlabelled(item):
    return item.model_copy(update={"difficulty": None, "difficulty_source": None})


def _panel(repository, item_id):
    with closing(connect(repository.sqlite_path, read_only=True)) as connection:
        row = connection.execute("SELECT id, panel_json, published_at FROM pf_candidates "
                                 "WHERE published_item_id = ? AND status = 'published'", (item_id,)).fetchone()
    return str(row[0]), json.loads(row[1]), str(row[2])


def _predecessor(source, panel_row, served_at):
    """The rule before availability moved to the rates, on the candidate row the view returns."""
    if source != "solver_panel":
        return {"value": None, "available": False, "why": "not_solver_panel"}
    if panel_row is None:
        return {"value": None, "available": False, "why": "no_panel_rates"}
    receipt, panel, published_at = panel_row
    if not published_at <= served_at:
        return {"value": None, "available": False, "why": "received_after_serve", "receipt_id": receipt}

    def smoothed(rate):
        return None if not rate or int(rate[1]) <= 0 else (int(rate[0]) + 0.5) / (int(rate[1]) + 1.0)

    parent, variant = smoothed(panel.get("parent_rate")), smoothed(panel.get("variant_rate"))
    if parent is None or variant is None:
        return {"value": None, "available": False, "why": "no_panel_rates", "receipt_id": receipt}

    def logit(p):
        p = min(max(p, 0.001), 0.999)
        return math.log(p / (1.0 - p))

    return {"value": round(logit(parent) - logit(variant), 8), "available": True, "receipt_id": receipt,
            "received_at": published_at, "source": "pf_candidates.panel_json"}


def test_an_unlabelled_pf_item_gets_the_panel_signal_a_marked_one_always_got(tmp_path):
    paths, repository, published = _published(tmp_path)
    vault = load_vault(paths.root)
    for item_id in published:
        item = vault.practice_items[item_id]
        row = _panel(repository, item_id)
        for served_at in (AFTER_PUBLISH, BEFORE_PUBLISH):
            marked = _z_panel(paths, _marked(item), served_at)
            assert marked == _predecessor("solver_panel", row, served_at)
            # Fails if availability keys on the marker again: the unlabelled item would read "not_solver_panel".
            assert _z_panel(paths, _unlabelled(item), served_at) == marked
            assert _z_panel(paths, item, served_at) == marked
        assert _z_panel(paths, _unlabelled(item), AFTER_PUBLISH)["available"] is True


def test_items_without_a_rated_panel_or_with_another_source_keep_their_reason(tmp_path):
    paths, repository, published = _published(tmp_path)
    vault = load_vault(paths.root)
    parent = vault.practice_items["pi_linear_001"]  # authored, labelled, no candidate row
    assert _z_panel(paths, parent, AFTER_PUBLISH) == _predecessor(parent.difficulty_source, None, AFTER_PUBLISH)
    assert _z_panel(paths, _unlabelled(parent), AFTER_PUBLISH)["why"] == "not_solver_panel"

    item = vault.practice_items[published[0]]
    edited = item.model_copy(update={"difficulty": 0.3, "difficulty_source": "llm_estimate"})
    assert _z_panel(paths, edited, AFTER_PUBLISH) == _predecessor("llm_estimate", _panel(repository, item.id),
                                                                  AFTER_PUBLISH)

    # A candidate published without rates: the publisher wrote it with no label and no marker, and a marked
    # item over the same row reads "no_panel_rates", as before.
    receipt, panel, published_at = _panel(repository, item.id)
    stripped = {key: value for key, value in panel.items() if key not in ("parent_rate", "variant_rate")}
    with repository.connection() as connection:
        connection.execute("UPDATE pf_candidates SET panel_json = ? WHERE id = ?",
                           (json.dumps(stripped, sort_keys=True), receipt))
    row = (receipt, stripped, published_at)
    assert _z_panel(paths, _unlabelled(item), AFTER_PUBLISH) == _predecessor(None, row, AFTER_PUBLISH)
    assert _z_panel(paths, _marked(item), AFTER_PUBLISH) == _predecessor("solver_panel", row, AFTER_PUBLISH)


def test_one_operation_reads_the_published_panels_once_for_every_unlabelled_item(tmp_path):
    """A serve computes the signal for every support item. Unlabelled items (every item since H6) all reach the
    panel read, and ``published_item_id`` has no index, so the operation reads the published candidates once, not
    once per item; the signals are what a fresh read per item gives."""

    paths, repository, published = _published(tmp_path)
    vault = load_vault(paths.root)
    support = [_unlabelled(item) for item in vault.practice_items.values()]
    assert len(support) > 3
    expected = {item.id: _z_panel(paths, item, AFTER_PUBLISH) for item in support}
    reads: list[str] = []
    with ad_operation(vault, Repository(paths.sqlite_path), read_only=True) as op, \
            closing(connect(paths.sqlite_path, read_only=True)) as connection:
        connection.set_trace_callback(lambda sql: reads.append(sql) if "FROM pf_candidates" in sql else None)
        try:
            got = {item.id: signal_vector(connection, item, item_revision(item)[0], AFTER_PUBLISH, view=op.view,
                                          label_signal=False)[0]["z_panel"] for item in support}
        finally:
            connection.set_trace_callback(None)
    assert got == expected
    assert sum(value["available"] for value in got.values()) == len(published)
    assert len(reads) == 1, reads
