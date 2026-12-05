"""Stored reveal measurement: synthetic vaults and a Decisions-capable structured fake."""
from __future__ import annotations

from contextlib import closing
from dataclasses import replace
import json
from pathlib import Path
import sqlite3

import pytest

from scripts import reveal_adjudication_stored as script
from scripts.reveal_stored_collect import Sample, collect
from learnloop.ai.decisions import ChoiceAnswer, DecisionResult
from learnloop.db.connection import connect
from learnloop.db.repositories import Repository
from learnloop.hints.telemetry import record_authored_reveal
from learnloop.vault.loader import load_vault
from tests.helpers import NOW, NOW_ISO, create_basic_vault
from tests.structured_ai import StructuredClientFake

ITEM = "pi_svd_define_001"
SECRET = "Private learner prose MUST NOT appear in public reports."


class DeciderFake(StructuredClientFake):
    """The real Decider has decide(), not complete(); retain the shared fake base."""
    def __init__(self, *, leak=True, ties=0):
        self.requests = []
        self.leak, self.ties = leak, ties

    def supports(self, capability):
        return capability == "decisions" or super().supports(capability)

    def complete(self, request):
        raise AssertionError("The Decisions route must never call chat completion")

    def decide(self, state, questions, *, purpose):
        self.requests.append((state, questions, purpose))
        answers = {}
        for name, q in questions.items():
            choice = ("true" if self.leak else "false") if name == "gave_away_answer" else ("true_0" if self.leak else "false")
            probabilities = {k: float(k == choice) for k in q.options}
            if len(self.requests) <= self.ties:
                probabilities = {k: 1 / len(q.options) for k in q.options}
            answers[name] = ChoiceAnswer(choice, probabilities)
        return DecisionResult(answers, "fake-resolved", 120, 2, .001)


@pytest.fixture
def vault(tmp_path):
    paths = create_basic_vault(tmp_path / "backup")
    loaded = load_vault(paths.root, load_environment=False)
    repo = Repository.attach(paths.sqlite_path)
    for identity, context, item in (("tutor", "practice", ITEM), ("reader", "reader", None)):
        qid = repo.insert_question_event({"id": identity, "context": context, "practice_item_id": item,
                                         "question_md": SECRET, "created_at": NOW_ISO})
        repo.update_question_event_answer(qid, answer_md=SECRET, question_type="clarification", facets=[],
                                          hint_equivalent=True, leak_suspected=False, leak_overlap=.1,
                                          answered_at=NOW_ISO, answer_status="answered")
    record_authored_reveal(repo, item=loaded.practice_items[ITEM], session_id="session", submission_id="submission",
                           authored_index=0, work_md=SECRET, now=NOW)
    with closing(sqlite3.connect(paths.sqlite_path)) as c:
        c.execute("PRAGMA foreign_keys=OFF")
        c.execute("INSERT INTO activity_surfaces(id,card_version_id,surface_hash,surface_json,legacy_practice_item_id,created_at) VALUES (?,?,?,?,?,?)",
                  ("surface", "synthetic-card", "surfacehash", json.dumps({"prompt": "Define SVD.",
                    "expected_answer": "A matrix factorization.", "grading_rubric": {"criteria": [
                        {"id": "definition", "description": "Correct definition"}]}}), ITEM, NOW_ISO))
        c.execute("INSERT INTO activity_surface_reservations(id,surface_id,purpose,status,eligibility_json,reserved_at) VALUES (?,?,?,?,?,?)",
                  ("reserve", "surface", "assessment", "reserved", "{}", "2026-05-19T11:00:00Z"))
        c.execute("INSERT INTO lessons(id,driver,origin,entry,goal_text,goal_json,learning_object_ids_json,doctrine_version,brief_version,algorithm_version,opened_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  ("lesson", "desktop", "learner_pick", "learning_object", SECRET, "{}", "[]", "v1", "v1", "mvp-0.50", NOW_ISO))
        check = {"node": "node", "question": "Define SVD.", "form": "free", "committed_solution": "A matrix factorization.",
                 "rubric": [{"id": "definition", "fact": "Correct definition", "points": 1}]}
        for seq, action, payload in ((1, "pose_check", {"item_id": ITEM, "check_ref": "c1", "check": check}),
                                     (2, "teacher_turn", {"help_reply": True, "turn": {"message": SECRET}})):
            identity = f"turn{seq}"
            c.execute("INSERT INTO lesson_turns(id,lesson_id,seq,actor,action,validation,created_at) VALUES (?,?,?,?,?,?,?)",
                      (identity, "lesson", seq, "teacher" if seq == 2 else "code", action, "ok", NOW_ISO))
            c.execute("INSERT INTO lesson_turn_payloads(turn_id,lesson_id,payload_json,created_at) VALUES (?,?,?,?)",
                      (identity, "lesson", json.dumps(payload), NOW_ISO))
        c.execute("INSERT INTO practice_attempts(id,practice_item_id,learning_object_id,practice_mode,attempt_type,primed,created_at) VALUES (?,?,?,?,?,?,?)",
                  ("next", ITEM, "lo_svd_definition", "short_answer", "independent_attempt", 0, "2026-05-19T12:10:00Z"))
        c.commit()
    return paths


def collected(vault):
    with closing(connect(vault.sqlite_path, read_only=True)) as c:
        return collect(load_vault(vault.root, load_environment=False), c)[0]


def test_collection_all_kinds_and_links(vault):
    samples = collected(vault)
    assert {s.kind for s in samples} == {"tutor", "hint", "teacher", "reader"}
    assert len(samples) == 4
    tutor = next(s for s in samples if s.kind == "tutor")
    assert tutor.stored_score == .1 and tutor.stored_decision is False
    assert tutor.attempt_id == "next" and tutor.primed is False
    hint = next(s for s in samples if s.kind == "hint")
    assert hint.shown == "Name the three factors."
    assert hint.stored_score is None


def test_dry_run_no_client_even_with_cap_and_content_private(vault, tmp_path):
    def forbidden(*args):
        raise AssertionError("dry run built a client")
    before = script._database_digests(vault.root)
    out = tmp_path / "report.json"
    report = script.run(vault.root, out=out, max_calls=50, client_factory=forbidden)
    assert report["statistics"]["calls"] == 0
    assert report["estimated_calls"] == 4
    assert report["estimated_input_tokens"] > 0
    assert script._database_digests(vault.root) == before
    for path in (out, out.with_suffix(".md")):
        text = path.read_text()
        assert SECRET not in text
        assert "Define SVD" not in text
        assert "Name the three factors" not in text
        assert ITEM not in text


def test_cli_live_requires_explicit_flag(vault, tmp_path, monkeypatch):
    from learnloop import decider_judgments
    monkeypatch.setattr(decider_judgments, "client_for", lambda *a: pytest.fail("no live flag"))
    assert script.main([str(vault.root), "--out", str(tmp_path / "cli.json"), "--max-calls", "10"]) == 0
    with pytest.raises(SystemExit):
        script.main([str(vault.root), "--out", str(tmp_path / "bad.json"), "--live", "--dry-run"])


def test_live_cap_accounting_and_resume(vault, tmp_path):
    fake = DeciderFake()
    out = tmp_path / "report.json"
    first = script.run(vault.root, out=out, live=True, max_calls=2, client_factory=lambda *a: fake)
    assert len(fake.requests) == 2
    assert first["statistics"]["calls"] == 2
    second = script.run(vault.root, out=out, live=True, max_calls=10, client_factory=lambda *a: fake)
    assert len(fake.requests) == 4
    assert second["statistics"]["valid"] == 4
    third = script.run(vault.root, out=out, live=True, max_calls=10, client_factory=lambda *a: pytest.fail("already finished"))
    assert third["statistics"]["calls"] == 4
    assert all(call == {"model": "fake-resolved", "input_tokens": 120, "output_tokens": 2, "cost": .001}
               for r in third["results"].values() for call in r["calls"])
    assert SECRET not in out.read_text()
    assert all("quote" not in c for r in third["results"].values() for c in r["criteria"])


@pytest.mark.parametrize("failures,expected_calls,status", [(1, 2, "ok"), (2, 2, "invalid")])
def test_one_reask_for_declared_predicate(vault, tmp_path, failures, expected_calls, status):
    fake = DeciderFake(ties=failures)
    report = script.run(vault.root, out=tmp_path / "report.json", live=True, limit=1, max_calls=5,
                        client_factory=lambda *a: fake)
    assert len(fake.requests) == expected_calls
    assert next(iter(report["results"].values()))["status"] == status
    assert "correction" not in fake.requests[0][0]
    assert fake.requests[1][0]["correction"] == script.CORRECTION


def test_quote_validation_and_single_reask(vault, tmp_path, monkeypatch):
    original = script.decode
    count = 0
    def corrupt(sample, response, questions, decoding):
        nonlocal count
        count += 1
        judgment = original(sample, response, questions, decoding)
        if count == 1:
            judgment["criteria"][0]["quote"] = "fabricated quote absent from the help"
        return script.verify(sample, judgment)
    monkeypatch.setattr(script, "decode", corrupt)
    fake = DeciderFake()
    report = script.run(vault.root, out=tmp_path / "report.json", live=True, limit=1, max_calls=3,
                        client_factory=lambda *a: fake)
    assert count == 2
    assert report["statistics"]["quote_verification_failures"] == 1
    assert report["statistics"]["quote_verification_failure_rate"] == .5
    assert report["statistics"]["valid"] == 1


def test_correction_spends_original_cap(vault, tmp_path):
    fake = DeciderFake(ties=1)
    report = script.run(vault.root, out=tmp_path / "report.json", live=True, limit=1, max_calls=1,
                        client_factory=lambda *a: fake)
    assert len(fake.requests) == 1
    assert next(iter(report["results"].values()))["status"] == "invalid_budget_exhausted"


@pytest.mark.parametrize("quote", [None, "", "name the three factors", "invented"])
def test_verbatim_predicate(quote):
    sample = Sample("hint", "s", "i", "Name the three factors.", "Question", [{"id": "c"}], "key", NOW_ISO)
    with pytest.raises(script.InvalidQuote):
        script.verify(sample, {"gave_away_answer": True, "criteria": [{"index": 0, "revealed": True, "quote": quote}]})


def test_agreement_and_deduplicated_counterfactuals():
    a = Sample("tutor", "a", "i", "text", "question", [{"id": "c"}], "key", NOW_ISO,
               stored_score=.9, attempt_id="attempt", primed=True)
    b = replace(a, source_id="b", stored_score=.1)
    results = {a.id: {"status": "ok", "gave_away_answer": False, "criteria": [{"index": 0, "revealed": False}]},
               b.id: {"status": "ok", "gave_away_answer": True, "criteria": [{"index": 0, "revealed": True}]}}
    stats = script.statistics([a, b], results)
    assert stats["agreement"]["0.8"]["lexical_yes_decider_no"] == 1
    assert stats["agreement"]["0.8"]["lexical_no_decider_yes"] == 1
    assert stats["attempt_counterfactual"]["linked_attempts"] == 1
    assert stats["attempt_counterfactual"]["primed_to_cold"] == 0


def test_refusals(vault, tmp_path):
    with pytest.raises(SystemExit):
        script.run(vault.root, out=vault.root / "report.json")
    with pytest.raises(SystemExit):
        script.run(vault.root, out=tmp_path / "report.json", examples_out=script.REPO / "private.json")
    with pytest.raises(SystemExit):
        script.run(vault.root, out=tmp_path / "report.json", examples_out=vault.root / "private.json")
    link = tmp_path / "symlink.json"
    link.symlink_to(tmp_path / "target")
    with pytest.raises(SystemExit):
        script.run(vault.root, out=link)
    (vault.root / "escape").symlink_to(tmp_path / "outside")
    with pytest.raises(SystemExit, match="symlinks"):
        script.run(vault.root, out=tmp_path / "report.json")


def test_live_path_refused_before_read(tmp_path):
    with pytest.raises(SystemExit):
        script.run(Path.home() / "learnloop-vaults" / "live", out=tmp_path / "report.json")


def test_resume_changed_selection_refused(vault, tmp_path):
    out = tmp_path / "report.json"
    script.run(vault.root, out=out, limit=1)
    with pytest.raises(SystemExit, match="selection changed"):
        script.run(vault.root, out=out, limit=2)


def test_max_zero_live_never_builds_client(vault, tmp_path):
    report = script.run(vault.root, out=tmp_path / "report.json", live=True,
                        client_factory=lambda *a: pytest.fail("zero call cap"))
    assert report["statistics"]["calls"] == 0


def test_withheld_unshown_and_nonlive_reservations_excluded(vault):
    repo = Repository.attach(vault.sqlite_path)
    repo.update_question_event_answer("tutor", answer_md=SECRET, question_type="clarification", facets=[],
                                      hint_equivalent=False, leak_suspected=True, answer_status="answered",
                                      source_context={"withheld": {"reason": "leak"}})
    with closing(sqlite3.connect(vault.sqlite_path)) as c:
        c.execute("UPDATE activity_surface_reservations SET closed_at=?,status='released_unseen' WHERE id='reserve'",
                  ("2026-05-19T11:59:00Z",))
        c.execute("INSERT INTO help_assists(id,surface,assist_kind,practice_item_id,hint_kind,level,body_md,chooser,shown,requested_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                  ("unshown", "practice", "hint", ITEM, "authored", 3, "UNSHOWN SECRET", "none", 0, NOW_ISO))
        c.commit()
    samples = collected(vault)
    assert {s.kind for s in samples} == {"hint", "teacher"}
    assert all("UNSHOWN" not in s.shown for s in samples)


def test_teacher_choices_and_withdrawal_score(vault):
    with closing(sqlite3.connect(vault.sqlite_path)) as c:
        payload = {"help_reply": True, "turn": {"message": "Think about the factors.", "choices": ["A matrix factorization."]}}
        c.execute("UPDATE lesson_turn_payloads SET payload_json=? WHERE turn_id='turn2'", (json.dumps(payload),))
        c.execute("INSERT INTO lesson_turns(id,lesson_id,seq,actor,action,validation,refs_json,created_at) VALUES (?,?,?,?,?,?,?,?)",
                  ("withdraw", "lesson", 3, "code", "check_withdrawn", "ok", json.dumps({"turn": "turn2"}), "2026-05-19T12:00:01Z"))
        c.execute("INSERT INTO lesson_turn_payloads(turn_id,lesson_id,payload_json,created_at) VALUES (?,?,?,?)",
                  ("withdraw", "lesson", json.dumps({"check_ref": "c1", "overlap": .9}), "2026-05-19T12:00:01Z"))
        c.commit()
    sample = next(s for s in collected(vault) if s.kind == "teacher")
    assert sample.shown == "Think about the factors.\nA matrix factorization."
    assert sample.stored_score == .9 and sample.stored_decision is True
    assert sample.threshold_035_applies is True


def test_item_revision_missing_does_not_substitute_authored_hint(vault):
    with closing(sqlite3.connect(vault.sqlite_path)) as c:
        # Simulate a changed hint after this assist; its old hash has no snapshot.
        c.execute("INSERT INTO help_assists(id,surface,assist_kind,practice_item_id,practice_item_hash,hint_kind,level,authored_index,chooser,shown,requested_at,shown_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                  ("old-hint", "practice", "hint", ITEM, "missing-old-revision", "authored", 3, 0, "none", 1, NOW_ISO, NOW_ISO))
        c.commit()
    assert not any(s.source_id == "old-hint" for s in collected(vault))


def test_private_examples_are_separate_and_bounded(vault, tmp_path, monkeypatch):
    # Model a checkout boundary inside the synthetic fixture; no real private data is used.
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    monkeypatch.setattr(script, "REPO", checkout)
    examples = tmp_path / "examples.json"
    out = checkout / "report.json"
    report = script.run(vault.root, out=out, live=True, max_calls=10, examples_out=examples, examples_limit=1,
                        client_factory=lambda *a: DeciderFake())
    private = json.loads(examples.read_text())
    assert len(private) == 1
    assert private[0]["judgment"]["criteria"][0]["quote"] in private[0]["shown_text"]
    assert "shown_text" not in out.read_text() and SECRET not in out.read_text()
    assert report["statistics"]["valid"] == 4
    assert examples.stat().st_mode & 0o777 == 0o600


def test_ambiguous_start_never_automatically_repaid(vault, tmp_path):
    class CrashingFake(DeciderFake):
        def decide(self, *args, **kwargs):
            raise KeyboardInterrupt
    out = tmp_path / "report.json"
    with pytest.raises(KeyboardInterrupt):
        script.run(vault.root, out=out, live=True, limit=1, max_calls=2, client_factory=lambda *a: CrashingFake())
    report = script.run(vault.root, out=out, live=True, limit=1, max_calls=2,
                        client_factory=lambda *a: pytest.fail("ambiguous checkpoint must be skipped"))
    assert next(iter(report["results"].values()))["status"] == "started"


def test_output_hardlink_and_parent_symlink_refused(vault, tmp_path):
    target = tmp_path / "target.json"
    target.write_text("{}")
    hard = tmp_path / "hard.json"
    hard.hardlink_to(target)
    with pytest.raises(SystemExit):
        script.run(vault.root, out=hard)
    alias = tmp_path / "copy-alias"
    alias.symlink_to(vault.root, target_is_directory=True)
    with pytest.raises(SystemExit):
        script.run(vault.root, out=alias / "report.json")


def test_external_database_and_wal_copies_refused(vault, tmp_path):
    config = vault.root / "learnloop.toml"
    original = config.read_text()
    config.write_text(original.replace(vault.config.storage.sqlite_path, "../escape.sqlite"))
    with pytest.raises(SystemExit, match="inside the copy"):
        script.run(vault.root, out=tmp_path / "report.json")
    config.write_text(original)
    wal = vault.sqlite_path.with_name(vault.sqlite_path.name + "-wal")
    wal.write_bytes(b"")
    with pytest.raises(SystemExit, match="WAL"):
        script.run(vault.root, out=tmp_path / "report.json")
    wal.unlink()


def test_public_files_and_copy_are_unchanged_by_dry_resume(vault, tmp_path):
    from hashlib import sha256
    def fingerprints():
        return {p.relative_to(vault.root).as_posix(): sha256(p.read_bytes()).hexdigest()
                for p in vault.root.rglob("*") if p.is_file()}
    before = fingerprints()
    out = tmp_path / "report.json"
    script.run(vault.root, out=out)
    script.run(vault.root, out=out)
    assert fingerprints() == before


def test_no_chat_fallback(vault, tmp_path):
    with pytest.raises(SystemExit, match="no chat fallback"):
        script.run(vault.root, out=tmp_path / "report.json", live=True, max_calls=1,
                   client_factory=lambda *a: StructuredClientFake())


def test_live_uses_product_decider_factory_without_environment_files(vault, tmp_path, monkeypatch):
    from learnloop import decider_judgments
    from learnloop.config import loader
    received = []
    def factory(root, config):
        received.append((root, config))
        assert root != vault.root
        return DeciderFake()
    monkeypatch.setattr(decider_judgments, "client_for", factory)
    monkeypatch.setattr(loader, "load_dotenv", lambda *a: pytest.fail("must not read environment files"))
    result = script.run(vault.root, out=tmp_path / "report.json", live=True, limit=1, max_calls=1)
    assert len(received) == 1
    assert result["route"] == "tier1_decider"
    assert result["calls_this_run"] == 1


def test_pinned_contract_wins_over_current_item(vault):
    contract = {"practice_item_id": ITEM, "prompt": "Historical stem", "expected_answer": "Historical key",
                "criteria": [{"id": "old", "description": "Historical criterion"}]}
    with closing(sqlite3.connect(vault.sqlite_path)) as c:
        c.execute("INSERT INTO assessment_contract_versions(id,practice_item_id,contract_hash,contract_json,schema_version,created_at) VALUES (?,?,?,?,?,?)",
                  ("pinned", ITEM, "hash", json.dumps(contract), 1, NOW_ISO))
        c.execute("UPDATE question_events SET assessment_contract_version_id='pinned' WHERE id='tutor'")
        c.commit()
    tutor = next(s for s in collected(vault) if s.kind == "tutor")
    assert tutor.stem == "Historical stem"
    assert tutor.answer_key == "Historical key"
    assert tutor.item_basis == "pinned_contract"


def test_teacher_without_answer_link_never_uses_unrelated_later_attempt(vault):
    sample = next(s for s in collected(vault) if s.kind == "teacher")
    assert sample.attempt_id is None and sample.primed is None


def test_all_negative_is_valid_without_a_correction(vault, tmp_path):
    fake = DeciderFake(leak=False)
    result = script.run(vault.root, out=tmp_path / "report.json", live=True, max_calls=10,
                        client_factory=lambda *a: fake)
    assert len(fake.requests) == 4
    assert result["statistics"]["valid"] == 4
    assert all(r["gave_away_answer"] is False for r in result["results"].values())


def test_hint_uses_matching_snapshot_hash_not_full_serialization_hash(vault):
    from learnloop.vault.hashes import item_revision, practice_item_hash
    item = load_vault(vault.root, load_environment=False).practice_items[ITEM]
    old_item = item.model_copy(update={"hints": ["The historical hint text."]})
    full_hash, serialized = item_revision(old_item)
    hint_hash = practice_item_hash(old_item)
    assert full_hash != hint_hash
    with closing(sqlite3.connect(vault.sqlite_path)) as c:
        c.execute("INSERT INTO practice_item_snapshots(content_hash,practice_item_id,item_json,created_at) VALUES (?,?,?,?)",
                  (full_hash, ITEM, serialized, NOW_ISO))
        c.execute("INSERT INTO help_assists(id,surface,assist_kind,practice_item_id,practice_item_hash,hint_kind,level,authored_index,chooser,shown,requested_at,shown_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                  ("old-hint", "practice", "hint", ITEM, hint_hash, "authored", 3, 0, "none", 1, NOW_ISO, NOW_ISO))
        c.commit()
    historical = next(s for s in collected(vault) if s.source_id == "old-hint")
    assert historical.shown == "The historical hint text."
    assert historical.item_basis == "pinned_snapshot"


def test_configured_db_suffix_is_in_immutability_hash(vault, tmp_path):
    renamed = vault.sqlite_path.with_suffix(".db")
    vault.sqlite_path.rename(renamed)
    config = vault.root / "learnloop.toml"
    config.write_text(config.read_text().replace(vault.config.storage.sqlite_path,
                                                renamed.relative_to(vault.root).as_posix()))
    hashes = script._database_digests(vault.root)
    assert renamed.relative_to(vault.root).as_posix() in hashes
    report = script.run(vault.root, out=tmp_path / "report.json")
    assert report["input_databases_unchanged"] is True
    assert report["estimated_calls"] == 4


def test_absolute_storage_path_cannot_escape_scratch_copy(vault, tmp_path):
    config = vault.root / "learnloop.toml"
    config.write_text(config.read_text().replace(vault.config.storage.sqlite_path, str(vault.sqlite_path)))
    with pytest.raises(SystemExit, match="inside the copy"):
        script.run(vault.root, out=tmp_path / "report.json")


def test_shown_citation_excerpt_and_reader_bridge_reach_judge(vault):
    repo = Repository.attach(vault.sqlite_path)
    repo.update_question_event_answer("tutor", answer_md="Short reply.", question_type="clarification", facets=[],
                                      hint_equivalent=True, leak_suspected=False, answer_status="answered",
                                      source_context={"reader_tutor": {"bridge_md": "Visible bridge.",
                                          "excerpt": {"quote": "Visible reader quote."}},
                                          "citations": [{"label": "Visible source label", "excerpt": "Visible chip excerpt.",
                                                         "full_text": "UNSHOWN remainder of source"}]})
    sample = next(s for s in collected(vault) if s.kind == "tutor")
    state, _, _ = script.request(sample)
    assert all(text in state["shown_text"] for text in ("Short reply.", "Visible bridge.", "Visible reader quote.",
                                                        "Visible source label", "Visible chip excerpt."))
    assert "UNSHOWN" not in state["shown_text"]
    assert sample.stored_score == .1
