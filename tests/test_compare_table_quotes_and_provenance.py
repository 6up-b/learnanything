"""A compare table's source quotes are veiled while a check is open (WB3-4), and a row whose prompt has no
provenance is never taken for the learner's words (WB3-5).

Before, ``veil_compare_table_for_check`` had no caller: ``pad.get`` returned the table's quotes during a check, and
only the desk's default hold kept them out of sight. A row without ``prompt_provenance`` was stored as ``learner``
and its prompt emitted as the learner's own text.
"""
from __future__ import annotations

from typing import Any

import learnloop_sidecar.handlers  # noqa: F401 -- populate METHOD_REGISTRY
from learnloop.db.stores import check_administrations as check_store
from learnloop.pads import compare_table as ct
from learnloop.pads.emission import compare_table_learner_text
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.desk_helpers import seed_reading
from tests.inline_hold_helpers import hold_open
from tests.reader_rd4_helpers import PAD, create_pad, pad_vault

QUOTE = "Mean-field factorizes q(Z)."
OTHER = "Factorized q ignores posterior covariance."


def _call(ctx: SidecarContext, name: str, params: dict[str, Any]) -> dict[str, Any]:
    spec = METHOD_REGISTRY[name]
    return spec.handler(ctx, spec.params_model.model_validate(params))


def _table(tmp_path):
    ctx, repository, _batches = _table_with_batches(tmp_path)
    return ctx, repository


def _table_with_batches(tmp_path):
    paths, repository, batches = pad_vault(tmp_path)
    seed_reading(repository, source_id="src_bishop", revision_id="rev_b", extraction_id="ext_bishop",
                 spans=["s10"], texts={"s10": QUOTE})
    seed_reading(repository, source_id="src_murphy", revision_id="rev_m", extraction_id="ext_murphy",
                 spans=["s20"], texts={"s20": OTHER})
    create_pad(batches)
    ct.create_from_compare(
        repository, pad_id=PAD, block_id="ct1", title="VI",
        columns=[
            {"col_id": "src_1", "kind": "source", "extraction_id": "ext_bishop", "title": "Bishop"},
            {"col_id": "src_2", "kind": "source", "extraction_id": "ext_murphy", "title": "Murphy"},
        ],
        rows=[{"row_id": "r1", "prompt": "Factorization", "prompt_provenance": "learner", "cells": {
            "src_1": {"quote": QUOTE, "summary": "Product form", "span_id": "s10"},
            "src_2": {"quote": OTHER, "summary": "Drops covariance", "span_id": "s20"},
            "you": {"body_md": "Both assume independence."},
        }}],
    )
    ctx = SidecarContext()
    ctx.load(paths.root)
    return ctx, repository, batches


def _veil_bishop(repository) -> str:
    token = hold_open(repository, "commit_vi")
    with repository.connection() as connection:
        check_store.insert_veil_set(
            connection, veil_set_id="vs1", token=token, commitment_id="commit_vi", kind="begin", method="test",
            veiled=[{"extraction_id": "ext_bishop", "span_id": "s10"}], opened=[], now="2026-01-01T00:00:00Z",
        )
        connection.commit()
    return token


def _close(repository, token: str) -> None:
    with repository.connection() as connection:
        check_store.close(connection, token, state="abandoned", now="2026-01-01T00:05:00Z")
        connection.commit()


def _stored_cells(repository) -> dict[str, Any]:
    from learnloop.db.stores import pad_reads

    with repository.connection() as connection:
        return pad_reads.head(connection, "ct1")["payload"]["rows"][0]["cells"]


def _table_cells(ctx: SidecarContext) -> dict[str, Any]:
    view = _call(ctx, "pad.get", {"padId": PAD})
    block = next(block for block in view["blocks"] if block["blockId"] == "ct1")
    return block["payload"]["rows"][0]["cells"]


def test_pad_get_veils_the_quote_a_check_veils_and_only_that_one(tmp_path):
    ctx, repository = _table(tmp_path)
    token = hold_open(repository, "commit_vi")
    with repository.connection() as connection:
        check_store.insert_veil_set(
            connection, veil_set_id="vs1", token=token, commitment_id="commit_vi", kind="begin", method="test",
            veiled=[{"extraction_id": "ext_bishop", "span_id": "s10"}], opened=[], now="2026-01-01T00:00:00Z",
        )
        connection.commit()

    cells = _table_cells(ctx)

    assert cells["src_1"]["veiled"] is True
    assert QUOTE not in str(cells)
    assert cells["src_2"]["quote"] == OTHER
    assert cells["you"]["body_md"] == "Both assume independence."


def test_with_no_check_open_pad_get_shows_the_quotes(tmp_path):
    ctx, _repository = _table(tmp_path)

    cells = _table_cells(ctx)

    assert cells["src_1"]["quote"] == QUOTE


def test_a_row_without_provenance_is_not_the_learners_words(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    create_pad(batches)

    created = ct.create_from_compare(
        repository, pad_id=PAD, block_id="ct1", title="VI",
        columns=[{"col_id": "src_1", "kind": "source", "extraction_id": "ext_bishop", "title": "Bishop"}],
        rows=[{"row_id": "r1", "prompt": "A prompt nobody said who wrote", "cells": {}}],
    )

    assert created["payload"]["rows"][0]["prompt_provenance"] == "unknown"
    assert "A prompt nobody said who wrote" not in compare_table_learner_text(created["payload"])


def test_an_added_row_without_provenance_is_unknown(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    create_pad(batches)
    created = ct.create_from_compare(
        repository, pad_id=PAD, block_id="ct1", title="VI",
        columns=[{"col_id": "src_1", "kind": "source", "extraction_id": "ext_bishop", "title": "Bishop"}], rows=[],
    )

    added = ct.add_row(repository, pad_id=PAD, block_id="ct1", expected_head=created["version_id"],
                       prompt="Where does it fail?")

    assert added["payload"]["rows"][0]["prompt_provenance"] == "unknown"
    assert "Where does it fail?" not in compare_table_learner_text(added["payload"])


def test_a_cell_refreshed_during_the_check_comes_back_veiled(tmp_path):
    ctx, repository = _table(tmp_path)
    head = _call(ctx, "pad.get", {"padId": PAD})["blocks"][0]["headVersionId"]
    token = hold_open(repository, "commit_vi")
    with repository.connection() as connection:
        check_store.insert_veil_set(
            connection, veil_set_id="vs1", token=token, commitment_id="commit_vi", kind="begin", method="test",
            veiled=[{"extraction_id": "ext_bishop"}], opened=[], now="2026-01-01T00:00:00Z",
        )
        connection.commit()

    reply = _call(ctx, "pad.compare_table.refresh_cell", {
        "padId": PAD, "blockId": "ct1", "expectedHead": head, "rowId": "r1", "colId": "src_1",
        "cellData": {"quote": "A fresh quote from the veiled book.", "summary": "fresh", "span_id": "s10"},
    })

    assert reply["cell"]["veiled"] is True
    assert "A fresh quote" not in str(reply)


def test_the_learners_cell_written_after_a_veiled_view_keeps_the_source_cells(tmp_path):
    # The desk read the table while the check was open (veiled), the check closed, then the learner typed in their
    # own column: the stored table keeps the book's quote, never the veil the client's copy carried.
    ctx, repository, batches = _table_with_batches(tmp_path)
    token = _veil_bishop(repository)
    veiled_view = next(b for b in _call(ctx, "pad.get", {"padId": PAD})["blocks"] if b["blockId"] == "ct1")
    _close(repository, token)

    reply = batches.pad(PAD, {"op": "set_table_cell", "block_id": "ct1", "row_id": "r1", "col_id": "you",
                              "body_md": "Both factorize, and both lose covariance."})

    assert reply["results"][0]["status"] == "ok"
    cells = _stored_cells(repository)
    assert cells["src_1"]["quote"] == QUOTE and cells["src_1"].get("veiled") is not True
    assert cells["you"]["body_md"] == "Both factorize, and both lose covariance."
    assert veiled_view["payload"]["rows"][0]["cells"]["src_1"]["veiled"] is True


def test_a_whole_table_written_back_from_a_veiled_view_is_refused(tmp_path):
    ctx, repository, batches = _table_with_batches(tmp_path)
    token = _veil_bishop(repository)
    veiled_view = next(b for b in _call(ctx, "pad.get", {"padId": PAD})["blocks"] if b["blockId"] == "ct1")
    _close(repository, token)
    payload = veiled_view["payload"]
    payload["rows"][0]["cells"]["you"]["body_md"] = "typed over the veiled copy"

    reply = batches.pad(PAD, {"op": "edit_block", "block_id": "ct1", "expected_head": veiled_view["headVersionId"],
                              "payload": payload})

    assert reply["results"][0]["status"] != "ok"
    assert _stored_cells(repository)["src_1"]["quote"] == QUOTE


def test_only_the_learners_own_column_is_patched(tmp_path):
    _ctx, repository, batches = _table_with_batches(tmp_path)

    reply = batches.pad(PAD, {"op": "set_table_cell", "block_id": "ct1", "row_id": "r1", "col_id": "src_1",
                              "body_md": "rewriting the book"})

    assert reply["results"][0]["status"] != "ok"
    assert _stored_cells(repository)["src_1"]["quote"] == QUOTE


def test_export_veils_what_pad_get_veils_in_both_formats(tmp_path):
    ctx, repository = _table(tmp_path)
    token = _veil_bishop(repository)

    for fmt in ("markdown", "org"):
        exported = _call(ctx, "pad.export_markdown", {"padId": PAD, "format": fmt})["content"]
        assert QUOTE not in exported and "Product form" not in exported
        assert "Drops covariance" in exported
    _close(repository, token)
    assert "Product form" in _call(ctx, "pad.export_markdown", {"padId": PAD, "format": "markdown"})["content"]


def _pad_blocks(repository) -> list[dict[str, Any]]:
    from learnloop.db.stores import pad_reads

    with repository.connection() as connection:
        return [block for block in pad_reads.heads(connection, PAD) if not block["tombstone"]]


def _versions(repository) -> list[tuple]:
    with repository.connection() as connection:
        return [tuple(row) for row in connection.execute(
            "SELECT version_id, block_id, supersedes_id, body_md, payload_json FROM pad_block_versions ORDER BY version_id")]


def _cell(block_row: str, body_md: str, expected: str | None) -> dict[str, Any]:
    op = {"op": "set_table_cell", "block_id": "ct1", "row_id": block_row, "col_id": "you", "body_md": body_md}
    return op if expected is None else {**op, "expected_body_md": expected}


def test_two_windows_writing_one_cell_the_later_is_refused_with_the_newer_words_and_nothing_is_stored(tmp_path):
    _ctx, repository, batches = _table_with_batches(tmp_path)
    seen = "Both assume independence."
    batches.pad(PAD, _cell("r1", "Window A: both factorize.", seen))
    before = _versions(repository)

    stale = batches.pad(PAD, _cell("r1", "Window B: both drop covariance.", seen))

    # Nothing stored, no block made beside the table: B's words stay in B's editor, and the reply says what A wrote.
    assert stale["results"][0]["status"] == "conflict"
    assert stale["results"][0]["current"]["body_md"] == "Window A: both factorize."
    assert _versions(repository) == before
    assert [block["block_id"] for block in _pad_blocks(repository)] == ["ct1"]
    # B saves again after seeing A's words: that save names them as its base and lands.
    again = batches.pad(PAD, _cell("r1", "Window B: both drop covariance.", "Window A: both factorize."))
    assert again["results"][0]["status"] == "ok"
    assert _stored_cells(repository)["you"]["body_md"] == "Window B: both drop covariance."


def test_two_windows_writing_different_cells_both_land(tmp_path):
    _ctx, repository, batches = _table_with_batches(tmp_path)
    head = _pad_blocks(repository)[0]["version_id"]
    ct.add_row(repository, pad_id=PAD, block_id="ct1", expected_head=head, prompt="Covariance",
               prompt_provenance="learner", row_id="r2")

    first = batches.pad(PAD, _cell("r1", "Window A on factorization.", "Both assume independence."))
    second = batches.pad(PAD, _cell("r2", "Window B on covariance.", ""))

    assert first["results"][0]["status"] == "ok" and second["results"][0]["status"] == "ok"
    with repository.connection() as connection:
        from learnloop.db.stores import pad_reads

        rows = {row["row_id"]: row["cells"]["you"]["body_md"] for row in pad_reads.head(connection, "ct1")["payload"]["rows"]}
    assert rows == {"r1": "Window A on factorization.", "r2": "Window B on covariance."}