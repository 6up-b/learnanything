"""Evidence packets EP1: every rendering of a hypothesis keeps its bytes when it reads the claim card.

Written and run against the renderings as they read their own rows, before any of them read the card: each digest is
the sha256 of a rendering's output on a fixed vault, and holds unchanged after the move. The renderings: the Decider's
card and the chat packet (the daily plan's open hypotheses), follow-up authoring (a probe's hypothesis set), the
diagnoser's context (its typed prior hypotheses, the whole context and its hash) and its snapshot export, and the
research arm's states. (The snapshot export's digest was taken from the pre-move code in a second step.)
"""

from __future__ import annotations

from contextlib import closing

from learnloop.cli.field import _replay_inputs
from learnloop.daily_plan.router_card import CardGatherer
from learnloop.db.connection import connect
from learnloop.diagnosis.split.context import assemble_diagnosis_context
from learnloop.diagnosis.split.history import VaultHistoryStore
from learnloop.diagnosis.split.settings import DiagnosisSettings
from learnloop.diagnosis.split.snapshot import export_snapshot
from learnloop.field.probability_prep import prediction_points
from learnloop.field.probability_states import StateRenderer
from learnloop.followup_run.authoring import build_context
from learnloop.learner_context import learning_context
from learnloop.vault.loader import load_vault

from tests.claim_card_helpers import ALIAS_KEY, NOW, NOW_DT, claim_world, digest, plan_inputs, record_starts
from tests.diagnosis_context_helpers import _current
from tests.diagnosis_split_helpers import build_diagnosis_vault, seed_history

DIGESTS = {
    "chat": "8a18e254ed1f8410fce6e477cb49fd72af1c9f7a24552b0d9c23212ff846f731",
    "decider_card": "75577c8349622cebc622ee474e9668c90348bfcfc72aeae3f799bf5435bb1cd7",
    "authoring": "0412f0296663ee56829491301a57005c5df6f741cc13333a4de711bcf97b5009",
    "diagnoser": "449d458af5d4029d2fc48040b1398a6d0759634b612bf7a1d2be2a007695aa9e",
    "research_arm": "f11918efdca63ea1d327d75aeee8bbcabe877aa17852b703e8f9e0ab56c48ac3",
    "snapshot_export": "17d4715a25dc0972a7fbd425578c4239a283d4bc6bc9edd6f8d9ff68181bc367",
}


def _chat(env):
    return learning_context(env.vault, env.repository, learning_object_ids=["lo_m1", "lo_m2"], now=NOW_DT,
                           alias_key=ALIAS_KEY)["open_hypotheses"]


def _decider(env):
    state, feasible = plan_inputs()
    inputs = CardGatherer(env.vault, env.repository, session_id="s1").inputs(state, feasible, now_iso=NOW)
    return inputs.open_hypotheses


def _authoring(env):
    hypotheses = [env.repository.causal_hypothesis(identifier) for identifier in ("h2", "h1v2", "h1v1")]
    context, refs = build_context(env.vault, env.repository, learning_object_id="lo_m1", hypotheses=hypotheses,
                                  router_decision={"block": "b1"}, target_facets=["recall"], source_item_id="pi_a")
    return {"hypotheses": context.hypotheses, "refs": refs}


def test_the_decider_card_chat_and_authoring_keep_their_bytes(tmp_path, monkeypatch):
    env = claim_world(tmp_path, monkeypatch)
    chat, card, authoring = _chat(env), _decider(env), _authoring(env)
    # The world reaches every part of the old renderings: three open hypotheses (the retired and superseded
    # versions are not), chat's counts on both sides, every repair, and authoring's three references.
    assert sorted(entry.get("hypothesis_id") for entry in chat if entry["kind"] == "diagnosed_cause") == [
        "h1v2", "h2", "h3"]
    by_id = {entry["hypothesis_id"]: entry for entry in chat if entry["kind"] == "diagnosed_cause"}
    assert by_id["h1v2"]["evidence_for"] == {"answers_in_episode": 2, "recurrence_class_count": 3,
                                             "learner_confirmed": 2, "cold_checks_failed": 1}
    assert by_id["h1v2"]["evidence_against"] == {"learner_disputed": 1, "cold_checks_passed": 0}
    assert [repair["episode_id"] for repair in by_id["h3"]["repairs_tried"]] == ["rep_3"]
    assert [repair["episode_id"] for repair in by_id["h1v2"]["repairs_tried"]] == ["rep_2"]
    assert [repair["episode_id"] for repair in by_id["h2"]["repairs_tried"]] == ["rep_1"]
    assert sorted(entry["hypothesis_id"] for entry in card if entry["kind"] == "diagnosed_cause") == [
        "h1v2", "h2", "h3"]
    assert authoring["refs"] == {"H1": "h2", "H2": "h1v2", "H3": "h1v1"}
    assert {
        "chat": digest(chat), "decider_card": digest(card), "authoring": digest(authoring),
    } == {key: DIGESTS[key] for key in ("chat", "decider_card", "authoring")}


def test_the_diagnoser_context_keeps_its_bytes_and_hash(tmp_path):
    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    out = []
    for mode in ("exact", "full"):
        store = VaultHistoryStore(vault, repository)
        assembled = assemble_diagnosis_context(vault, store, _current(vault, store), DiagnosisSettings(), mode=mode)
        assert assembled.blocks["prior_hypotheses"]
        # The context hash covers the minted ids, so it moves every run; it is a function of the rendered bytes
        # pinned here (its function is pinned by the identity pins), and a second assembly reproduces it.
        again = assemble_diagnosis_context(vault, VaultHistoryStore(vault, repository), _current(vault, store),
                                           DiagnosisSettings(), mode=mode)
        assert again.context_hash == assembled.context_hash
        out.append({"prior_hypotheses": assembled.blocks["prior_hypotheses"], "rendered": assembled.rendered()})
    assert digest(out) == DIGESTS["diagnoser"]


def test_the_diagnoser_snapshot_export_keeps_its_bytes(tmp_path):
    paths = build_diagnosis_vault(tmp_path / "vault")
    vault, repository = seed_history(paths)
    store = VaultHistoryStore(vault, repository)
    manifest = export_snapshot(vault, store, _current(vault, store).ref(), tmp_path / "snap")
    files = {name: (tmp_path / "snap" / name).read_text(encoding="utf-8") for name in sorted(manifest.files)}
    assert any(name.startswith("hypotheses/") for name in files)
    assert digest(files) == DIGESTS["snapshot_export"]


def test_the_research_arm_states_keep_their_bytes(tmp_path, monkeypatch):
    monkeypatch.setenv("LEARNLOOP_CONFIG_DIR", str(tmp_path / "global"))
    paths = build_diagnosis_vault(tmp_path / "vault")
    seed_history(paths)
    record_starts(paths.sqlite_path)
    loaded = load_vault(paths.root, load_environment=False)
    loaded.config.field.enabled = True
    loaded.config.field.llm_probability_enabled = True
    inputs = _replay_inputs(loaded, legacy_fallback="current_content")
    with closing(connect(paths.sqlite_path, read_only=True)) as connection:
        connection.execute("BEGIN")
        rows = inputs["attempts"]
        renderer = StateRenderer(loaded, connection, rows=rows)
        incumbent = {"config": loaded.config.mastery, "general_means": inputs["general_means"],
                     "lo_priors": inputs["lo_priors"]}
        points = prediction_points((*rows, *inputs["signals"]), incumbent=incumbent, start_of=renderer.cutoff)
        states = [renderer.render("v3", point) for point in points]
    hypotheses = [state["learner_state"]["open_hypotheses"] for state in states if "learner_state" in state]
    assert any(hypotheses)
    assert digest(states) == DIGESTS["research_arm"]
