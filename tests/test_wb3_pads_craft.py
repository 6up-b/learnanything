"""Workstream 3 (WB3 WC1–WC6) backend tests: accumulating scratchpads & workbench craft."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from learnloop.algorithm_versions import SUCCESSOR_CHAIN, WB3_ALGORITHM_VERSION, wb3_on
from learnloop.db.stores import learner_gaps as gap_store
from learnloop.db.stores import pad_reads as reads
from learnloop.desks.protocol import OpConflict
from learnloop.pads import compare_table as ct
from learnloop.pads import emission, export, lenses, salience, speech, sync
from learnloop.pads.blocks import PadOp, apply_pad_ops, pad_view
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers import pads_v3
from learnloop_sidecar.registry import METHOD_REGISTRY
from tests.desk_helpers import seed_reading
from tests.helpers import set_algorithm_version
from tests.reader_rd4_helpers import PAD, create_pad, edit, insert, pad_jobs, pad_vault, vault


class StepClock:
    def __init__(self, start: str = "2026-11-25T10:00:00Z") -> None:
        self.current = datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(timezone.utc)

    def now(self) -> datetime:
        return self.current

    def advance(self, seconds: int = 10) -> datetime:
        self.current = self.current + timedelta(seconds=seconds)
        return self.current


# -- WC1: Living compare_table, anchor sync, veiling, emission firewall --------------------------------------


def test_compare_table_crud_anchor_sync_and_veiling(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    seed_reading(repository, source_id="src_bishop", revision_id="rev_b", extraction_id="ext_bishop",
                 spans=["s10", "s11"], texts={"s10": "Mean-field factorizes q(Z).", "s11": "ELBO lower bound."})
    seed_reading(repository, source_id="src_murphy", revision_id="rev_m", extraction_id="ext_murphy",
                 spans=["s20"], texts={"s20": "Factorized q ignores posterior covariance."})
    create_pad(batches)

    created = ct.create_from_compare(
        repository,
        pad_id=PAD,
        block_id="ct1",
        title="Variational Inference",
        columns=[
            {"col_id": "src_1", "kind": "source", "extraction_id": "ext_bishop", "title": "Bishop §10.1"},
            {"col_id": "src_2", "kind": "source", "extraction_id": "ext_murphy", "title": "Murphy §21.2"},
        ],
        rows=[
            {
                "row_id": "r1",
                "prompt": "Factorization assumption",
                "prompt_provenance": "learner",
                "cells": {
                    "src_1": {"quote": "Mean-field factorizes q(Z).", "summary": "Product form", "span_id": "s10"},
                    "src_2": {"quote": "Factorized q ignores posterior covariance.", "summary": "Drops covariance", "span_id": "s20"},
                    "you": {"body_md": "Both assume independence across latent blocks."},
                },
            }
        ],
    )
    assert created["block_id"] == "ct1"
    assert any(c["kind"] == "learner" and c["col_id"] == "you" for c in created["payload"]["columns"])
    assert sorted(created["anchors_synced"]["linked"]) == [["ext_bishop", "s10"], ["ext_murphy", "s20"]]

    # + book appends a third source column without mutating › you or earlier columns
    added_src = ct.add_source(
        repository,
        pad_id=PAD,
        block_id="ct1",
        expected_head=created["version_id"],
        extraction_id="ext_blei",
        title="Blei 2017",
        col_id="src_3",
        cells_by_row={"r1": {"quote": "Mean-field family q(z) = prod q_j(z_j).", "summary": "Coord ascent", "span_id": "s30"}},
    )
    assert added_src["col_id"] == "src_3"
    assert added_src["payload"]["rows"][0]["cells"]["you"]["body_md"] == "Both assume independence across latent blocks."
    assert ["ext_blei", "s30"] in added_src["anchors_synced"]["linked"]

    # + point appends a new row without touching r1
    added_row = ct.add_row(
        repository,
        pad_id=PAD,
        block_id="ct1",
        expected_head=added_src["version_id"],
        prompt="Multimodality failure mode",
        prompt_provenance="learner",
        row_id="r2",
        cells={
            "src_1": {"quote": "ELBO lower bound.", "summary": "Zero-forcing KL", "span_id": "s11"},
            "you": {"body_md": "Locks onto one mode."},
        },
    )
    assert len(added_row["payload"]["rows"]) == 2
    assert ["ext_bishop", "s11"] in added_row["anchors_synced"]["linked"]

    # ↻ refresh_cell regenerates only (r1, src_1)
    refreshed = ct.refresh_cell(
        repository,
        pad_id=PAD,
        block_id="ct1",
        expected_head=added_row["version_id"],
        row_id="r1",
        col_id="src_1",
        cell_data={"quote": "Updated Bishop quote.", "summary": "Refreshed summary", "span_id": "s10"},
    )
    assert refreshed["payload"]["rows"][0]["cells"]["src_1"]["summary"] == "Refreshed summary"
    assert refreshed["payload"]["rows"][0]["cells"]["src_2"]["summary"] == "Drops covariance"
    assert refreshed["payload"]["rows"][0]["cells"]["you"]["body_md"] == "Both assume independence across latent blocks."

    # Cold-check veil masks overlapping cells and leaves non-overlapping cells visible
    veiled = ct.veil_compare_table_for_check(refreshed["payload"], [("ext_bishop", "s10")])
    assert veiled["rows"][0]["cells"]["src_1"]["veiled"] is True
    assert veiled["rows"][0]["cells"]["src_1"]["quote"] == ""
    assert veiled["rows"][0]["cells"]["src_1"]["summary"] == ct.VEILED_PLACEHOLDER
    assert veiled["rows"][0]["cells"]["src_2"].get("veiled") is not True
    assert veiled["rows"][0]["cells"]["src_2"]["quote"] == "Factorized q ignores posterior covariance."
    assert veiled["rows"][0]["cells"]["you"]["body_md"] == "Both assume independence across latent blocks."


def test_compare_table_emission_firewall_only_emits_learner_you_and_prompts(tmp_path):
    paths, repository, batches = pad_vault(tmp_path)
    assert wb3_on(vault(paths).config) is True
    create_pad(batches)

    # Table with ONLY source quotes and model-authored row prompt -> emits NOTHING!
    t_sources_only = ct.create_from_compare(
        repository,
        pad_id=PAD,
        block_id="ct_src",
        columns=[{"col_id": "src_1", "kind": "source", "extraction_id": "ext_1", "title": "Book A"}],
        rows=[{
            "row_id": "r1",
            "prompt": "Model generated row heading",
            "prompt_provenance": "model",
            "cells": {
                "src_1": {"quote": "Secret source theorem statement.", "summary": "Model summary here", "span_id": "s1"},
                "you": {"body_md": "   "},
            },
        }],
    )
    assert emission.settle_blocks(vault(paths), repository, ["ct_src"]).queued == []
    assert pad_jobs(repository) == {}

    # Table with learner prompt + › you synthesis -> emits ONLY learner text, never source quote or model summary
    t_learner = ct.create_from_compare(
        repository,
        pad_id=PAD,
        block_id="ct_you",
        version_id="v_ct1",
        columns=[{"col_id": "src_1", "kind": "source", "extraction_id": "ext_1", "title": "Book A"}],
        rows=[{
            "row_id": "r1",
            "prompt": "Why does KL reverse modes?",
            "prompt_provenance": "learner",
            "cells": {
                "src_1": {"quote": "Reverse KL penalizes mass where p is zero.", "summary": "Zero-forcing", "span_id": "s1"},
                "you": {"body_md": "Because log(q/p) explodes when p approaches zero."},
            },
        }],
    )
    settled = emission.settle_blocks(vault(paths), repository, [t_learner["block_id"]])
    assert settled.queued == ["v_ct1"]
    with repository.connection() as conn:
        snap = gap_store.job_for_source(conn, "pad_text", "v_ct1")["payload"][gap_store.PAD_TEXT_SNAPSHOT]
    assert "Why does KL reverse modes?" in snap["text"]
    assert "Because log(q/p) explodes when p approaches zero." in snap["text"]
    assert "Reverse KL penalizes mass" not in snap["text"]
    assert "Zero-forcing" not in snap["text"]

    # Adding a source column without changing › you does NOT supersede or re-emit!
    ct.add_source(
        repository,
        pad_id=PAD,
        block_id="ct_you",
        expected_head="v_ct1",
        extraction_id="ext_2",
        title="Book B",
    )
    assert emission.settle_blocks(vault(paths), repository, ["ct_you"]).queued == []
    assert pad_jobs(repository) == {"v_ct1": "queued"}

    # Below WB3 tag, compare_table emits nothing
    prev_tag = SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(WB3_ALGORITHM_VERSION) - 1]
    set_algorithm_version(paths, prev_tag)
    ct.create_from_compare(
        repository,
        pad_id=PAD,
        block_id="ct_pre",
        version_id="v_pre",
        columns=[{"col_id": "you", "kind": "learner", "title": "you"}],
        rows=[{"row_id": "r1", "prompt": "Q", "prompt_provenance": "learner", "cells": {"you": {"body_md": "My words"}}}],
    )
    assert emission.settle_blocks(vault(paths), repository, ["ct_pre"]).queued == []
    assert t_sources_only["block_id"] == "ct_src"


# -- WC3: Spoken explain-back transcription, emission & explicit teach-back exit -----------------------------


def test_spoken_transcription_emission_and_teach_back_submission(tmp_path):
    paths, repository, batches = pad_vault(tmp_path)
    create_pad(batches)
    transcriber = speech.DeterministicTranscriber(fixed_text="An orthogonal matrix preserves inner products and norms.")

    created = speech.transcribe_to_spoken_block(
        repository,
        pad_id=PAD,
        block_id="sp1",
        version_id="v_sp1",
        audio_bytes=b"fake-pcm-bytes",
        duration_seconds=24.5,
        transcriber=transcriber,
    )
    assert created["kind"] == "spoken"
    assert created["provenance"] == "spoken_transcription"
    assert len(transcriber.calls) == 1

    # Passive default: emits into pad_text marked transcribed=True (Tier-2, never graded)
    settled = emission.settle_blocks(vault(paths), repository, ["sp1"])
    assert settled.queued == ["v_sp1"]
    with repository.connection() as conn:
        snap = gap_store.job_for_source(conn, "pad_text", "v_sp1")["payload"][gap_store.PAD_TEXT_SNAPSHOT]
    assert snap["transcribed"] is True
    assert snap["block_kind"] == "spoken"
    assert "orthogonal matrix" in snap["text"]

    # Editing spoken block sets provenance -> learner_correction and supersedes old job
    batches.pad(PAD, edit("sp1", "v_sp1", "An orthogonal matrix preserves dot products and lengths.", "v_sp2"))
    with repository.connection() as conn:
        head = reads.head(conn, "sp1")
    assert head["provenance"] == "learner_correction"
    emission.settle_blocks(vault(paths), repository, ["sp1"])
    assert pad_jobs(repository) == {"v_sp1": "skipped", "v_sp2": "queued"}

    # Explicit teach-back submission via pads/submission.py
    handed: list[tuple[str, str]] = []
    sub = speech.submit_spoken_as_teach_back(
        repository,
        submission_id="sub_sp_1",
        block_id="sp1",
        version_id="v_sp2",
        practice_item_id="item_tb_1",
        session_id="sess_1",
        hand_off=lambda prep, tb_id: handed.append((prep.text, tb_id)) or {"ok": True},
    )
    assert sub["duplicate"] is False
    assert sub["submission"]["submitted_as"] == "teach_back"
    assert len(handed) == 1
    assert handed[0][0] == "An orthogonal matrix preserves dot products and lengths."

    # Idempotent retry hands nothing over a second time
    retry = speech.submit_spoken_as_teach_back(
        repository,
        submission_id="sub_sp_1",
        block_id="sp1",
        version_id="v_sp2",
        practice_item_id="item_tb_1",
        session_id="sess_1",
        hand_off=lambda prep, tb_id: handed.append((prep.text, tb_id)),
    )
    assert retry["duplicate"] is True
    assert len(handed) == 1


# -- WC2: Marimo-style stale upstream detection --------------------------------------------------------------


def test_depends_on_block_ids_stale_detection_and_acknowledgement(tmp_path):
    from pydantic import TypeAdapter

    _paths, repository, batches = pad_vault(tmp_path)
    clock = StepClock("2026-11-25T10:00:00Z")
    create_pad(batches)
    adapter = TypeAdapter(PadOp)

    def send(*ops):
        batches.seq += 1
        return apply_pad_ops(
            repository,
            client_id=batches.client_id,
            seq=batches.seq,
            pad_id=PAD,
            ops=[adapter.validate_python(op) for op in ops],
            clock=clock,
        )

    send(insert("b_up", "Assume f is convex.", version_id="v_up1"))
    clock.advance(10)
    send(insert("b_down", "Therefore any local minimum is global.", version_id="v_dn1",
                position="a1", payload={"depends_on_block_ids": ["b_up"]}))

    # Initially fresh
    blocks = {b["block_id"]: b for b in pad_view(repository, PAD)["blocks"]}
    assert blocks["b_down"]["stale_upstream"] == []

    # Edit upstream block at a later timestamp -> downstream becomes stale!
    clock.advance(30)
    send(edit("b_up", "v_up1", "Assume f is strictly convex.", "v_up2"))
    blocks = {b["block_id"]: b for b in pad_view(repository, PAD)["blocks"]}
    assert len(blocks["b_down"]["stale_upstream"]) == 1
    assert blocks["b_down"]["stale_upstream"][0]["block_id"] == "b_up"
    assert blocks["b_down"]["stale_upstream"][0]["updated_at"] == blocks["b_up"]["updated_at"]

    # Marking still valid via acknowledged_upstream_versions clears stale pill
    clock.advance(5)
    send({
        "op": "edit_block", "block_id": "b_down", "expected_head": "v_dn1", "version_id": "v_dn2",
        "payload": {"depends_on_block_ids": ["b_up"], "acknowledged_upstream_versions": {"b_up": "v_up2"}},
    })
    blocks = {b["block_id"]: b for b in pad_view(repository, PAD)["blocks"]}
    assert blocks["b_down"]["stale_upstream"] == []


# -- WC5: Atomic Turn Into (TransformBlock) & Cross-desk pad_block_syncs -------------------------------------


def test_transform_block_preserves_lineage_and_anchors(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    seed_reading(repository, source_id="src_1", revision_id="rev_1", extraction_id="ext_1",
                 spans=["s1"], texts={"s1": "Cauchy-Schwarz inequality."})
    create_pad(batches)

    batches.pad(
        PAD,
        insert("b1", "Wait, why does equality hold iff vectors are collinear?", version_id="v1"),
        {"op": "link_anchor", "block_id": "b1", "extraction_id": "ext_1", "span_id": "s1",
         "expected_anchor_head": None},
    )
    reply = batches.pad(PAD, {
        "op": "transform_block",
        "block_id": "b1",
        "expected_head": "v1",
        "target_kind": "cell",
        "version_id": "v2",
        "body_md": "import numpy as np\nu = np.array([1, 2])\nv = 2 * u\nassert np.isclose(abs(u @ v), np.linalg.norm(u) * np.linalg.norm(v))",
    })
    assert reply["results"][0] == {"status": "ok", "head_version_id": "v2", "kind": "cell"}

    with repository.connection() as conn:
        chain = reads.chain(conn, "b1")
    assert [v["version_id"] for v in chain] == ["v1", "v2"]
    assert chain[1]["supersedes_id"] == "v1"
    assert chain[1]["kind"] == "cell"
    assert chain[1]["payload"]["transform_history"][-1]["from_kind"] == "text"

    view = pad_view(repository, PAD)
    assert [(a["block_id"], a["extraction_id"], a["span_id"]) for a in view["anchors"]] == [("b1", "ext_1", "s1")]


def test_pad_block_syncs_edit_routing_keep_both_and_unlink(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    create_pad(batches, "pad_a", kind="named")
    create_pad(batches, "pad_b", kind="named")
    batches.pad("pad_a", insert("b_canon", "KL divergence is asymmetric.", version_id="v_c1"))

    synced = sync.create_synced_ref(
        repository,
        canonical_block_id="b_canon",
        target_pad_id="pad_b",
        ref_block_id="b_ref",
        target_desk_id="desk_b",
    )
    assert synced["canonical_block_id"] == "b_canon"
    assert synced["peer_count"] == 2

    peers = sync.list_sync_peers(repository, "b_ref")
    assert peers["canonical_block_id"] == "b_canon"
    assert len(peers["peers"]) == 1

    # Editing via pad.apply on the synced_ref in pad_b routes onto canonical b_canon!
    routed = batches.pad("pad_b", edit("b_ref", "v_c1", "KL(q||p) != KL(p||q) in general.", "v_c2"))
    assert routed["results"][0]["status"] == "ok"
    assert routed["results"][0]["canonical_block_id"] == "b_canon"
    view_a = pad_view(repository, "pad_a")
    view_b = pad_view(repository, "pad_b")
    assert view_a["blocks"][0]["body_md"] == "KL(q||p) != KL(p||q) in general."
    assert view_b["blocks"][0]["body_md"] == "KL(q||p) != KL(p||q) in general."

    # Stale edit without keep_both raises OpConflict; with keep_both preserves both!
    with pytest.raises(OpConflict):
        sync.edit_canonical_or_keep_both(
            repository, block_id="b_ref", expected_head="v_c1", body_md="Stale conflicting edit",
        )
    kb = sync.edit_canonical_or_keep_both(
        repository,
        block_id="b_ref",
        expected_head="v_c1",
        body_md="Offline edit from Quest desk",
        keep_both={"block_id": "b_kb", "version_id": "v_kb", "label": "from Quest desk"},
    )
    assert kb["status"] == "kept_both"
    assert kb["kept_both"]["block_id"] == "b_kb"
    blocks_a = {b["block_id"]: b for b in pad_view(repository, "pad_a")["blocks"]}
    assert blocks_a["b_canon"]["body_md"] == "KL(q||p) != KL(p||q) in general."
    assert blocks_a["b_kb"]["body_md"] == "Offline edit from Quest desk"

    # Unlink keeps a standalone editable copy in pad_b
    unlinked = sync.unlink_sync(repository, sync_id=synced["sync_id"], preserve_local_copy=True)
    assert unlinked["kept_local_copy"] is True
    assert sync.list_sync_peers(repository, "b_canon")["peers"] == []
    assert pad_view(repository, "pad_b")["blocks"][0]["kind"] == "text"


# -- WC6: Built-in lenses, custom save & ThinkFlow zero-LLM pattern extraction -------------------------------


def test_lenses_and_thinkflow_pattern_detection(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    initial = lenses.list_lenses(repository)
    slugs = {item["slug"] for item in initial}
    assert {"dissect-proof", "paper-to-code"}.issubset(slugs)

    # Create 3 distinct pads repeating [Notation -> Assumptions -> Edge Case]
    for idx in range(1, 4):
        pid = f"pad_p{idx}"
        create_pad(batches, pid, kind="named")
        batches.pad(
            pid,
            insert(f"b{idx}_1", "## Notation\nDefine X and Y", position="a0"),
            insert(f"b{idx}_2", "## Assumptions\nBounded variance", position="a1"),
            insert(f"b{idx}_3", "## Edge Case\nWhat if n = 1?", position="a2"),
        )

    patterns = lenses.detect_repeated_patterns(repository, min_pads=3, min_length=3)
    assert len(patterns) == 1
    pat = patterns[0]
    assert pat["pad_count"] == 3
    assert pat["labels"] == ["Notation", "Assumptions", "Edge Case"]

    # Save extracted pattern as personal lens -> no longer re-suggested!
    saved = lenses.save_lens(
        repository,
        slug="/my-proof-check",
        title="My Proof Check",
        stages=pat["stages"],
        origin="extracted",
    )
    assert saved["slug"] == "my-proof-check"
    assert any(item["slug"] == "my-proof-check" for item in lenses.list_lenses(repository))
    assert lenses.detect_repeated_patterns(repository, min_pads=3, min_length=3) == []


# -- WC1: Distilled Markdown / Org export with learnloop:// deep links ---------------------------------------


def test_distilled_export_strips_noise_and_emits_deep_links(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    create_pad(batches, PAD, kind="named")
    batches.pad(
        PAD,
        insert("b_keep", "Eigenvalues of a symmetric matrix are real.", position="a0"),
        {"op": "link_anchor", "block_id": "b_keep", "extraction_id": "ext_lin", "span_id": "s42",
         "expected_anchor_head": None},
        insert("b_scratch", "tmp scratch doodle", position="a1", payload={"scratch": True}),
        insert("b_prop", "unresolved proposal", position="a2", payload={"unresolved_proposal": True}),
        insert("b_del", "will be removed", version_id="v_del", position="a3"),
        {"op": "remove_block", "block_id": "b_del", "expected_head": "v_del"},
    )

    md = export.export_distilled_pad(repository, PAD, format="markdown")
    assert md["block_count"] == 1
    assert md["stripped_count"] == 3
    assert "Eigenvalues of a symmetric matrix are real." in md["content"]
    assert "tmp scratch doodle" not in md["content"]
    assert "unresolved proposal" not in md["content"]
    assert "will be removed" not in md["content"]
    assert f"learnloop://pad/{PAD}/b_keep" in md["content"]
    assert "learnloop://source/ext_lin/s42" in md["content"]

    org = export.export_distilled_pad(repository, PAD, format="org")
    assert "#+TITLE:" in org["content"]
    assert f"[[learnloop://pad/{PAD}/b_keep][block]]" in org["content"]
    assert "[[learnloop://source/ext_lin/s42]" in org["content"]


# -- WC4: Zero-typing Salience Clicker (*) pre-funnel --------------------------------------------------------


def test_salience_clicker_drop_list_and_promotions(tmp_path):
    _paths, repository, batches = pad_vault(tmp_path)
    seed_reading(repository, source_id="src_1", revision_id="rev_1", extraction_id="ext_1",
                 spans=["s1", "s2", "s3"],
                 texts={"s1": "Jensen inequality bounds log E[X].",
                        "s2": "Conjugate priors keep posteriors closed-form.",
                        "s3": "Minor footnote."})
    create_pad(batches)

    m1 = salience.drop_salience_mark(
        repository, source_id="src_1", extraction_id="ext_1", span_id="s1",
        desk_id="d1", session_id="sess_1", client_idempotency_key="sal_key_1",
    )
    m1_dup = salience.drop_salience_mark(
        repository, source_id="src_1", extraction_id="ext_1", span_id="s1",
        desk_id="d1", session_id="sess_1", client_idempotency_key="sal_key_1",
    )
    assert m1["created"] is True and m1_dup["created"] is False and m1_dup["annotation_id"] == m1["annotation_id"]

    m2 = salience.drop_salience_mark(
        repository, source_id="src_1", extraction_id="ext_1", span_id="s2", desk_id="d1", session_id="sess_1",
    )
    m3 = salience.drop_salience_mark(
        repository, source_id="src_1", extraction_id="ext_1", span_id="s3", desk_id="d1", session_id="sess_1",
    )

    listed = salience.list_session_salience_marks(repository, desk_id="d1", session_id="sess_1")
    assert [m["annotation_id"] for m in listed] == [m1["annotation_id"], m2["annotation_id"], m3["annotation_id"]]

    # [c] carry -> carried_questions
    promoted_c = salience.promote_salience_to_carried(repository, annotation_id=m1["annotation_id"], desk_id="d1")
    assert promoted_c["carried"]["anchor"]["span_id"] == "s1"

    # [p] lift -> pad source_quote + anchor
    promoted_p = salience.promote_salience_to_pad(repository, annotation_id=m2["annotation_id"], pad_id=PAD)
    view = pad_view(repository, PAD)
    assert any(b["block_id"] == promoted_p["block_id"] and b["kind"] == "source_quote" for b in view["blocks"])
    assert any(a["block_id"] == promoted_p["block_id"] and a["span_id"] == "s2" for a in view["anchors"])

    # [space] leave -> silent dismissal
    salience.dismiss_salience_mark(repository, annotation_id=m3["annotation_id"])
    assert salience.list_session_salience_marks(repository, desk_id="d1", session_id="sess_1") == []


# -- WC6: Ephemeral sandbox eval & sidecar handler registration ----------------------------------------------


def test_sandbox_eval_and_rpc_exports():
    assert set(pads_v3.PADS_V3_PHONE_RPCS) == {"pad.spoken.transcribe"}
    for rpc in pads_v3.PADS_V3_RPCS:
        assert rpc in METHOD_REGISTRY

    out = pads_v3.eval_sandbox_code("import numpy as np\nx = np.array([1, 2, 3])\nint(x.sum())")
    assert out["ok"] is True
    assert out["result_repr"] == "6"
    assert "x" in out["variables"]

    sym_out = pads_v3.eval_sandbox_code("import sympy as sp\nx = sp.Symbol('x')\nsp.diff(x**3, x)")
    assert sym_out["ok"] is True
    assert sym_out["result_repr"] == "3*x**2"

    with pytest.raises(SidecarError) as exc_info:
        pads_v3.eval_sandbox_code("import os\nos.listdir('.')")
    assert exc_info.value.code == "sandbox_forbidden"

    with pytest.raises(SidecarError) as dunder_exc:
        pads_v3.eval_sandbox_code("().__class__.__bases__")
    assert dunder_exc.value.code == "sandbox_forbidden"

    timed = pads_v3.eval_sandbox_code("while True:\n    pass", timeout_seconds=0.3)
    assert timed["ok"] is False
    assert "timed out" in (timed["error"] or "").lower()
