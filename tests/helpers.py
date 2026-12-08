from __future__ import annotations

import re
import sqlite3
import textwrap
import tomllib
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from learnloop.algorithm_versions import LATEST_ALGORITHM_VERSION
from learnloop.clock import FrozenClock
from learnloop.db.copies import copy_tree_with_databases
from learnloop.db.migrate import discover_migrations
from learnloop.db.repositories import Repository
from learnloop.vault.loader import add_subject, init_vault, load_vault
from learnloop.vault.paths import VaultPaths
from learnloop.vault.yaml_io import write_yaml
from learnloop.vault.writer import upsert_practice_item
from learnloop.version_floor import allow_below_floor_in_tests, is_below_floor


NOW = datetime(2026, 5, 19, 12, 0, tzinfo=UTC)
NOW_ISO = "2026-05-19T12:00:00Z"
#: The basic vault's tag: the one `learnloop init` writes (the head), not
#: AlgorithmsConfig's field default, which is older than every real vault.
ALGORITHM_VERSION = LATEST_ALGORITHM_VERSION
_BASIC_VAULT_TEMPLATE: VaultPaths | None = None
_FRESH_VAULTS = False
#: The tracked vault at the migration head, in rollback mode. Its name carries no
#: number, so a new migration upgrades it in place instead of renaming it and every
#: test that opens it (tests/test_migrations.py checks it holds the head).
MIGRATION_HEAD_FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "migration_head"


def migration_head() -> int:
    """The newest migration's version, read from ``migrations/``: what tests that
    would otherwise pin today's number compare against."""

    return max(migration.version for migration in discover_migrations())


def migrations_from(version: int) -> list[int]:
    """Every migration in ``migrations/`` from ``version`` on, in order: what an upgrade from just before
    ``version`` applies. Numbers can be held for a stage still in flight, so the list is read, never a range."""

    return [migration.version for migration in discover_migrations() if migration.version >= version]


async def begin_session(app, pilot):
    """Advance from the warm-up Start screen to the Today screen.

    The app launches on the warm-up StartScreen; most TUI tests want to drive
    the Today queue, so they call this once after the initial mount.
    """
    from learnloop.tui.screens.start import StartScreen

    if isinstance(app.screen, StartScreen):
        today = await app.screen.begin_session()
        await pilot.pause()
        return today
    return app.screen


def seed_due_item(paths: VaultPaths, *, version: str | None = None) -> Repository:
    """Seed mastery + a past-due Practice Item so the basic vault item schedules.

    The mastery row comes through the seed door, as vault sync writes it (``materialize_mastery``: the seed and, at
    mvp-0.67 and later, its record), never by hand: a rebuild starts from the recorded seed, so a hand-written row
    would make live and rebuilt mastery differ (FR3-23). ``version`` is the tag the seed is taken at: a test pinned to
    an older vault passes that vault's tag, and the vault is set to it first."""
    from learnloop.learner.mastery_seed import materialize_mastery

    if version is not None and version != load_vault(paths.root).config.algorithms.algorithm_version:
        set_algorithm_version(paths, version)
    repository = Repository(paths.sqlite_path)
    materialize_mastery(load_vault(paths.root), repository, "lo_svd_definition", NOW_ISO)
    repository.upsert_practice_item_state(
        "pi_svd_define_001",
        difficulty=5.0,
        stability=2.0,
        due_at="2026-05-18T12:00:00Z",
        last_attempt_at="2026-05-16T12:00:00Z",
        active=True,
    )
    return repository


def hand_written_evidenced_mastery(repository: Repository, *, version: str = ALGORITHM_VERSION) -> None:
    """``lo_svd_definition``'s mastery as if one piece of evidence had been applied (evidence count 1), written by
    hand: a state no door writes (no attempt carries that evidence), which a rebuild does not reproduce (FR3-23). Only
    for a test that needs an evidenced learning object without an attempt and never rebuilds; :func:`seed_due_item`
    seeds through the door."""

    from learnloop.db.repositories import MasteryState

    repository.upsert_mastery_state(
        MasteryState(
            learning_object_id="lo_svd_definition",
            logit_mean=0.0,
            logit_variance=1.0,
            evidence_count=1,
            last_evidence_at="2026-05-18T12:00:00Z",
            algorithm_version=version,
            updated_at=NOW_ISO,
        )
    )


def create_basic_vault(root: Path, *, fresh: bool = False) -> VaultPaths:
    template = _BASIC_VAULT_TEMPLATE
    if template is not None and not fresh and not _FRESH_VAULTS and (not root.exists() or not any(root.iterdir())):
        # The template database goes through the backup API, like every copy of
        # a database that may be in WAL mode (tests/test_sqlite_file_copies.py).
        copy_tree_with_databases(template.root, root, dirs_exist_ok=True)
        return VaultPaths(root.resolve(), template.config.model_copy(deep=True))
    clock = FrozenClock(NOW)
    # The basic vault keeps the tag `learnloop init` writes (the head), so its
    # tests run the path real vaults serve. A test of an older path pins its tag
    # explicitly with set_algorithm_version.
    init_vault(root, clock=clock)
    add_subject(root, "linear-algebra", "Linear Algebra", clock=clock)
    vault = load_vault(root)
    paths = VaultPaths(vault.root, vault.config)
    # From mvp-0.7 (KM2) an item's evidence facets must be registry entries:
    # doctor reports `evidence_facet:empty_registry` when items name facets and
    # facets.yaml lists none. The item below declares `recall`.
    write_facets(paths, [{"id": "recall", "kind": "definition", "claim": "Recall the SVD definition."}])

    write_yaml(
        paths.concepts_path,
        {
            "schema_version": 1,
            "concepts": {
                "singular_value_decomposition": {
                    "title": "Singular Value Decomposition",
                    "type": "procedure",
                    "aliases": ["SVD"],
                    "description": "Matrix factorization.",
                    "tags": [],
                    "created_at": NOW_ISO,
                    "updated_at": NOW_ISO,
                }
            },
        },
    )
    write_yaml(
        paths.goals_path,
        {
            "schema_version": 2,
            "goals": [
                {
                    "id": "goal_linear_algebra_ml",
                    "title": "Linear algebra for ML",
                    "status": "active",
                    "priority": 0.8,
                    "target_recall": 0.8,
                    "facet_scope": {"concepts": ["singular_value_decomposition"]},
                    "due_at": None,
                    "created_at": NOW_ISO,
                    "updated_at": NOW_ISO,
                }
            ],
        },
    )
    write_yaml(
        paths.error_types_path,
        {
            "schema_version": 1,
            "error_types": [
                {
                    "id": "conceptual_slip",
                    "title": "Conceptual slip",
                    "description": "The answer confuses the core definition.",
                    "related_concepts": ["singular_value_decomposition"],
                    "severity_default": 0.7,
                    "is_misconception": True,
                    "tags": [],
                    "created_at": NOW_ISO,
                    "updated_at": NOW_ISO,
                }
            ],
        },
    )
    write_yaml(
        paths.learning_object_path("linear-algebra", "lo_svd_definition"),
        {
            "schema_version": 1,
            "id": "lo_svd_definition",
            "title": "SVD definition",
            "subjects": ["linear-algebra"],
            "concept": "singular_value_decomposition",
            "knowledge_type": "definition",
            "status": "active",
            "contradicts": None,
            "summary": "SVD factorizes a matrix into orthogonal factors and singular values.",
            "prerequisites": [],
            "confusables": [],
            "difficulty_prior": 0.55,
            "tags": [],
            "provenance": {"origin": "human", "source_refs": []},
            "created_at": NOW_ISO,
            "updated_at": NOW_ISO,
        },
    )
    write_yaml(
        paths.practice_item_path("linear-algebra", "pi_svd_define_001"),
        {
            "schema_version": 1,
            "id": "pi_svd_define_001",
            "learning_object_id": "lo_svd_definition",
            "subjects": None,
            "practice_mode": "short_answer",
            "attempt_types_allowed": ["independent_attempt", "hinted_attempt", "dont_know"],
            "evidence_facets": ["recall"],
            "evidence_weights": {"recall": 1.0},
            "prompt": "Define SVD.",
            "expected_answer": "A matrix factorization into U, Sigma, and V transpose.",
            "difficulty": 0.55,
            "tags": [],
            "hints": ["Name the three factors."],
            "hint_policy": {
                "max_useful_hints": 1,
                "fsrs_rating_cap_by_hint": {"1": "good"},
                "mastery_alpha_dampening_by_hint": {"1": 0.5},
            },
            "grading_rubric": {
                "max_points": 4,
                "criteria": [{"id": "correctness", "points": 4, "description": "Correct definition."}],
                "fatal_errors": [
                    {
                        "id": "conceptual_slip",
                        "description": "Confuses SVD with a different decomposition.",
                        "max_grade": 1,
                    }
                ],
            },
            "provenance": {"origin": "human", "source_refs": []},
            "created_at": NOW_ISO,
            "updated_at": NOW_ISO,
        },
    )
    return paths


def append_config_toml(vault_root: Path, fragment: str) -> None:
    """Append an explicit, valid fragment to the schema-v2 minimal template.

    The generated template intentionally omits policy settings that equal their
    modeled defaults. Tests exercising a non-default must therefore add the
    canonical table/key instead of replacing a line that may not be rendered.
    Duplicate table headers fail loudly so this helper cannot silently create
    ambiguous TOML.
    """

    config_path = vault_root / "learnloop.toml"
    current = config_path.read_text(encoding="utf-8")
    normalized = textwrap.dedent(fragment).strip()
    if not normalized:
        raise AssertionError("config fragment must not be empty")
    from tests.successor_switches import forget, owns_table

    duplicates = [table for table in re.findall(r"(?m)^\[([^]]+)\]\s*$", normalized)
                  if re.search(rf"(?m)^\[{re.escape(table)}\]\s*$", current)]
    for table in duplicates:
        if not owns_table(vault_root, table):
            raise AssertionError(f"learnloop.toml already has [{table}]")
    if duplicates:
        # A table only ``successor_switches`` wrote (an older tag's switches): the fragment's keys merge into it.
        from learnloop.ops.settings_store import apply_config_updates

        def leaves(node, prefix=()):
            for key, value in node.items():
                if isinstance(value, dict):
                    yield from leaves(value, (*prefix, key))
                else:
                    yield (*prefix, key), value

        updates = dict(leaves(tomllib.loads(normalized)))
        apply_config_updates(config_path, updates)
        forget(vault_root, [".".join(key) for key in updates])
        return
    updated = f"{current.rstrip()}\n\n{normalized}\n"
    tomllib.loads(updated)
    config_path.write_text(updated, encoding="utf-8")


def set_config_switch(vault_root: Path, dotted_key: str, value: bool) -> None:
    """Set one boolean key (``"hints.fold_follows_attach"``) in learnloop.toml,
    inside its table whether or not the template renders that table.

    For a test of the predecessor a kill switch serves on the head vault: the
    switch names what the test waits on (D7 removes it with its off-branch)."""

    table, _, key = dotted_key.rpartition(".")
    if not table or not key:
        raise AssertionError(f"{dotted_key!r} names no table")
    config_path = vault_root / "learnloop.toml"
    text = config_path.read_text(encoding="utf-8")
    literal = "true" if value else "false"
    header = re.search(rf"(?m)^\[{re.escape(table)}\]\s*$", text)
    if header is None:
        updated = f"{text.rstrip()}\n\n[{table}]\n{key} = {literal}\n"
    else:
        end = re.search(r"(?m)^\[", text[header.end():])
        body_end = header.end() + end.start() if end else len(text)
        body = text[header.end():body_end]
        body, count = re.subn(rf"(?m)^{re.escape(key)}\s*=.*$", f"{key} = {literal}", body, count=1)
        if count == 0:
            body = f"\n{key} = {literal}" + body
        updated = text[:header.end()] + body + text[body_end:]
    parsed = tomllib.loads(updated)
    for part in dotted_key.split("."):
        parsed = parsed[part]
    if parsed is not value:
        raise AssertionError(f"{dotted_key} did not take {value!r}")
    config_path.write_text(updated, encoding="utf-8")


def patch_plan_ready(monkeypatch) -> None:  # noqa: ANN001 - pytest's MonkeyPatch
    """Report every ChatGPT-plan profile ready, as a signed-in machine would.

    Plan-first transport T1: the default routes name the plan, which is signed
    out in tests (``LEARNLOOP_CONFIG_DIR`` is isolated). Readiness-only tests
    use this; it builds no client and sends nothing (tests that call the plan
    use ``tests.chatgpt_plan_fakes``).
    """

    from learnloop.ai import runtime

    def ready(selected: str, profile) -> runtime.AIRuntimeReport:  # noqa: ANN001
        return runtime.AIRuntimeReport(status="ready", active_provider=selected, provider_type="chatgpt_plan",
                                       model=profile.model, message="ok")

    monkeypatch.setattr(runtime, "_chatgpt_plan_runtime", ready)


def use_codex_harness(vault_root: Path) -> None:
    """Put a template vault back on the pre-plan Codex configuration.

    New vaults route every serving task to the tool-free ChatGPT plan. A test
    of what an old vault still naming Codex gets (the refusal, doctor's
    findings) or of the HTTP provider double (``configure_codex_http``) calls
    this to restore the old shape: active provider ``codex`` and the
    ``codex_low`` / ``codex_medium`` / ``codex_luna`` tiers. Idempotent.
    """

    config_path = vault_root / "learnloop.toml"
    text = config_path.read_text(encoding="utf-8")
    ai_match = re.search(r"(?ms)^\[ai\]\n(.*?)(?=^\[|\Z)", text)
    if ai_match is None:
        text = f'{text.rstrip()}\n\n[ai]\nactive_provider = "codex"\n'
    else:
        body, count = re.subn(r"(?m)^active_provider = .*$", 'active_provider = "codex"', ai_match.group(1), count=1)
        if count == 0:
            body = 'active_provider = "codex"\n' + body
        text = text[: ai_match.start(1)] + body + text[ai_match.end(1) :]
    text = text.replace(
        '[ai.providers.chatgpt]\ntype = "chatgpt_plan"\n', '[ai.providers.codex]\ntype = "codex_sdk"\n', 1
    )
    routing_match = re.search(r"(?ms)^\[ai\.routing\]\n(.*?)(?=^\[|\Z)", text)
    if routing_match is not None:
        routes = routing_match.group(1)
        for plan_profile, codex_profile in (
            ("chatgpt_low", "codex_low"),
            ("chatgpt_medium", "codex_medium"),
            ("chatgpt_luna", "codex_luna"),
        ):
            routes = routes.replace(f'"{plan_profile}"', f'"{codex_profile}"')
        text = text[: routing_match.start(1)] + routes + text[routing_match.end(1) :]
    tomllib.loads(text)
    config_path.write_text(text, encoding="utf-8")


def configure_codex_http(vault_root: Path, checkout: Path, base_url: str) -> None:
    """Configure the canonical Codex profile for an in-process HTTP test server.

    The schema-v2 template deliberately omits machine-local Codex fields, so
    there are no template lines to edit and tests replace the whole provider
    table. The vault is first put on the old Codex configuration
    (``use_codex_harness``); the ``http`` profile serves only under the
    ``legacy_codex_http_double`` fixture (``tests/http_provider_double.py``).
    """

    use_codex_harness(vault_root)
    config_path = vault_root / "learnloop.toml"
    text = config_path.read_text(encoding="utf-8")
    replacement = (
        "[ai.providers.codex]\n"
        'type = "http"\n'
        'model = "gpt-5.6-sol"\n'
        'reasoning_effort = "low"\n'
        f'checkout_path = "{checkout.as_posix()}"\n'
        'revision = "abc123"\n'
        f'base_url = "{base_url}"\n\n'
    )
    updated, count = re.subn(
        r"(?ms)^\[ai\.providers\.codex\]\n.*?(?=^\[|\Z)",
        replacement,
        text,
        count=1,
    )
    if count != 1:
        raise AssertionError("learnloop.toml has no [ai.providers.codex] table")
    config_path.write_text(updated, encoding="utf-8")


def admit_probe_instrument_card(
    repository: Repository,
    *,
    learning_object_id: str = "lo_svd_definition",
    card_id: str = "card_svd_contrast",
    items: tuple[str, ...] = ("pi_svd_define_001",),
    rows: dict | None = None,
    target_facets: tuple[str, ...] = ("recall",),
) -> None:
    """Admit a contrast_confusable Instrument Card and link items to it.

    Probe redesign §9: only items with an executable instrument binding are
    probe candidates, so episode tests admit one card against the basic vault.
    """

    from learnloop.diagnosis.probe_families import (
        CONTRAST_CONFUSABLE_DEFAULT_ROWS,
        CONTRAST_CONFUSABLE_V1,
        InstrumentCard,
        ensure_builtin_families,
        validate_and_compile_card,
    )

    clock = FrozenClock(NOW)
    ensure_builtin_families(repository, clock=clock)
    card = InstrumentCard(
        id=card_id,
        version=1,
        family_template_id=CONTRAST_CONFUSABLE_V1.id,
        family_template_version=CONTRAST_CONFUSABLE_V1.version,
        learning_object_id=learning_object_id,
        target_decision="choose_schema_vs_confusable_repair",
        bindings={"target_facet": "recall", "confusable_concept": "eigendecomposition"},
        hypotheses=CONTRAST_CONFUSABLE_V1.hypothesis_slots,
        conditional_observations=rows or CONTRAST_CONFUSABLE_DEFAULT_ROWS,
        target_facets=target_facets,
        signature_error_types={"confusable_signature": ["conceptual_slip"]},
    )
    instrument = validate_and_compile_card(card, CONTRAST_CONFUSABLE_V1)
    repository.insert_probe_instrument_card(
        card_id=card.id,
        version=card.version,
        probe_family_template_id=CONTRAST_CONFUSABLE_V1.id,
        probe_family_template_version=CONTRAST_CONFUSABLE_V1.version,
        learning_object_id=learning_object_id,
        hypothesis_scope=list(card.hypotheses),
        card=card.as_dict(),
        compiled_likelihood_hash=instrument.compiled_likelihood_hash(),
        clock=clock,
    )
    for item_id in items:
        repository.link_probe_item_family(
            practice_item_id=item_id,
            instrument_card_id=card.id,
            instrument_card_version=card.version,
            clock=clock,
        )


def set_algorithm_version(paths: VaultPaths, version: str) -> None:
    """Rewrite learnloop.toml's algorithm_version in place.

    The basic vault is at the head; a test of an older tag's path pins it here,
    explicitly, so D2b/D7 can find it when that tag's code goes."""

    _set_algorithm_version_at(paths.root, version)


#: The basic vault's tag before refactor step D2a moved it to the head.
OLD_BASIC_VAULT_TAG = "mvp-0.6"


def pin_old_basic_vault(paths: VaultPaths) -> VaultPaths:
    """Put a basic vault back to what it was before D2a: ``mvp-0.6`` with an empty
    facet registry (the pre-KM2 contract), byte for byte.

    Only for a test that describes a path no head vault takes (D2a's record lists
    each and why); D2b and D7 port or retire them with that path. Returns the
    reloaded paths, since the old ones carry the head's configuration."""

    _set_algorithm_version_at(paths.root, OLD_BASIC_VAULT_TAG)
    write_yaml(paths.facets_path, {"schema_version": 1, "facets": []})
    vault = load_vault(paths.root)
    return VaultPaths(vault.root, vault.config)


def head_vault_at_latest(root: Path) -> None:
    """The migration-head fixture copied at ``root``, brought to the latest tag the way a vault reaches it: put at
    the capture tag's predecessor, then upgraded through every activation from there to the latest tag. Setting a
    tag at or above the capture tag directly skips what its activation does to the history (it freezes it), and a
    later rebuild refuses rather than make it up."""

    from learnloop.algorithm_versions import DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION, SUCCESSOR_CHAIN
    from learnloop.ops.upgrades import upgrade
    from tests.below_floor_upgrades import ALL_UPGRADES

    _set_algorithm_version_at(root, SUCCESSOR_CHAIN[SUCCESSOR_CHAIN.index(DIAGNOSIS_INPUT_CAPTURE_ALGORITHM_VERSION) - 1])
    # The capture tag is below the second floor: its row comes from the rows the floor removed.
    result = upgrade(root, to=SUCCESSOR_CHAIN[-1], clock=FrozenClock(NOW), links=ALL_UPGRADES)
    if not result.upgraded:
        raise AssertionError(f"the head fixture did not upgrade: {result.problems}")


def _set_algorithm_version_at(root: Path, version: str) -> None:
    toml_path = root / "learnloop.toml"
    text = toml_path.read_text(encoding="utf-8")
    updated, count = re.subn(
        r'algorithm_version = "[^"]+"',
        f'algorithm_version = "{version}"',
        text,
        count=1,
    )
    if count == 0:
        raise AssertionError("algorithm_version line not found in learnloop.toml")
    toml_path.write_text(updated, encoding="utf-8")
    _set_writer_fence_at(root, version)
    if is_below_floor(version):
        allow_below_floor(root)
    # The successors after ``version`` whose tag halves are gone: their switches serve that tag (D6 part 2).
    from tests.successor_switches import serve_as_at

    serve_as_at(root, version)


def _set_writer_fence_at(root: Path, version: str) -> None:
    """A vault put at ``version`` is at it in its database too, once a fence-aware activation has given it a tag
    (``learnloop.db.writer_fence``); before that it has none, and the config alone is its tag."""

    from learnloop.config import load_config

    database = VaultPaths(root, load_config(root / "learnloop.toml", load_environment=False)).sqlite_path
    if not database.exists():
        return
    with closing(sqlite3.connect(database)) as connection:
        if connection.execute("SELECT 1 FROM sqlite_master WHERE name = 'writer_fence'").fetchone() is not None:
            connection.execute("UPDATE writer_fence SET algorithm_version = ? WHERE id = 1", (version,))
            connection.commit()


def allow_below_floor(root: Path) -> None:
    """Let this test's vault at ``root`` open below the oldest supported tag (ADR-019).

    The suite's one allowance: set_algorithm_version and pin_old_basic_vault call it for an old tag, and a test
    that writes an old tag (or copies an old vault) any other way calls it itself, so every test that still opens
    a vault below the floor reaches it, and retiring the old code means emptying its callers. Production code
    never calls it (tests/test_version_floor.py)."""

    allow_below_floor_in_tests(root)


def write_facets(paths: VaultPaths, facets: list[dict], *, schema_version: int = 2) -> None:
    write_yaml(paths.facets_path, {"schema_version": schema_version, "facets": facets})


def seed_explanatory_source(
    root: Path,
    repository: Repository,
    *,
    source_id: str = "src_cited",
    revision_id: str = "rev_cited",
    extraction_id: str = "ext_cited",
    unit_id: str = "unit_cited",
    role: str = "primary_textbook",
) -> dict[str, str]:
    """A source-set member with one extracted span; returns a citation of it.

    A change to a registered facet's meaning must cite an explanatory span from
    a source set's selected units (the facet-meaning chokepoint,
    ``learnloop.content.facet_identity.authority``). Tests that reword a facet
    through a proposal cite this one. Idempotent.
    """

    from learnloop.ingest.hashing import extraction_request_hash, extraction_result_hash
    from learnloop.ingest.ir import IR_SCHEMA_VERSION, DocumentBlock, DocumentIR, DocumentUnit, ExtractionHealth
    from learnloop.vault.writer import upsert_source_set

    citation = {"extraction_id": extraction_id, "unit_id": unit_id, "span_id": "s1"}
    if repository.get_extraction_run(extraction_id) is None:
        now = NOW_ISO
        with repository.connection() as connection:
            connection.execute(
                "INSERT INTO source_artifacts(id, acquisition_kind, canonical_uri, created_at, updated_at) "
                "VALUES (?,?,?,?,?)",
                (source_id, "pdf", f"file:///{source_id}.pdf", now, now),
            )
            connection.execute(
                "INSERT INTO source_revisions(id, source_id, asset_hash, created_at) VALUES (?,?,?,?)",
                (revision_id, source_id, f"sha256:{revision_id}", now),
            )
            connection.commit()
        block = DocumentBlock.build(span_id="s1", block_type="Text", ordinal=1, section_path=["root"],
                                    text="The singular value decomposition factorizes a real matrix.")
        ir = DocumentIR(
            extractor="text", extractor_version="1", blocks=[block], assets=[], health=ExtractionHealth(),
            units=[DocumentUnit(unit_id=unit_id, label="Cited unit", ordinal=0, semantic_hash=f"sha256:{unit_id}",
                                page_start=1, page_end=1, span_ids=["s1"])],
        )
        request_hash = extraction_request_hash(revision_id=revision_id, extractor=ir.extractor,
                                               extractor_version=ir.extractor_version, config=None,
                                               ir_schema_version=IR_SCHEMA_VERSION)
        clock = FrozenClock(NOW)
        repository.insert_extraction_run(id=extraction_id, revision_id=revision_id, extractor=ir.extractor,
                                         extractor_version=ir.extractor_version, extraction_request_hash=request_hash,
                                         ir_schema_version=IR_SCHEMA_VERSION, config=None, status="running",
                                         clock=clock)
        repository.persist_document_ir(extraction_id, ir)
        repository.complete_extraction_run(extraction_id,
                                           extraction_result_hash=extraction_result_hash(request_hash, ir),
                                           clock=clock)
    vault = load_vault(root)
    if not any(member.revision_id == revision_id for source_set in vault.source_sets for member in source_set.members):
        subject_id = next(iter(vault.subjects), "linear-algebra")
        upsert_source_set(root, {
            "id": f"set_{source_id}", "subject_id": subject_id, "title": "Cited source",
            "members": [{"source_id": source_id, "revision_id": revision_id, "default_role": role,
                         "scope": [{"unit_id": unit_id}], "priority": 1}],
        }, clock=FrozenClock(NOW))
    return citation


def add_followup_item(root: Path, item_id: str = "pi_svd_define_002") -> None:
    upsert_practice_item(
        root,
        {
            "id": item_id,
            "learning_object_id": "lo_svd_definition",
            "subjects": None,
            "practice_mode": "short_answer",
            "attempt_types_allowed": ["independent_attempt"],
            "evidence_facets": ["recall"],
            "evidence_weights": {"recall": 1.0},
            "prompt": "Follow-up: define SVD again.",
            "expected_answer": "A matrix factorization into U, Sigma, and V transpose.",
            "grading_rubric": {
                "max_points": 4,
                "criteria": [{"id": "correctness", "points": 4, "description": "Correct definition."}],
                "fatal_errors": [],
            },
            "created_at": NOW_ISO,
            "updated_at": NOW_ISO,
        },
        clock=FrozenClock(NOW),
    )


def report_sqlite_version(monkeypatch, version: tuple[int, int, int]) -> None:
    """Make the linked SQLite report ``version`` for the WAL-reset gate.

    Only the reported version changes; the library that runs is the linked one.
    """

    import sqlite3

    monkeypatch.setattr(sqlite3, "sqlite_version_info", tuple(version))
    monkeypatch.setattr(sqlite3, "sqlite_version", ".".join(str(part) for part in version))


def production_journal_mode() -> str:
    """The journal mode the production path gives a vault on this runtime."""

    from learnloop.db.connection import wal_reset_bug_fixed

    return "wal" if wal_reset_bug_fixed() else "delete"


# ── Learner field F2 (Slice A Phase 6) ───────────────────────────────────────

PLACEMENT_LOS = {
    # lo id: (concept, prerequisite concepts, {item id: authored difficulty})
    "lo_eigen_basics": ("eigenvalues", [], {"pi_eig_easy": 0.2, "pi_eig_mid": 0.5, "pi_eig_hard": 0.8}),
    "lo_spectral": ("spectral_theorem", ["eigenvalues"], {"pi_spec_easy": 0.3, "pi_spec_hard": 0.7}),
    "lo_diag": ("diagonalization", [], {"pi_diag_easy": 0.25, "pi_diag_mid": 0.45, "pi_diag_hard": 0.75}),
}


def create_placement_vault(
    root: Path,
    *,
    version: str = LATEST_ALGORITHM_VERSION,
    placement_toml: str | None = None,
) -> VaultPaths:
    """The basic vault plus three never-practised LOs outside any goal.

    ``lo_spectral`` declares ``eigenvalues`` (``lo_eigen_basics``) as its
    prerequisite, so it sits one layer below it. Items carry authored
    difficulties so the incumbent's predicted success orders them. The default
    tag is the head; a successor test names its predecessor's tag.
    """

    paths = create_basic_vault(root)
    concepts = {
        "singular_value_decomposition": {
            "title": "Singular Value Decomposition", "type": "procedure", "aliases": ["SVD"],
            "description": "Matrix factorization.", "tags": [], "created_at": NOW_ISO, "updated_at": NOW_ISO,
        }
    }
    for lo_id, (concept, prerequisites, items) in PLACEMENT_LOS.items():
        concepts[concept] = {
            "title": concept.replace("_", " ").title(), "type": "concept", "aliases": [],
            "description": f"{concept}.", "tags": [], "created_at": NOW_ISO, "updated_at": NOW_ISO,
        }
        write_yaml(
            paths.learning_object_path("linear-algebra", lo_id),
            {
                "schema_version": 1, "id": lo_id, "title": concept.replace("_", " ").title(),
                "subjects": ["linear-algebra"], "concept": concept, "knowledge_type": "definition",
                "status": "active", "contradicts": None, "summary": f"About {concept}.",
                "prerequisites": prerequisites, "confusables": [], "difficulty_prior": 0.5, "tags": [],
                "provenance": {"origin": "human", "source_refs": []},
                "created_at": NOW_ISO, "updated_at": NOW_ISO,
            },
        )
        for item_id, difficulty in items.items():
            write_yaml(
                paths.practice_item_path("linear-algebra", item_id),
                {
                    "schema_version": 1, "id": item_id, "learning_object_id": lo_id, "subjects": None,
                    "practice_mode": "short_answer",
                    "attempt_types_allowed": ["independent_attempt", "hinted_attempt", "dont_know"],
                    "evidence_facets": ["recall"], "evidence_weights": {"recall": 1.0},
                    "prompt": f"Question {item_id}.", "expected_answer": f"Answer {item_id}.",
                    "difficulty": difficulty, "tags": [], "hints": ["A hint."],
                    "hint_policy": {
                        "max_useful_hints": 1,
                        "fsrs_rating_cap_by_hint": {"1": "good"},
                        "mastery_alpha_dampening_by_hint": {"1": 0.5},
                    },
                    "grading_rubric": {
                        "max_points": 4,
                        "criteria": [{"id": "correctness", "points": 4, "description": "Correct."}],
                        "fatal_errors": [],
                    },
                    "provenance": {"origin": "human", "source_refs": []},
                    "created_at": NOW_ISO, "updated_at": NOW_ISO,
                },
            )
    write_yaml(paths.concepts_path, {"schema_version": 1, "concepts": concepts})
    set_algorithm_version(paths, version)
    if placement_toml:
        append_config_toml(paths.root, placement_toml)
    vault = load_vault(paths.root)
    return VaultPaths(vault.root, vault.config)


#: RO5's randomized cold check at its declared zero, which serves the predecessor exactly (a ``plan_toml``
#: fragment). With the arm on, the day's first boundary places a cold check of an unseen item as its own block
#: before the plan's first decision (seeded on the date): one more block, an unseen item planned whatever the
#: lanes or admission say, and minutes off the budget. A test whose subject is the plan's lanes, blocks or
#: decisions takes the arm at zero; a test of the check itself leaves it on.
RANDOMIZED_CHECKS_OFF = '[router_objective]\ncheck_rate = "off"\n'


def create_daily_plan_vault(
    root: Path,
    *,
    learning_objects: dict[str, list[tuple[str, float | None]]] | None = None,
    version: str = LATEST_ALGORITHM_VERSION,
    plan_toml: str | None = None,
) -> VaultPaths:
    """The placement vault plus extra LOs whose items carry ``expected_minutes``.

    ``learning_objects`` maps an LO id to ``[(item_id, expected_minutes)]``. With
    no latency history an item's daily-plan estimate (§6.4) is its expected
    minutes (3.0 when None) plus the default 0.5 minutes of feedback, so tests
    control block sizes exactly. The default tag is the head, the path every real
    vault serves; a test of a predecessor names its tag or turns its switch off.
    """

    paths = create_placement_vault(root, version=version)
    for lo_id, items in (learning_objects or {}).items():
        concept = lo_id.removeprefix("lo_")
        write_yaml(
            paths.learning_object_path("linear-algebra", lo_id),
            {
                "schema_version": 1, "id": lo_id, "title": concept.replace("_", " ").title(),
                "subjects": ["linear-algebra"], "concept": "singular_value_decomposition",
                "knowledge_type": "definition", "status": "active", "contradicts": None,
                "summary": f"About {concept}.", "prerequisites": [], "confusables": [],
                "difficulty_prior": 0.5, "tags": [], "provenance": {"origin": "human", "source_refs": []},
                "created_at": NOW_ISO, "updated_at": NOW_ISO,
            },
        )
        for item_id, minutes in items:
            payload = {
                "schema_version": 1, "id": item_id, "learning_object_id": lo_id, "subjects": None,
                "practice_mode": "short_answer",
                "attempt_types_allowed": ["independent_attempt", "hinted_attempt", "dont_know"],
                "evidence_facets": ["recall"], "evidence_weights": {"recall": 1.0},
                "prompt": f"Question {item_id}.", "expected_answer": f"Answer {item_id}.",
                "difficulty": 0.5, "tags": [], "hints": ["A hint."],
                "hint_policy": {
                    "max_useful_hints": 1,
                    "fsrs_rating_cap_by_hint": {"1": "good"},
                    "mastery_alpha_dampening_by_hint": {"1": 0.5},
                },
                "grading_rubric": {
                    "max_points": 4,
                    "criteria": [{"id": "correctness", "points": 4, "description": "Correct."}],
                    "fatal_errors": [],
                },
                "provenance": {"origin": "human", "source_refs": []},
                "created_at": NOW_ISO, "updated_at": NOW_ISO,
            }
            if minutes is not None:
                payload["expected_minutes"] = minutes
            write_yaml(paths.practice_item_path("linear-algebra", item_id), payload)
    if plan_toml:
        append_config_toml(paths.root, plan_toml)
    vault = load_vault(paths.root)
    return VaultPaths(vault.root, vault.config)
