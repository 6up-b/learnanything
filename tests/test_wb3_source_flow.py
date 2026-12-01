"""Tests for WB3 Workstream 2: In-Text Flow Instruments & wigglystuff FormulaDAG (FI1–FI6)."""

from __future__ import annotations

import time
from typing import Any

import pytest

from learnloop.clock import FrozenClock
from learnloop.db.repositories import Repository
from learnloop.db.stores import check_administrations as check_store
from learnloop.ingest.ir import DocumentBlock, DocumentIR, DocumentUnit, ExtractionHealth
from learnloop.reader import flow_scaffolds as FS
from learnloop.reader import formula_dag as FD
from learnloop.vault.loader import load_vault
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.handlers import source_flow as SFH
from tests.helpers import NOW, create_basic_vault
from tests.source_inventory_helpers import _persist, _register_revision

CLOCK = FrozenClock(NOW)


def _seed_math_source(tmp_path) -> tuple[Any, Repository, list[DocumentBlock]]:
    paths = create_basic_vault(tmp_path / "vault")
    repo = Repository(paths.sqlite_path)
    _register_revision(repo, source_id="src_vi", revision_id="rev_vi")
    blocks = [
        DocumentBlock.build(
            span_id="sp_hdr",
            block_type="Section",
            text="10.1 Variational Inference & ELBO",
            ordinal=0,
            page=1,
            section_path=["10.1 Variational Inference"],
        ),
        DocumentBlock.build(
            span_id="sp_def_mu",
            block_type="Text",
            text=(
                "Definition: Let $\\mu$ denote the sample mean. "
                "$$\\mu = \\frac{1}{n}\\sum_i x_i \\tag{10.1}$$"
            ),
            ordinal=1,
            page=1,
            section_path=["10.1 Variational Inference"],
        ),
        DocumentBlock.build(
            span_id="sp_assume",
            block_type="Text",
            text=(
                "Assume that the variational posterior $q(Z)$ factorizes across latent variables. "
                "Here $\\sigma^2$ represents the variance (sign: +ELBO). "
                "$$\\sigma^2 = \\frac{1}{n}\\sum_i (x_i - \\mu)^2 \\tag{10.2}$$"
            ),
            ordinal=2,
            page=1,
            section_path=["10.1 Variational Inference"],
        ),
        DocumentBlock.build(
            span_id="sp_claim",
            block_type="Text",
            text=(
                "Theorem 10.3: By Equation (10.1) and §10.1, therefore the standardized score yields "
                "$$z = \\frac{x - \\mu}{\\sqrt{\\sigma^2}} \\tag{10.3}$$"
            ),
            ordinal=3,
            page=1,
            section_path=["10.1 Variational Inference"],
        ),
        DocumentBlock.build(
            span_id="sp_limit",
            block_type="Text",
            text=(
                "However, mean-field variational inference fails when strong posterior correlations "
                "produce multimodal densities (see [Bishop 2006])."
            ),
            ordinal=4,
            page=1,
            section_path=["10.1 Variational Inference"],
        ),
    ]
    ir = DocumentIR(
        extractor="marker",
        extractor_version="1",
        units=[
            DocumentUnit(
                unit_id="sec_vi_10_1",
                label="10.1 Variational Inference",
                ordinal=0,
                semantic_hash="sha256:vi101",
                page_start=1,
                page_end=1,
                span_ids=[b.span_id for b in blocks],
            )
        ],
        blocks=blocks,
        assets=[],
        health=ExtractionHealth(),
    )
    _persist(repo, ir, revision_id="rev_vi", extraction_id="ext_vi")
    vault = load_vault(tmp_path / "vault")
    return vault, repo, blocks


def _open_cold_check_veil(
    repo: Repository,
    *,
    veiled_refs: list[dict[str, Any]],
    token: str = "adm_wb3_test",
) -> None:
    with repo.connection() as conn:
        check_store.insert_administration(
            conn,
            {
                "administration_token": token,
                "request_id": f"req_{token}",
                "commitment_id": "cmt_test_1",
                "surface": "reader_inline",
                "session_id": "sess_test_1",
                "practice_item_id": "pi_svd_define_001",
                "contract_hash": "sha256:test",
                "cold": True,
                "protection_method": "exact_match",
                "opened_at": "2026-11-25T10:00:00Z",
                "candidates": ["pi_svd_define_001"],
            },
        )
        check_store.insert_veil_set(
            conn,
            veil_set_id=f"cvs_{token}",
            token=token,
            commitment_id="cmt_test_1",
            kind="begin",
            method="exact_match",
            veiled=veiled_refs,
            opened=[],
            now="2026-11-25T10:00:00Z",
        )


# ---------------------------------------------------------------------------
# 1. Deterministic extraction, FormulaDAG layout, cycle rejection & wigglystuff
# ---------------------------------------------------------------------------


def test_deterministic_extraction_wires_symbols_and_formula_dag(tmp_path):
    _vault, _repo, blocks = _seed_math_source(tmp_path)
    out = FD.extract_symbols_and_dags_deterministic(blocks, section_id="sec_vi_10_1")

    syms = {s["normalized_key"]: s for s in out["symbols"]}
    assert "\\mu" in syms
    assert "sample mean" in syms["\\mu"]["short_gloss"].lower()
    assert syms["\\mu"]["defining_span_id"] == "sp_def_mu"
    assert syms["\\mu"]["defining_eq_label"] == "eq. (10.1)"

    assert "\\sigma^2" in syms
    assert syms["\\sigma^2"]["convention_note"] == "sign: +ELBO"
    assert syms["\\sigma^2"]["defining_eq_label"] == "eq. (10.2)"

    assert len(out["dags"]) == 1
    dag = out["dags"][0]
    assert dag["root_span_id"] == "sp_claim"
    # Topological rows: mu (row 0) -> sigma_2 (row 1) -> z (row 2)
    assert dag["formulas"]["mu"]["row"] == 0
    assert dag["formulas"]["sigma_2"]["row"] == 1
    assert dag["formulas"]["z"]["row"] == 2
    assert dag["layers"] == [["mu"], ["sigma_2"], ["z"]]
    edge_pairs = {(e["from"], e["to"]) for e in dag["edges"]}
    assert ("mu", "sigma_2") in edge_pairs
    assert ("mu", "z") in edge_pairs
    assert ("sigma_2", "z") in edge_pairs


def test_formula_dag_rejects_cycles_and_respects_min_row():
    with pytest.raises(FD.FormulaDagCycleError, match="dependency cycle"):
        FD.validate_and_layout_formula_dag(
            {
                "formulas": {
                    "a": {"tex": r"a = \use{b} + 1"},
                    "b": {"tex": r"b = \use{a} + 1"},
                }
            }
        )

    with pytest.raises(FD.FormulaDagError, match="unknown"):
        FD.validate_and_layout_formula_dag(
            {
                "formulas": {
                    "a": {"tex": r"a = \use{missing}"},
                }
            }
        )

    laid_out = FD.validate_and_layout_formula_dag(
        {
            "formulas": {
                "base": {"tex": r"\mu = 1", "row": 1, "defining_span_id": "s1"},
                "child": {"tex": r"y = \use{base} + \tangle{k}", "defining_span_id": "s2"},
            },
            "parameters": {"k": {"value": 2, "min_value": 0, "max_value": 5, "step": 0.5}},
            "notes": {"scale": "standard deviations"},
        }
    )
    assert laid_out["formulas"]["base"]["row"] == 1
    assert laid_out["formulas"]["child"]["row"] == 2
    assert laid_out["formulas"]["child"]["tangles"] == ["k"]


def test_real_wigglystuff_formula_dag_instantiation():
    dag = FD.validate_and_layout_formula_dag(
        {
            "formulas": {
                "mu": {"tex": r"\mu = \tangle{m}", "label": "Mean", "defining_span_id": "sp1"},
                "sigma": {"tex": r"\sigma = \tangle{s}", "label": "Std dev", "defining_span_id": "sp2"},
                "band": {
                    "tex": r"b = \use{mu} + \note{width}{\tangle{k}\,\use{sigma}}",
                    "label": "Upper band",
                    "defining_span_id": "sp3",
                },
            },
            "parameters": {
                "m": {"value": 10.0, "min_value": 0.0, "max_value": 20.0, "step": 1.0},
                "s": {"value": 2.0, "min_value": 0.5, "max_value": 5.0, "step": 0.5},
                "k": {"value": 1.5, "min_value": 0.0, "max_value": 3.0, "step": 0.5},
            },
            "notes": {"width": "half-width in standard deviations"},
        }
    )

    widget = FD.build_wigglystuff_formula_dag(
        dag,
        fn_map={
            "mu": lambda m: m,
            "sigma": lambda s: s,
            "band": lambda mu, sigma, k: mu + k * sigma,
        },
    )
    assert set(widget.edges) == {("mu", "band"), ("sigma", "band")}
    assert widget.upstream("band") == {"mu", "sigma"}
    assert widget.downstream("mu") == {"band"}
    assert widget.outputs["band"] == pytest.approx(13.0)


# ---------------------------------------------------------------------------
# 2. Caching & Strict Cold-Check Veil Masking (Zero Leakage)
# ---------------------------------------------------------------------------


def test_ensure_symbols_caches_and_veils_without_leakage(tmp_path):
    _vault, repo, _blocks = _seed_math_source(tmp_path)
    enrich_calls = 0

    def fake_enricher(spans, det):
        nonlocal enrich_calls
        enrich_calls += 1
        return det

    first = FD.ensure_section_symbols_and_dags(
        repo, "ext_vi", "sec_vi_10_1", llm_enricher=fake_enricher, clock=CLOCK
    )
    assert first["cached"] is False
    assert enrich_calls == 1
    assert len(first["symbols"]) >= 3
    assert len(first["dags"]) == 1

    # Second call hits cache and NEVER calls llm_enricher again.
    second = FD.ensure_section_symbols_and_dags(
        repo, "ext_vi", "sec_vi_10_1", llm_enricher=fake_enricher, clock=CLOCK
    )
    assert second["cached"] is True
    assert enrich_calls == 1

    # Open an active cold check veiling sp_def_mu (defining span of \mu).
    _open_cold_check_veil(repo, veiled_refs=[{"extraction_id": "ext_vi", "span_id": "sp_def_mu"}])

    veiled_read = FD.get_section_symbols_and_dags(repo, "ext_vi", "sec_vi_10_1")
    assert veiled_read["veil_active"] is True

    mu_sym = next(s for s in veiled_read["symbols"] if s["defining_span_id"] == "sp_def_mu")
    assert mu_sym["veiled"] is True
    assert mu_sym["symbol_latex"] == FD.VEILED_SYMBOL_PLACEHOLDER
    assert mu_sym["short_gloss"] == FD.VEILED_GLOSS_PLACEHOLDER
    assert mu_sym["defining_eq_label"] is None
    assert "sample mean" not in str(mu_sym)

    # Unprotected symbol remains readable.
    sigma_sym = next(s for s in veiled_read["symbols"] if s["defining_span_id"] == "sp_assume")
    assert sigma_sym["veiled"] is False
    assert sigma_sym["convention_note"] == "sign: +ELBO"

    # Inside the FormulaDAG, node 'mu' is masked in place with zero tex/symbol/label leakage.
    dag = veiled_read["dags"][0]
    assert dag["formulas"]["mu"]["veiled"] is True
    assert dag["formulas"]["mu"]["tex"] == ""
    assert dag["formulas"]["mu"]["symbol"] == FD.VEILED_SYMBOL_PLACEHOLDER
    assert dag["formulas"]["mu"]["label"] == FD.VEILED_GLOSS_PLACEHOLDER
    assert dag["formulas"]["sigma_2"]["veiled"] is False

    # Building wigglystuff widget from veiled payload also stays leak-free.
    widget = FD.build_wigglystuff_formula_dag(dag)
    mu_widget_node = next(f for f in widget.formulas if f["name"] == "mu")
    assert mu_widget_node["label"] == FD.VEILED_GLOSS_PLACEHOLDER
    assert "sample mean" not in str(mu_widget_node)


def test_filter_veiled_by_lo_id_and_root_span():
    dag = FD.validate_and_layout_formula_dag(
        {
            "root_span_id": "sp_root",
            "formulas": {
                "a": {"tex": r"a = 1", "label": "Secret base", "defining_span_id": "sp_a", "lo_id": "lo_secret"},
                "b": {"tex": r"b = \use{a} + 2", "label": "Derived", "defining_span_id": "sp_root", "lo_id": "lo_other"},
            },
            "notes": {"secret_note": "do not reveal"},
        }
    )
    dag["formulas"]["a"]["notes_used"] = ["secret_note"]

    prot_lo = FD.VeilProtection(active=True, veiled_lo_ids=frozenset({"lo_secret"}))
    _syms, masked = FD.filter_veiled_symbols_and_dags([], [dag], prot_lo)
    assert masked[0]["formulas"]["a"]["veiled"] is True
    assert masked[0]["formulas"]["a"]["tex"] == ""
    assert "secret_note" not in masked[0]["notes"]
    assert masked[0]["formulas"]["b"]["veiled"] is False

    # If root_span_id is veiled, the entire DAG is veiled.
    prot_root = FD.VeilProtection(active=True, veiled_span_ids=frozenset({"sp_root"}))
    _syms2, masked_root = FD.filter_veiled_symbols_and_dags([], [dag], prot_root)
    assert masked_root[0]["root_veiled"] is True
    assert all(n["veiled"] for n in masked_root[0]["formulas"].values())


# ---------------------------------------------------------------------------
# 3. PaperWeaver Bridges, Scim Facets, Fluid Peeks & CiteSee Badges
# ---------------------------------------------------------------------------


def test_paperweaver_bridge_and_scim_facets_caching_and_veiling(tmp_path):
    _vault, repo, _blocks = _seed_math_source(tmp_path)

    demo_los = [
        {
            "lo_id": "lo_em",
            "title": "Variational EM & Sample Mean",
            "summary": "Variational posterior factorization and sample mean updates",
            "extraction_id": "ext_vi",
            "span_id": "sp_def_mu",
            "section_label": "Bishop §9.4",
        }
    ]
    bridge_1 = FS.get_or_build_section_bridge(
        repo, "ext_vi", "sec_vi_10_1", demonstrated_los=demo_los, clock=CLOCK
    )
    assert bridge_1["cached"] is False
    assert bridge_1["cited_concepts"][0]["lo_id"] == "lo_em"
    assert "●" in bridge_1["bridge_md"]

    bridge_2 = FS.get_or_build_section_bridge(
        repo, "ext_vi", "sec_vi_10_1", demonstrated_los=demo_los, clock=CLOCK
    )
    assert bridge_2["cached"] is True
    assert bridge_2["scaffold_id"] == bridge_1["scaffold_id"]

    skim_1 = FS.get_or_build_skim_facets(repo, "ext_vi", "sec_vi_10_1", clock=CLOCK)
    assert skim_1["cached"] is False
    facet_kinds = {f["facet"] for f in skim_1["facets"]}
    assert {"definition", "assumption", "core_claim", "limit_or_counterexample"}.issubset(facet_kinds)

    skim_2 = FS.get_or_build_skim_facets(repo, "ext_vi", "sec_vi_10_1", clock=CLOCK)
    assert skim_2["cached"] is True
    assert skim_2["scaffold_id"] == skim_1["scaffold_id"]

    # Veil lo_em and sp_limit -> bridge masks concept, skim masks excerpt.
    _open_cold_check_veil(
        repo,
        veiled_refs=[
            {"learning_object_id": "lo_em"},
            {"extraction_id": "ext_vi", "span_id": "sp_limit"},
        ],
    )
    bridge_veiled = FS.get_or_build_section_bridge(
        repo, "ext_vi", "sec_vi_10_1", demonstrated_los=demo_los, clock=CLOCK
    )
    assert bridge_veiled["veiled"] is True
    assert bridge_veiled["cited_concepts"][0]["veiled"] is True
    assert "Variational EM" not in bridge_veiled["bridge_md"]

    skim_veiled = FS.get_or_build_skim_facets(repo, "ext_vi", "sec_vi_10_1", clock=CLOCK)
    limit_tags = [f for f in skim_veiled["facets"] if f["span_id"] == "sp_limit"]
    assert limit_tags and all(t["veiled"] and t["excerpt"] == FD.VEILED_GLOSS_PLACEHOLDER for t in limit_tags)


def test_fluid_peek_and_citesee_badges_provenance_and_veiling(tmp_path):
    vault, repo, _blocks = _seed_math_source(tmp_path)

    # Mark sec_vi_10_1 as having standing reading progress in reader_section_progress.
    with repo.connection() as conn:
        conn.execute(
            "INSERT INTO reader_section_progress(extraction_id, section_id, spans_seen, span_count, updated_at) "
            "VALUES (?, ?, ?, ?, ?)",
            ("ext_vi", "sec_vi_10_1", 1, 5, "2026-11-24T12:00:00Z"),
        )

    peek = FS.resolve_fluid_peek(repo, "ext_vi", target_span_id="sp_def_mu", vault=vault)
    assert peek["found"] is True
    assert peek["veiled"] is False
    assert "sample mean" in peek["excerpt_md"]
    assert peek["provenance"]["status"] == "in_progress"
    assert peek["provenance"]["dot"] == "◌"

    badges = FS.resolve_citesee_badges(repo, "ext_vi", "sec_vi_10_1", vault=vault)
    labels = {b["label"] for b in badges["badges"]}
    assert any("Bishop 2006" in lbl for lbl in labels)
    assert any("§10.1" in lbl or "Equation (10.1)" in lbl for lbl in labels)

    # Active cold check veils sp_def_mu -> Fluid peek returns zero excerpt text!
    _open_cold_check_veil(repo, veiled_refs=[{"extraction_id": "ext_vi", "span_id": "sp_def_mu"}])
    veiled_peek = FS.resolve_fluid_peek(repo, "ext_vi", target_span_id="sp_def_mu", vault=vault)
    assert veiled_peek["veiled"] is True
    assert veiled_peek["excerpt_md"] == ""
    assert "sample mean" not in str(veiled_peek)


# ---------------------------------------------------------------------------
# 4. Sidecar Handlers (SOURCE_FLOW_RPCS & Polled Job Flow)
# ---------------------------------------------------------------------------


def test_sidecar_source_flow_handlers_end_to_end(tmp_path):
    _vault, _repo, _blocks = _seed_math_source(tmp_path)
    assert set(SFH.SOURCE_FLOW_RPCS) == {
        "source.flow.ensure_symbols",
        "source.flow.symbol_job",
        "source.flow.get_symbols",
        "source.flow.section_bridge",
        "source.flow.skim_facets",
        "source.flow.fluid_peek",
        "source.flow.citesee_badges",
    }

    ctx = SidecarContext()
    ctx.load(tmp_path / "vault")
    try:
        # 1. Start polled symbol extraction job.
        started = SFH.source_flow_ensure_symbols(
            ctx,
            SFH.EnsureSymbolsInput(
                extraction_id="ext_vi",
                section_id="sec_vi_10_1",
                request_id="req_flow_1",
            ),
        )
        job_id = started["jobId"]
        assert job_id == "req_flow_1"

        # 2. Poll until done (fast deterministic offline pass completes in milliseconds).
        deadline = time.monotonic() + 5.0
        polled = started
        while not polled["done"] and time.monotonic() < deadline:
            time.sleep(0.02)
            polled = SFH.source_flow_symbol_job(ctx, SFH.SymbolJobInput(job_id=job_id))
        assert polled["done"] is True
        assert polled["status"] == "done"
        assert len(polled["result"]["dags"]) == 1

        # 3. Instant cached read via source.flow.get_symbols.
        cached = SFH.source_flow_get_symbols(
            ctx, SFH.GetSymbolsInput(extraction_id="ext_vi", section_id="sec_vi_10_1")
        )
        assert cached["cached"] is True
        assert len(cached["symbols"]) >= 3

        # 4. Repeating ensure_symbols hits cache fast-path immediately.
        fast = SFH.source_flow_ensure_symbols(
            ctx,
            SFH.EnsureSymbolsInput(extraction_id="ext_vi", section_id="sec_vi_10_1"),
        )
        assert fast["done"] is True
        assert fast["result"]["cached"] is True

        # 5. PaperWeaver bridge, Scim facets, Fluid peek, CiteSee badges RPCs.
        bridge = SFH.source_flow_section_bridge(
            ctx, SFH.SectionBridgeInput(extraction_id="ext_vi", section_id="sec_vi_10_1")
        )
        assert bridge["kind"] == "paperweaver_bridge"

        skim = SFH.source_flow_skim_facets(
            ctx, SFH.SkimFacetsInput(extraction_id="ext_vi", section_id="sec_vi_10_1")
        )
        assert skim["kind"] == "skim_facets"
        assert skim["counts"]["definition"] >= 1

        peek = SFH.source_flow_fluid_peek(
            ctx, SFH.FluidPeekInput(extraction_id="ext_vi", target_span_id="sp_claim")
        )
        assert peek["found"] is True
        assert "Theorem 10.3" in peek["excerptMd"]

        cites = SFH.source_flow_citesee_badges(
            ctx, SFH.CiteSeeBadgesInput(extraction_id="ext_vi", section_id="sec_vi_10_1")
        )
        assert len(cites["badges"]) >= 1
    finally:
        ctx.close()
