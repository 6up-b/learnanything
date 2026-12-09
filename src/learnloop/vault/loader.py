from __future__ import annotations

import hashlib
import os
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from stat import S_ISDIR
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError
from ruamel.yaml.error import YAMLError

from learnloop.clock import Clock, utc_now_iso
from learnloop.config import load_config, write_default_config
from learnloop.ids import kebab_case, snake_case
from learnloop.version_floor import refuse_below_floor
from learnloop.vault.models import (
    ActivityFamily,
    Concept,
    ConceptGraph,
    ConceptsFile,
    DefaultRubric,
    EvidenceFacetsFile,
    DoctorIssue,
    ErrorTypesFile,
    GoalsFile,
    LearningObject,
    recipe_components,
    LoadedVault,
    Note,
    PracticeItem,
    RelationsFile,
    SourceSetsFile,
    Subject,
    SubjectMetadata,
)
from learnloop.vault.facet_fingerprint import semantic_fingerprint
from learnloop.vault.lifecycle import learner_text_gap_creations, learner_text_gap_edge_in_effect
from learnloop.vault.paths import VaultPaths, find_vault_root
from learnloop.db import writer_fence
from learnloop.vault.yaml_io import (
    read_markdown_frontmatter_data,
    read_markdown_with_frontmatter,
    read_yaml_data,
    write_markdown_with_frontmatter,
    write_yaml,
)

T = TypeVar("T", bound=BaseModel)
YamlFileReader = Callable[[Path], dict[str, Any]]


def _load_yaml_model(
    path: Path,
    model: type[T],
    issues: list[DoctorIssue],
    read_yaml_file: YamlFileReader = read_yaml_data,
) -> T | None:
    if not path.exists():
        return None
    try:
        return model.model_validate(read_yaml_file(path))
    except (OSError, ValueError, ValidationError, YAMLError) as exc:
        issues.append(DoctorIssue("yaml:invalid", f"{path.name} could not be loaded: {exc}", path))
        return None


def _load_markdown_model(
    path: Path,
    model: type[T],
    issues: list[DoctorIssue],
) -> tuple[T | None, str]:
    if not path.exists():
        return None, ""
    try:
        metadata, body = read_markdown_frontmatter_data(path)
        return model.model_validate(metadata), body
    except (OSError, ValueError, ValidationError, YAMLError) as exc:
        issues.append(DoctorIssue("markdown:invalid_frontmatter", f"{path.name} frontmatter is invalid: {exc}", path))
        return None, ""


#: Why vault loads are refused in this context (an adaptive-difficulty operation: it reads only its
#: projected vault; the AD23 redesign), or None.
_LOADS_FORBIDDEN: ContextVar[str | None] = ContextVar("vault_loads_forbidden", default=None)


@contextmanager
def vault_loads_forbidden(reason: str | None) -> Iterator[None]:
    """Refuse :func:`load_vault` in this context (``reason``), or allow it again (None)."""

    token = _LOADS_FORBIDDEN.set(reason)
    try:
        yield
    finally:
        _LOADS_FORBIDDEN.reset(token)


#: Seconds a secondary process reuses a content fingerprint before it stats the
#: vault's files again: the freshness bound for a change another process made
#: (mobile spec §3.1, G12). A guardrail on stat cost, not a model parameter.
CONTENT_FINGERPRINT_TTL_SECONDS = 2.0
#: The kinds of file :func:`load_vault` reads (YAML, the TOML config, Markdown
#: subjects and notes).
_CONTENT_SUFFIXES = (".yaml", ".yml", ".toml", ".md")
#: Directories at the vault's root that are not vault content: dot-directories
#: (``.learnloop`` machine-local state, ``.git``), the raw source store and
#: tooling caches. Pruned at the root only: the loader reads every directory
#: under ``subjects/`` whatever its name (a subject may be called
#: ``canonical-sources``), so nothing below the root is skipped by name.
_ROOT_SKIP_DIRS = frozenset({"canonical-sources", "node_modules", "__pycache__"})


#: The key suffix of a symbolic link's own entry in :func:`content_files`. NUL
#: never occurs in a path, so a link's entry cannot collide with a file's.
LINK_ENTRY_SUFFIX = "\0link"


def content_files(root: Path) -> dict[str, tuple[int, int]]:
    """``{relative path: (size, mtime_ns)}`` for every file :func:`load_vault` can read.

    A superset of what the loader opens, chosen by suffix rather than by
    repeating the loader's walk, so a reader added to the loader is covered
    without an edit here (``tests/test_secondary_attach.py`` pins that every
    file a load opens is in this set, for nonstandard subject names and
    linked content too). A file outside the loader's walk that changes costs
    a secondary one extra reload, never a stale vault.

    Paths are the loader's. Directory symlinks are followed, as the loader's
    ``Path`` operations follow them, and every name a file is reachable by is
    kept: a directory with two names (``a-sources -> sources``) is listed
    under both, so a check that looks a file up by the name the loader uses
    (the empty source-sets check) always finds it (re-review F5). Only a link
    back to a directory on its own path (a cycle) is not descended.

    Link topology is part of the set (re-review F3): each symlink to a
    directory or a content file has an entry of its own, ``<path>`` +
    :data:`LINK_ENTRY_SUFFIX`, holding its target's ``(st_dev, st_ino)``, so
    retargeting a link changes the fingerprint even when the new target's
    files have the old ones' names, sizes and mtimes. File stats follow links,
    so an edit to a linked file's target changes its entry.
    """

    root_text = os.fspath(root)
    files: dict[str, tuple[int, int]] = {}
    try:
        root_stat = os.stat(root_text)
    except OSError:
        return files
    # Each directory to walk, with the identities of it and its ancestors on this path.
    pending = [(root_text, frozenset({(root_stat.st_dev, root_stat.st_ino)}))]
    while pending:
        directory, ancestors = pending.pop()
        try:
            with os.scandir(directory) as listing:
                entries = sorted(listing, key=lambda entry: entry.name)
        except OSError:  # removed, or unreadable, since it was listed
            continue
        for entry in entries:
            try:
                linked = entry.is_symlink()
                stat = os.stat(entry.path)  # follows links
            except OSError:  # removed between the listing and the stat, or a dangling link
                continue
            relative = os.path.relpath(entry.path, root_text)
            identity = (stat.st_dev, stat.st_ino)
            if S_ISDIR(stat.st_mode):
                if directory == root_text and (entry.name.startswith(".") or entry.name in _ROOT_SKIP_DIRS):
                    continue
                if linked:
                    files[relative + LINK_ENTRY_SUFFIX] = identity
                if identity not in ancestors:
                    pending.append((entry.path, ancestors | {identity}))
            elif entry.name.endswith(_CONTENT_SUFFIXES):
                files[relative] = (stat.st_size, stat.st_mtime_ns)
                if linked:
                    files[relative + LINK_ENTRY_SUFFIX] = identity
    return files


def content_digest(files: dict[str, tuple[int, int]]) -> str:
    """One digest over path, size and mtime of ``files`` (:func:`content_files`), and its link entries."""

    text = "\n".join(f"{path}\t{size}\t{mtime}" for path, (size, mtime) in sorted(files.items()))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def vault_content_fingerprint(root: Path) -> str:
    """The vault's content fingerprint: path, size and mtime of the files the loader reads.

    A secondary process (``SidecarContext.load_secondary``, the chat runtime)
    compares it with the one taken before its last load and reloads on a
    difference. The mobile spec's count-and-newest-mtime form is contained in
    it; path and size also catch a rename, or a copy that keeps an older mtime,
    and each symlink's target identity catches a retargeted link.
    The database is never fingerprinted: WAL makes its mtime meaningless, and
    every connection reads it fresh.
    """

    return content_digest(content_files(Path(root)))


#: Loads tried while the vault's files change under them, and the pause
#: between: guardrails on a reader's retry cost, not model parameters.
SETTLE_ATTEMPTS = 3
SETTLE_PAUSE_SECONDS = 0.05


@dataclass(frozen=True)
class SettledLoad:
    """A vault load checked against the files it was read from.

    ``fingerprint`` is the content fingerprint the files had both before and
    after the load, or None when no attempt settled (the files kept changing,
    or the source-sets file was caught empty mid-rewrite): such a ``vault``
    must not be trusted for protection. ``verified_at`` is the
    ``time.monotonic()`` reading taken just before the after-load fingerprint
    was collected: the snapshot is known current as of then, so a freshness
    window (G12) starts there, never at publication.
    """

    vault: LoadedVault
    fingerprint: str | None
    verified_at: float

    @property
    def settled(self) -> bool:
        return self.fingerprint is not None


def settled_load_vault(
    root: Path,
    *,
    load: Callable[[Path], LoadedVault] | None = None,
    fingerprint: str | None = None,
    attempts: int = SETTLE_ATTEMPTS,
    pause_seconds: float = SETTLE_PAUSE_SECONDS,
) -> SettledLoad:
    """Load the vault while another process may be writing it (a secondary's read).

    The desktop rewrites YAML in place (truncate, then write), so a load can
    read a half-written or empty file: an empty ``source_sets.yaml`` parses as
    no source sets, without an issue, and exam protection would vanish from
    the snapshot. A load is kept only when the files' fingerprint is the same
    before and after it and the source-sets file is not empty; otherwise it is
    tried again, up to ``attempts`` times. ``fingerprint`` is one the caller
    took before this call (else it is taken here); ``load`` defaults to
    :func:`load_vault`.
    """

    vault_root = Path(root)
    read = load if load is not None else load_vault
    before = fingerprint if fingerprint is not None else vault_content_fingerprint(vault_root)
    vault: LoadedVault | None = None
    verified_at = time.monotonic()
    for attempt in range(max(1, int(attempts))):
        if attempt:
            time.sleep(pause_seconds)
        vault = read(vault_root)
        verified_at = time.monotonic()
        after = content_files(vault_root)
        digest = content_digest(after)
        if digest == before and not _source_sets_caught_empty(vault_root, vault, after):
            return SettledLoad(vault=vault, fingerprint=digest, verified_at=verified_at)
        before = digest
    assert vault is not None
    return SettledLoad(vault=vault, fingerprint=None, verified_at=verified_at)


def _source_sets_caught_empty(root: Path, vault: LoadedVault, files: dict[str, tuple[int, int]]) -> bool:
    """The source-sets file is empty: a writer truncated it to rewrite it."""

    try:
        path = VaultPaths(root, vault.config).source_sets_path
        relative = os.path.relpath(path, root)
    except (OSError, ValueError):
        return True
    found = files.get(relative)
    if found is None:
        # Not in the snapshot under the loader's name (re-review F5: never assume
        # "not empty" from a missing entry): look at the file itself.
        try:
            return os.stat(path).st_size == 0
        except FileNotFoundError:
            return False  # no source-sets file: nothing to protect, and the load saw none
        except OSError:
            return True
    return found[0] == 0


def refuse_vault_below_floor(vault_root: Path) -> None:
    """Raise :class:`learnloop.version_floor.BelowOldestSupported` when the vault at ``vault_root`` is below the
    oldest supported tag, reading only its ``learnloop.toml`` (no environment).

    For the doors that write or read before they load the vault, or never load it (a config repair, a project
    store, a token, a source set): :func:`load_vault` refuses too, but only when it runs. A missing or unreadable
    config is left to the command's own load to report (``doctor`` reports it)."""

    config_path = Path(vault_root) / "learnloop.toml"
    if not config_path.is_file():
        return
    try:
        config = load_config(config_path, load_environment=False)
    except Exception:  # noqa: BLE001 - the command's own load reports an unreadable config
        return
    refuse_below_floor(Path(vault_root), config)


def load_vault(
    root: Path | None = None,
    *,
    read_yaml_file: YamlFileReader = read_yaml_data,
    load_environment: bool = True,
) -> LoadedVault:
    """Parse every vault file into a ``LoadedVault``; problems become ``issues``.

    ``read_yaml_file`` lets a caller that has already parsed the same files
    (doctor) hand in its parsed copies. Offline evaluation passes
    ``load_environment=False`` to avoid dotenv and global settings.
    """

    if _LOADS_FORBIDDEN.get() is not None:
        raise RuntimeError(f"load_vault refused: {_LOADS_FORBIDDEN.get()}")
    vault_root = root.resolve() if root else find_vault_root(Path.cwd())
    config = (
        load_config(vault_root / "learnloop.toml")
        if load_environment
        else load_config(vault_root / "learnloop.toml", load_environment=False)
    )
    # Every door loads the vault here, so one check refuses a vault below the oldest supported tag everywhere.
    refuse_below_floor(vault_root, config)
    paths = VaultPaths(vault_root, config)
    # The writer fence: this process's connections to the vault's database write under the tag it loaded last.
    writer_fence.observe(paths.sqlite_path, config.algorithms.algorithm_version)
    issues: list[DoctorIssue] = []
    loaded = LoadedVault(root=vault_root, config=config, issues=issues)

    concepts_file = _load_yaml_model(paths.concepts_path, ConceptsFile, issues, read_yaml_file)
    if concepts_file:
        loaded.concepts = concepts_file.concepts

    relations_file = _load_yaml_model(paths.relations_path, RelationsFile, issues, read_yaml_file)

    goals_file = _load_yaml_model(paths.goals_path, GoalsFile, issues, read_yaml_file)
    if goals_file:
        loaded.goals = goals_file.goals

    source_sets_file = _load_yaml_model(paths.source_sets_path, SourceSetsFile, issues, read_yaml_file)
    if source_sets_file:
        loaded.source_sets = source_sets_file.source_sets
        # An empty file parses as no source sets, with no error. The snapshot must say so for as long as it
        # lives: a gate that only re-reads the file would pass once the file is restored, and the snapshot
        # would still hold no exam membership.
        try:
            empty = paths.source_sets_path.is_file() and not paths.source_sets_path.read_bytes().strip()
        except OSError:
            empty = True
        if empty:
            issues.append(DoctorIssue(
                "yaml:empty", f"{paths.source_sets_path.name} was empty when it loaded", paths.source_sets_path))

    error_types_file = _load_yaml_model(paths.error_types_path, ErrorTypesFile, issues, read_yaml_file)
    if error_types_file:
        loaded.error_types = {error_type.id: error_type for error_type in error_types_file.error_types}

    facets_file = _load_yaml_model(paths.facets_path, EvidenceFacetsFile, issues, read_yaml_file)
    if facets_file:
        for facet in facets_file.facets:
            if not facet.semantic_fingerprint:
                facet.semantic_fingerprint = semantic_fingerprint(facet)
        loaded.evidence_facets = {facet.id: facet for facet in facets_file.facets}
        loaded.facet_aliases = _facet_aliases(facets_file)

    rubrics_root = vault_root / "rubrics"
    if rubrics_root.exists():
        for rubric_path in sorted(rubrics_root.glob("*.yaml")):
            default_rubric = _load_yaml_model(rubric_path, DefaultRubric, issues, read_yaml_file)
            if default_rubric is None:
                continue
            practice_mode = default_rubric.applies_to.practice_mode
            if practice_mode in loaded.default_rubrics:
                issues.append(
                    DoctorIssue(
                        "rubric:duplicate_default",
                        f"Duplicate default rubric for practice mode {practice_mode}",
                        rubric_path,
                    )
                )
                continue
            loaded.default_rubrics[practice_mode] = default_rubric.rubric

    subjects_root = vault_root / "subjects"
    if subjects_root.exists():
        for subject_dir in sorted(path for path in subjects_root.iterdir() if path.is_dir()):
            _load_subject_dir(subject_dir, loaded, read_yaml_file)

    if relations_file:
        # A learner-text gap edge whose switch is off stays in the file but
        # out of the loaded graph (its kill switch, Codex review F10). Read
        # once the LOs are: a created LO's provenance names the creation
        # edges written before their origin was recorded (re-review F7).
        creations = learner_text_gap_creations(loaded.learning_objects.values())
        loaded.edges = [
            edge for edge in relations_file.edges if learner_text_gap_edge_in_effect(config, edge, creations)
        ]

    _validate_loaded_vault(loaded)
    return loaded


def _load_subject_dir(subject_dir: Path, loaded: LoadedVault, read_yaml_file: YamlFileReader) -> None:
    subject_id = subject_dir.name
    subject_md = subject_dir / "subject.md"
    metadata, body = _load_markdown_model(subject_md, SubjectMetadata, loaded.issues)
    if metadata is None:
        loaded.issues.append(DoctorIssue("subject:missing_metadata", f"Missing valid subject.md for {subject_id}", subject_md))
        return

    graph_path = subject_dir / "concept-graph.yaml"
    graph = _load_yaml_model(graph_path, ConceptGraph, loaded.issues, read_yaml_file)
    if graph is None:
        graph = ConceptGraph(subject=metadata.id)
        loaded.issues.append(DoctorIssue("subject:missing_graph", f"Missing concept-graph.yaml for {subject_id}", graph_path))

    loaded.subjects[metadata.id] = Subject(metadata=metadata, body=body, graph=graph, path=subject_md)

    for lo_path in sorted((subject_dir / "learning-objects").glob("*.yaml")):
        learning_object = _load_yaml_model(lo_path, LearningObject, loaded.issues, read_yaml_file)
        if learning_object:
            learning_object = _canonicalized_learning_object_facets(loaded, learning_object)
            if learning_object.id in loaded.learning_objects:
                loaded.issues.append(DoctorIssue("learning_object:duplicate_id", f"Duplicate learning object id {learning_object.id}", lo_path))
            loaded.learning_objects[learning_object.id] = learning_object
            if learning_object.subjects and learning_object.subjects[0] != subject_id:
                loaded.issues.append(
                    DoctorIssue(
                        "learning_object:folder_subject_mismatch",
                        f"{learning_object.id} primary subject is {learning_object.subjects[0]}, not folder {subject_id}",
                        lo_path,
                    )
                )

    for family_path in sorted((subject_dir / "activity-families").glob("*.yaml")):
        family = _load_yaml_model(family_path, ActivityFamily, loaded.issues, read_yaml_file)
        if family:
            if family.id in loaded.activity_families:
                loaded.issues.append(DoctorIssue("activity_family:duplicate_id", f"Duplicate family {family.id}", family_path))
            loaded.activity_families[family.id] = family

    for pi_path in sorted((subject_dir / "practice-items").glob("*.yaml")):
        practice_item = load_practice_item_file(pi_path, loaded, read_yaml_file=read_yaml_file)
        if practice_item:
            if practice_item.id in loaded.practice_items:
                loaded.issues.append(DoctorIssue("practice_item:duplicate_id", f"Duplicate practice item id {practice_item.id}", pi_path))
            loaded.practice_items[practice_item.id] = practice_item

    for note_path in sorted((subject_dir / "notes").glob("*.md")):
        note = _load_note(note_path, loaded.root, subject_id, loaded.issues)
        if note:
            loaded.notes[note.id] = note


def _load_note(path: Path, root: Path, folder_subject: str, issues: list[DoctorIssue]) -> Note | None:
    try:
        metadata, body = read_markdown_frontmatter_data(path)
        relative = path.relative_to(root).as_posix()
        if not metadata:
            metadata = {
                "id": "note_" + snake_case(path.with_suffix("").name),
                "subjects": [folder_subject],
                "source_type": "learner_note",
            }
        metadata.setdefault("subjects", [folder_subject])
        metadata["path"] = relative
        metadata["body"] = body
        return Note.model_validate(metadata)
    except (OSError, ValueError, ValidationError, YAMLError) as exc:
        issues.append(DoctorIssue("note:invalid", f"{path.name} could not be loaded: {exc}", path))
        return None


def _validate_loaded_vault(loaded: LoadedVault) -> None:
    for family in loaded.activity_families.values():
        if family.learning_object_id not in loaded.learning_objects:
            loaded.issues.append(DoctorIssue(
                "activity_family:missing_learning_object",
                f"{family.id} references missing learning object {family.learning_object_id}", None,
            ))
    for item_id, item in loaded.practice_items.items():
        if item.family_id is not None:
            family = loaded.activity_families.get(item.family_id)
            if family is None:
                loaded.issues.append(DoctorIssue(
                    "practice_item:missing_activity_family",
                    f"{item_id} references missing activity family {item.family_id}", None,
                ))
            elif family.learning_object_id != item.learning_object_id:
                loaded.issues.append(DoctorIssue(
                    "practice_item:family_learning_object_mismatch",
                    f"{item_id} and activity family {family.id} must share a learning object", None,
                ))
        if item.learning_object_id not in loaded.learning_objects:
            loaded.issues.append(
                DoctorIssue(
                    "practice_item:missing_learning_object",
                    f"{item_id} references missing learning object {item.learning_object_id}",
                    None,
                )
            )
    for lo_id, learning_object in loaded.learning_objects.items():
        if learning_object.concept not in loaded.concepts:
            loaded.issues.append(
                DoctorIssue("learning_object:missing_concept", f"{lo_id} references missing concept {learning_object.concept}", None)
            )
        for subject in learning_object.subjects:
            if subject not in loaded.subjects:
                loaded.issues.append(DoctorIssue("learning_object:missing_subject", f"{lo_id} references missing subject {subject}", None))
    # Rubric fatal ids are item-local observable signatures, not entries in the
    # domain-general causal mechanism taxonomy. A signature may optionally link
    # to a durable misconception via ``misconception_id``; forcing its id into
    # errors/error_types.yaml conflates the detector with the cause it helps
    # discriminate.


def _facet_aliases(facets_file: EvidenceFacetsFile) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for facet in facets_file.facets:
        aliases[facet.id] = facet.id
        for alias in facet.aliases:
            aliases[alias] = facet.id
    return aliases


def _canonicalized_practice_item_facets(loaded: LoadedVault, item: PracticeItem) -> PracticeItem:
    if not loaded.facet_aliases:
        return item

    def canonical(raw: str) -> str:
        return loaded.canonical_facet_id(raw)

    evidence_facets = list(dict.fromkeys(canonical(facet) for facet in item.evidence_facets))
    evidence_weights: dict[str, float] = {}
    for facet, weight in item.evidence_weights.items():
        canonical_facet = canonical(facet)
        evidence_weights[canonical_facet] = evidence_weights.get(canonical_facet, 0.0) + float(weight)
    criterion_facet_weights: dict[str, dict[str, float]] = {}
    for criterion_id, weights in item.criterion_facet_weights.items():
        mapped: dict[str, float] = {}
        for facet, weight in weights.items():
            canonical_facet = canonical(facet)
            mapped[canonical_facet] = mapped.get(canonical_facet, 0.0) + float(weight)
        criterion_facet_weights[criterion_id] = mapped
    repair_targets = list(dict.fromkeys(canonical(facet) for facet in item.repair_targets))
    update: dict[str, Any] = {
        "evidence_facets": evidence_facets,
        "evidence_weights": evidence_weights,
        "criterion_facet_weights": criterion_facet_weights,
        "repair_targets": repair_targets,
    }
    # Every other facet reference resolves through the aliases too (a facet
    # merged into another keeps its id as an alias; facet identity, handoff §4).
    # Only references that ARE aliases change, so a vault without alias
    # references loads exactly as before.
    rubric = item.grading_rubric
    if rubric is not None and any(
        target.facet != canonical(target.facet) for criterion in rubric.criteria for target in criterion.targets
    ):
        update["grading_rubric"] = rubric.model_copy(update={"criteria": [
            criterion.model_copy(update={"targets": _collapsed_alias_targets(criterion.targets, canonical)})
            for criterion in rubric.criteria
        ]})
    if any(profile.facet_id and profile.facet_id != canonical(profile.facet_id) for profile in item.discrimination_profiles):
        update["discrimination_profiles"] = [
            profile.model_copy(update={"facet_id": canonical(profile.facet_id)}) if profile.facet_id else profile
            for profile in item.discrimination_profiles
        ]
    if item.differing_component is not None and item.differing_component.facet != canonical(item.differing_component.facet):
        update["differing_component"] = item.differing_component.model_copy(
            update={"facet": canonical(item.differing_component.facet)}
        )
    hunt = item.error_hunt
    if hunt is not None and any(plant.facet_id and plant.facet_id != canonical(plant.facet_id) for plant in hunt.planted_errors):
        update["error_hunt"] = hunt.model_copy(update={"planted_errors": [
            plant.model_copy(update={"facet_id": canonical(plant.facet_id)}) if plant.facet_id else plant
            for plant in hunt.planted_errors
        ]})
    return item.model_copy(update=update)


#: Strongest first: a collapsed recipe requirement keeps the strongest modality.
_MODALITY_RANK = {"hard": 0, "path_specific": 1, "facilitating": 2, "instructional_order": 3}


def _collapsed_alias_targets(targets: list[Any], canonical: Any) -> list[Any]:
    """Criterion targets with aliases resolved, one per canonical (facet, capability).

    Two targets that alias resolution makes identical (a criterion that named
    both facets of a merge) are one observation of one cell: kept once, at the
    first position, with the stronger role (``primary`` over ``supporting``).
    Otherwise the projection would split the criterion's mass over two copies,
    discount the second as a repeat, and read one cause of a failure as two
    (review F1). Duplicates authored without an alias are left as written.
    """

    out: list[Any] = []
    index_of: dict[tuple[str, str], int] = {}
    aliased: set[tuple[str, str]] = set()
    for target in targets:
        resolved = canonical(target.facet)
        key = (resolved, target.capability)
        via_alias = resolved != target.facet
        if key in index_of and (via_alias or key in aliased):
            kept = out[index_of[key]]
            if target.role == "primary" and kept.role != "primary":
                out[index_of[key]] = kept.model_copy(update={"role": "primary"})
            aliased.add(key)
            continue
        if key not in index_of:
            index_of[key] = len(out)
        if via_alias:
            aliased.add(key)
        out.append(target if not via_alias else target.model_copy(update={"facet": resolved}))
    return out


def _collapsed_alias_components(values: list[Any], canonical: Any) -> list[Any]:
    """Recipe components with aliases resolved, one per canonical (facet, capability).

    The recipe analogue of :func:`_collapsed_alias_targets`: a recipe that
    required both merged facets requires the survivor once (with the stronger
    modality), so its readiness is not the survivor's squared.
    """

    out: list[Any] = []
    index_of: dict[tuple[str, str], int] = {}
    aliased: set[tuple[str, str]] = set()
    for value in values:
        resolved = canonical(value.facet)
        key = (resolved, value.capability)
        via_alias = resolved != value.facet
        if key in index_of and (via_alias or key in aliased):
            kept = out[index_of[key]]
            if _MODALITY_RANK.get(value.modality, 9) < _MODALITY_RANK.get(kept.modality, 9):
                out[index_of[key]] = kept.model_copy(update={"modality": value.modality})
            aliased.add(key)
            continue
        if key not in index_of:
            index_of[key] = len(out)
        if via_alias:
            aliased.add(key)
        out.append(value if not via_alias else value.model_copy(update={"facet": resolved}))
    return out


def _canonicalized_learning_object_facets(loaded: LoadedVault, learning_object: LearningObject) -> LearningObject:
    """Recipe components name canonical facets: an alias resolves at load.

    Mirrors the practice-item canonicalization. A learning object whose
    recipes reference no alias is returned unchanged.
    """

    if not loaded.facet_aliases:
        return learning_object

    def canonical(raw: str) -> str:
        return loaded.canonical_facet_id(raw)

    def component(value: Any) -> Any:
        return value if value is None or value.facet == canonical(value.facet) else value.model_copy(
            update={"facet": canonical(value.facet)}
        )

    def components(values: list[Any]) -> list[Any]:
        return _collapsed_alias_components(values, canonical)

    if not any(
        item.facet != canonical(item.facet)
        for blueprint in learning_object.blueprints
        for recipe in blueprint.recipes
        for item in recipe_components(recipe)
    ):
        return learning_object
    return learning_object.model_copy(update={"blueprints": [
        blueprint.model_copy(update={"recipes": [
            recipe.model_copy(update={
                "all_of": components(recipe.all_of),
                "any_of": components(recipe.any_of),
                "integration": component(recipe.integration),
            })
            for recipe in blueprint.recipes
        ]})
        for blueprint in learning_object.blueprints
    ]})


def subject_directories(root: Path) -> list[Path]:
    """The subject folders whose items :func:`load_vault` reads, in its order: every folder under ``subjects/`` with a
    valid ``subject.md``. Two folders declaring one subject id both count (the ``subjects`` map keeps one of them, but
    the items of both are loaded)."""

    subjects_root = Path(root).resolve() / "subjects"
    if not subjects_root.exists():
        return []
    return [folder for folder in sorted(path for path in subjects_root.iterdir() if path.is_dir())
            if _load_markdown_model(folder / "subject.md", SubjectMetadata, [])[0] is not None]


def load_concepts_file(path: Path) -> dict[str, Concept] | None:
    """The concepts file as the full loader reads it, or None when it cannot be read."""

    concepts_file = _load_yaml_model(path, ConceptsFile, [])
    return concepts_file.concepts if concepts_file else None


def load_learning_object_file(path: Path, loaded: LoadedVault, *,
                              issues: list[DoctorIssue] | None = None) -> LearningObject | None:
    """Parse one Learning Object through the full loader's path (its facets canonicalized against ``loaded``)."""

    learning_object = _load_yaml_model(path, LearningObject, loaded.issues if issues is None else issues)
    return _canonicalized_learning_object_facets(loaded, learning_object) if learning_object is not None else None


def load_practice_item_file(
    path: Path,
    loaded: LoadedVault,
    *,
    issues: list[DoctorIssue] | None = None,
    read_yaml_file: YamlFileReader = read_yaml_data,
) -> PracticeItem | None:
    """Parse one Practice Item through the canonical full-loader path."""

    item = _load_yaml_model(
        path,
        PracticeItem,
        loaded.issues if issues is None else issues,
        read_yaml_file,
    )
    return (
        _canonicalized_practice_item_facets(loaded, item)
        if item is not None
        else None
    )


# Error types seeded into every new vault's errors/error_types.yaml.
# `recall_failure` is the deterministic attribution for `dont_know` attempts
# (see ``learnloop.attempts.attempts`` and spec §"Attempt-type handling");
# seeding it means
# its severity and misconception flag are defined rather than falling back to
# the loader defaults when a don't-know writes an error event.
DEFAULT_ERROR_TYPE_SEEDS: tuple[dict[str, object], ...] = (
    {
        "id": "recall_failure",
        "title": "Recall failure",
        "description": (
            'The learner could not retrieve the answer from memory, for example an "I don\'t know" '
            "attempt. This is a retrieval lapse rather than a conceptual misunderstanding."
        ),
        "related_concepts": [],
        "severity_default": 0.4,
        "is_misconception": False,
        "tags": ["recall"],
    },
    {
        "id": "scaffold_failure",
        "title": "Scaffold failure",
        "description": "The learner could not reconstruct the answer after hints or other support.",
        "related_concepts": [],
        "severity_default": 0.65,
        "is_misconception": False,
        "tags": ["recall", "scaffold"],
    },
    {
        "id": "arithmetic_slip",
        "title": "Arithmetic slip",
        "description": "The learner used the right concept but made a local numeric or algebraic error.",
        "related_concepts": [],
        "severity_default": 0.15,
        "is_misconception": False,
        "tags": ["calculation"],
    },
)


def init_vault(root: Path, clock: Clock | None = None) -> Path:
    vault_root = root.resolve()
    vault_root.mkdir(parents=True, exist_ok=True)
    write_default_config(vault_root / "learnloop.toml")
    config = load_config(vault_root / "learnloop.toml")
    paths = VaultPaths(vault_root, config)
    now = utc_now_iso(clock)

    for directory in [
        vault_root / "concepts",
        vault_root / "profile",
        vault_root / "subjects",
        vault_root / "rubrics",
        vault_root / "errors",
    ]:
        directory.mkdir(parents=True, exist_ok=True)

    agents = vault_root / "AGENTS.md"
    if not agents.exists():
        agents.write_text("# LearnLoop Vault\n\nThis directory is user data. Do not write content directly; use LearnLoop services.\n", encoding="utf-8")

    goals_md = vault_root / "profile" / "goals.md"
    if not goals_md.exists():
        goals_md.write_text("# Learning Goals\n\n", encoding="utf-8")

    if not paths.concepts_path.exists():
        write_yaml(paths.concepts_path, {"schema_version": 1, "concepts": {}})
    if not paths.relations_path.exists():
        write_yaml(paths.relations_path, {"schema_version": 1, "edges": []})
    if not paths.goals_path.exists():
        write_yaml(paths.goals_path, {"schema_version": 1, "goals": []})
    if not paths.error_types_path.exists():
        write_yaml(
            paths.error_types_path,
            {
                "schema_version": 1,
                "error_types": [
                    {**seed, "created_at": now, "updated_at": now} for seed in DEFAULT_ERROR_TYPE_SEEDS
                ],
            },
        )
    if not paths.facets_path.exists():
        write_yaml(paths.facets_path, {"schema_version": 1, "facets": []})

    from learnloop.migration_coordinator import migrate_vault

    migrate_vault(vault_root, paths.sqlite_path)
    return vault_root


def add_subject(root: Path, subject_id: str, title: str, clock: Clock | None = None) -> Path:
    vault = load_vault(root)
    paths = VaultPaths(vault.root, vault.config)
    normalized_id = kebab_case(subject_id)
    now = utc_now_iso(clock)
    subject_dir = paths.subject_dir(normalized_id)
    subject_dir.mkdir(parents=True, exist_ok=True)
    for child in ["notes", "learning-objects", "practice-items"]:
        (subject_dir / child).mkdir(parents=True, exist_ok=True)

    subject_path = paths.subject_markdown_path(normalized_id)
    if not subject_path.exists():
        write_markdown_with_frontmatter(
            subject_path,
            {
                "schema_version": 1,
                "id": normalized_id,
                "title": title,
                "status": "active",
                "created_at": now,
                "updated_at": now,
            },
            f"# {title}\n\nPurpose, scope, preferences, and notes for this subject.\n",
        )

    graph_path = paths.subject_graph_path(normalized_id)
    if not graph_path.exists():
        write_yaml(
            graph_path,
            {
                "schema_version": 1,
                "subject": normalized_id,
                "additional_concepts_in_scope": [],
                "exclude_concepts": [],
                "subject_ordering_hints": [],
            },
        )
    return subject_path


def add_note(
    root: Path,
    subject_id: str,
    note_id: str,
    title: str,
    body: str,
    *,
    source_type: str = "learner_note",
    related_los: list[str] | None = None,
    clock: Clock | None = None,
) -> Path:
    vault = load_vault(root)
    paths = VaultPaths(vault.root, vault.config)
    normalized_subject = kebab_case(subject_id)
    normalized_note = "note_" + snake_case(note_id.removeprefix("note_"))
    now = utc_now_iso(clock)
    if source_type not in {"learner_note", "canonical_source", "imported"}:
        raise ValueError("source_type must be learner_note, canonical_source, or imported")
    note_path = paths.note_path(normalized_subject, normalized_note)
    write_markdown_with_frontmatter(
        note_path,
        {
            "schema_version": 1,
            "id": normalized_note,
            "subjects": [normalized_subject],
            "related_los": list(dict.fromkeys(related_los or [])),
            "related_concepts": [],
            "source_type": source_type,
            "created_at": now,
            "updated_at": now,
        },
        f"# {title}\n\n{body.strip()}\n",
    )
    return note_path


def move_note(root: Path, note_id: str, subject_id: str, *, clock: Clock | None = None) -> Path:
    """Make ``subject_id`` a note's only subject and file it in that subject's folder.

    The atomic rename runs before the frontmatter rewrite, so a crash between
    them leaves one file (never a copy) that a repeated call finishes.
    """
    vault = load_vault(root)
    paths = VaultPaths(vault.root, vault.config)
    note = vault.notes[note_id]
    normalized_subject = kebab_case(subject_id)
    source = vault.root / note.path
    target = paths.note_path(normalized_subject, note.id)
    if source != target:
        if target.exists():
            raise FileExistsError(f"{target} already exists")
        target.parent.mkdir(parents=True, exist_ok=True)
        source.rename(target)
    metadata, body = read_markdown_with_frontmatter(target)
    metadata["subjects"] = [normalized_subject]
    metadata["updated_at"] = utc_now_iso(clock)
    write_markdown_with_frontmatter(target, metadata, body.lstrip("\n"))
    return target
