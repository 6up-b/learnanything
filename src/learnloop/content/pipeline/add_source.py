"""One Add for any source (UX Phase 1, docs/specs/ux_learnloop_v1.md §6).

A learner drops a book, paper, web page or video in and is reading it at once.
Everything else happens in the durable queue, without a question on the way:

1. **Add** (:func:`add_source`). A local file is registered and its original
   stored synchronously, so the Reader can show the original PDF before any text
   is extracted. A link is fetched by the queue. One ``add_source`` batch holds
   the import and an :data:`AUTO_STUDY_MAP_JOB` that depends on it.
2. **Plan the first build** (:func:`run_auto_study_map`, the job handler). Once
   the text is ready: file the book under an automatic subject (Q7), pick the
   chapter the learner starts in plus the next one (reading order, Q6; a small
   source is built whole), check that an AI can write questions and that the
   learner said OK to it once (Q4), and pause only when the estimate is unusual
   (Q5). Then queue the ordinary inventory -> synthesis build, applied when every
   gate passes (Q3, kill switch ``[ingest] auto_apply_passing_builds``).
3. **Keep one chapter ahead** (:func:`advance_reading_build`), called when the
   Reader marks a section reached: the chapter being read and the next one.
   The position is the book's durable reading request; the Reader's RPC acts
   on it at once, and while the sidecar runs a periodic reading sweep
   (``DurableIngestJobs.sweep_reading_requests``) acts on every due request
   whose book's work is done, so none waits on a wake-up (reading-hardening).
4. **Say it in one line** (:func:`source_status_line`): the book card's only
   status line, in the learner's words (§6.3, §6.7, glossary §9).
5. **Undo** (:func:`undo_source_questions`): revert the book's applied maps.

The job ledger is the record: every planning decision is an ``auto_study_map``
job whose result says what happened (``building``, ``waiting``, ``paused``,
``skipped``), so the status line, the progressive build and undo all derive
from durable rows. The build a planner queues has an id derived from the
planner (:func:`child_batch_id`) and carries the plan on its jobs, so it is
found even when the planner died before saving its result. Per book, migration
198 keeps the automatic-build state: the generation an Undo advances and the
book's reading request. (Its ``source_artifacts.keep_local``, the per-book
"Keep this book on this computer", is retired (owner, 2026-10-13): nothing
consults it (generic ``SELECT *`` reads still fetch it); ``learnloop doctor``
notes a book that still has it set.)

Kill switches ``[ingest] auto_build`` (off: Add only makes the source readable,
and queued automatic work is cancelled before its next paid stage) and
``[ingest] auto_apply_passing_builds`` (off: automatic builds wait as
proposals), both read when the work runs, not when it was planned.
"""

from __future__ import annotations

import io
import logging
import re
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable, Mapping, Sequence

from learnloop.clock import Clock, FrozenClock, SystemClock, utc_now_iso
from learnloop.content.sources.front_matter import FRONT_MATTER
from learnloop.content.sources.source_outline import title_from_file_name, title_from_local_uri
from learnloop.ids import kebab_case
from learnloop.ingest.models import UnsupportedSourceError
from learnloop.ingest.resolution import resolve_source
from learnloop.ingest.source_kinds import source_kind
from learnloop.reader import part_read as part_read_rule
from learnloop.content.pipeline.job_contracts import JobCancelled, JobSpec
from learnloop.reader import part_read as PART_READ
from learnloop.reader import reader_progression as RPROG
from learnloop.reader import section_generation as SG

if TYPE_CHECKING:
    from learnloop.content.pipeline.runner import JobContext

AUTO_STUDY_MAP_JOB = "auto_study_map"
ADD_SOURCE_WORKFLOW = "add_source"
AUTO_BUILD_WORKFLOW = "auto_study_map"
# Add's import drains ahead of question builds (Quick add's priority is 100):
# the learner is waiting to read.
ADD_SOURCE_PRIORITY = 110
BUILD_PRIORITY = 100

UNSUPPORTED_MESSAGE = (
    "LearnLoop can't open this yet — it reads PDFs, images, web pages, arXiv, YouTube, Markdown, text and subtitles."
)
MISSING_FILE_MESSAGE = "LearnLoop couldn't find that file. It may have moved."
EXISTING_MESSAGE = "Already in your library — opened where you left off."
DATA_FLOW = "passages_and_answers"
# The separate OK for sending a whole file out: a recording to a transcription
# service, a whole PDF to a model that reads PDFs (spec §6.6, review F1).
FILE_UPLOAD_CONSENT = "whole_files"
FILE_UPLOAD_DATA_FLOW = "whole_files"
# The OK that named z.ai (GLM-OCR), its own record (second review F3): an
# earlier OK for "your AI" or an online transcription service never covers
# sending a whole document to z.ai, nor does this one cover them.
GLM_OCR_UPLOAD_CONSENT = "whole_files_zai"
# Automatic builds' batch ids: ``batch_auto_<planner job id>`` (review F3).
AUTO_BUILD_BATCH_PREFIX = "batch_auto_"
# The learner's Undo as an owner verdict in judgment_ledger (review F12).
UNDO_JUDGMENT_TASK = "auto_applied_content"
# How to get text recognition, plainly (usability round 2: the details pasted
# the extractor's raw "install marker-pdf for OCR support"). GLM-OCR through
# z.ai needs nothing installed, only a key, which Settings saves; a local
# GLM-OCR server or Marker are the owner's own setups (docs/specs §2.9).
TEXT_RECOGNITION_HOW_TO = "To add it, paste a z.ai API key in Settings, under Ingestion."
TEXT_RECOGNITION_UNAVAILABLE_MESSAGE = (
    "Text recognition isn't set up, so this was added without it. "
    + TEXT_RECOGNITION_HOW_TO
)
# A first build accumulates tiny units (page-per-unit extractions) up to this
# much text, so it is never one page; never past the scope cap.
FLOOR_TOKENS = 4000

_CHAPTER_NUMBER = re.compile(r"^\s*(?:chapter|ch\.?|part|lecture|unit)?\s*(\d+)\b", re.IGNORECASE)
_JUNK_PDF_TITLES = re.compile(r"^(?:untitled|microsoft word|document\d*|\s*)$|\.(?:docx?|tex|dvi|pdf)$", re.IGNORECASE)
# The AI the learner set up, named as they know it (usability round 2: a Codex
# user's one-time OK said "ChatGPT" while everything else said Codex).
_CONSENT_LABEL = {"codex": "Codex (your ChatGPT account)", "chatgpt": "ChatGPT", "openrouter": "OpenRouter"}


# ---------------------------------------------------------------------------
# Add
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AddSourceOptions:
    """Add → More options (spec §8.2). Every field defaults to "no decision"."""

    page_selection: tuple[int, ...] | None = None
    problem_set: bool = False
    text_recognition: bool = False


def kind_noun(category: str | None) -> str:
    # A PDF is a "PDF" until its text says it is a book or a paper (UX Phase 1
    # finishing pass: a paper's hand-over said "Getting this book ready", and a
    # two-page handout was a "book"); ``learner_kind`` refines it.
    return source_kind(category).noun


# A PDF is a paper when it opens with an abstract and is short (usability
# round 2: an 11-page paper was called a "book"), a book when it is longer than
# a handout, and otherwise just a PDF (finishing pass: a two-page handout was a
# "book").
_ABSTRACT_LABEL = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?\s*)?abstract\s*[.:]?\s*$", re.IGNORECASE)
_PAPER_MAX_PAGES = 60
_HANDOUT_MAX_PAGES = 10


def source_kind_noun(repo, source_id: str, category: str | None) -> str:
    """What the learner calls this source: ``kind_noun``, except that a PDF
    whose text is ready is a paper (short, opening with an Abstract), a book
    (longer than a handout) or, when it is a few pages, still a PDF."""

    noun = kind_noun(category)
    if category != "pdf":
        return noun
    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return noun
    extraction_id = resolved[1]
    with repo.connection() as connection:
        labels = [
            str(row["label"] or "")
            for row in connection.execute(
                "SELECT label FROM source_document_units WHERE extraction_id = ? ORDER BY ordinal LIMIT 4",
                (extraction_id,),
            ).fetchall()
        ]
        pages = connection.execute(
            "SELECT MAX(COALESCE(page_end, page_start)) AS units_end FROM source_document_units WHERE extraction_id = ?",
            (extraction_id,),
        ).fetchone()["units_end"]
        if pages is None:
            pages = connection.execute(
                "SELECT MAX(page) AS last FROM source_document_blocks WHERE extraction_id = ?", (extraction_id,)
            ).fetchone()["last"]
    if any(_ABSTRACT_LABEL.match(label) for label in labels) and (pages is None or int(pages) + 1 <= _PAPER_MAX_PAGES):
        return "paper"
    if pages is not None and int(pages) + 1 > _HANDOUT_MAX_PAGES:
        return "book"
    return noun


def add_source(vault, ingest_jobs, source: str, options: AddSourceOptions | None = None, *,
               clock: Clock | None = None) -> dict[str, Any]:
    """Add one source and return the item the Library and Reader open.

    ``status`` is ``added`` (a local file, registered now, its original
    stored), ``queued`` (a link the queue fetches first), ``existing`` (already
    in the library: nothing is duplicated) or ``unsupported`` (one plain
    line). Never raises for a bad input: an Add of many files reports each."""

    options = options or AddSourceOptions()
    raw = (source or "").strip()
    item: dict[str, Any] = {
        "source": raw,
        # The library's own spelling of the source (its card's canonical_uri),
        # so the shell can open a fetched link once it is ready.
        "canonical": None,
        "kind": None,
        "kind_noun": None,
        "status": "unsupported",
        "source_id": None,
        "revision_id": None,
        "title": raw,
        "batch_id": None,
        "preparing": False,
        "message": UNSUPPORTED_MESSAGE,
    }
    try:
        resolved = resolve_source(raw)
    except UnsupportedSourceError:
        return item
    repo = ingest_jobs.repository
    category = resolved.category
    item.update(canonical=resolved.source, kind=category, kind_noun=kind_noun(category), message=None)

    artifact = repo.source_artifact_by_uri(category, resolved.source)
    if artifact is not None and _has_text_or_add_in_flight(repo, artifact["id"]):
        return _existing(item, repo, artifact)

    local = _local_file(resolved.source)
    source_id = revision_id = None
    if local is not None:
        from learnloop.content.sources.source_library import register_source_revision

        raw_bytes = local.read_bytes()
        # The same file from another folder or under another name is the book
        # already here: registered under its new path it became a second copy.
        same = _same_content_source(repo, raw_bytes)
        if same is not None:
            return _existing(item, repo, same)
        title = local_display_title(local, raw_bytes, category)
        registered = register_source_revision(
            repo,
            acquisition_kind=category,
            canonical_uri=resolved.source,
            raw_bytes=raw_bytes,
            original_uri=local.resolve().as_uri(),
            retrieved_at=utc_now_iso(clock),
            display_title=title,
            reader_enabled=False if options.problem_set else None,
            vault_root=vault.root,
            clock=clock,
        )
        source_id, revision_id = registered.source_id, registered.revision_id
        item.update(status="added", source_id=source_id, revision_id=revision_id, title=title, preparing=True)
    elif category in {"pdf", "image", "textfile", "audio"} and not resolved.source.lower().startswith(("http://", "https://")):
        item.update(status="unsupported", message=MISSING_FILE_MESSAGE)
        return item
    else:
        item.update(status="queued", preparing=True)

    if options.text_recognition and not text_recognition_available(config=vault.config):
        # Text recognition was asked for but nothing installed can do it
        # (review F9): add the book without it and say so, never pretend.
        options = replace(options, text_recognition=False)
        item["message"] = TEXT_RECOGNITION_UNAVAILABLE_MESSAGE
    item["batch_id"] = ingest_jobs.enqueue_add_source(resolved.source, source_id=source_id, options=options)
    return item


def _existing(item: dict[str, Any], repo, artifact: Mapping[str, Any]) -> dict[str, Any]:
    """Answer an Add with the source already in the library, as it is."""

    revision_id = artifact.get("current_revision_id")
    item.update(
        status="existing",
        source_id=artifact["id"],
        revision_id=revision_id,
        title=_display_title(artifact, repo.get_source_revision(revision_id) if revision_id else None),
        preparing=_completed_extraction(repo, artifact["id"]) is None,
        message=EXISTING_MESSAGE,
    )
    return item


def _same_content_source(repo, raw_bytes: bytes) -> dict[str, Any] | None:
    """The first-added source holding these exact bytes (any of its revisions)
    that has a reading or an import on its way, else None. Where a library
    already holds two such sources, both stay; the first is the one opened."""

    from learnloop.ingest.hashing import asset_hash

    for revision in repo.source_revisions_by_asset_hash(asset_hash(raw_bytes)):
        artifact = repo.get_source_artifact(str(revision["source_id"]))
        if artifact is not None and _has_text_or_add_in_flight(repo, artifact["id"]):
            return artifact
    return None


def _local_file(source: str) -> Path | None:
    if source.lower().startswith(("http://", "https://")):
        return None
    path = Path(source).expanduser()
    return path if path.is_file() else None


def local_display_title(path: Path, raw_bytes: bytes, category: str | None) -> str:
    """A readable title for a local file: the PDF's own title when it has a
    real one, else the file name in words (never a ``file://`` URI)."""

    if category == "pdf":
        title = pdf_metadata_title(raw_bytes)
        if title:
            return title
    return title_from_file_name(path.name)


def pdf_metadata_title(raw_bytes: bytes) -> str | None:
    """The PDF's own title when it has a real one (not "Untitled", not a file
    name), else ``None``. Add and the Ingest import both use it (usability
    round 2: a book imported through Ingest was titled by its file name)."""

    try:
        from pypdf import PdfReader

        metadata = PdfReader(io.BytesIO(raw_bytes)).metadata
        title = str((metadata.title if metadata else None) or "").strip()
    except Exception:  # noqa: BLE001 - a damaged PDF still gets a title
        return None
    if title and len(title) >= 3 and not _JUNK_PDF_TITLES.search(title):
        return title
    return None


def _display_title(artifact: Mapping[str, Any], revision: Mapping[str, Any] | None) -> str:
    title = artifact.get("display_title")
    if isinstance(title, str) and title.strip():
        return title
    uri = str((revision or {}).get("original_uri") or artifact.get("canonical_uri") or artifact.get("id") or "")
    if local := title_from_local_uri(uri):
        return local
    if uri and not uri.startswith(("http://", "https://")):
        return title_from_file_name(Path(uri).name) or uri
    return uri


def learner_title(artifact: Mapping[str, Any], revision: Mapping[str, Any] | None) -> str:
    """The card and Reader title: display title, else a file name in words."""

    return _display_title(artifact, revision)


def _completed_extraction(repo, source_id: str) -> tuple[str, str] | None:
    from learnloop.content.pipeline.quick_add import _resolve_extraction

    return _resolve_extraction(repo, source_id)


def _has_text_or_add_in_flight(repo, source_id: str) -> bool:
    if _completed_extraction(repo, source_id) is not None:
        return True
    return any(
        job["status"] in {"queued", "running", "waiting_for_input"}
        for job in repo.ingest_jobs_for_source(("import",), source_id)
    )


# ---------------------------------------------------------------------------
# Chapters and reading order (Q6)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Chapter:
    """A top-level unit of the outline with every unit nested under it."""

    unit_id: str
    label: str
    unit_ids: tuple[str, ...]
    tokens: int
    front_matter: bool = False


def outline_chapters(outline) -> list[Chapter]:
    units = list(outline.units)
    known = {unit.unit_id for unit in units}
    children: dict[str, list[Any]] = {}
    tops: list[Any] = []
    for unit in units:
        parent = unit.parent_unit_id
        if parent and parent in known:
            children.setdefault(parent, []).append(unit)
        else:
            tops.append(unit)

    def collect(unit) -> list[Any]:
        out = [unit]
        for child in children.get(unit.unit_id, []):
            out.extend(collect(child))
        return out

    chapters: list[Chapter] = []
    for top in tops:
        members = collect(top)
        chapters.append(
            Chapter(
                unit_id=top.unit_id,
                label=readable_label(str(top.label or top.unit_id)),
                unit_ids=tuple(member.unit_id for member in members),
                tokens=sum(int(member.approx_tokens or 0) for member in members),
                front_matter=bool(FRONT_MATTER.match(str(top.label or ""))),
            )
        )
    return chapters


def readable_label(label: str) -> str:
    """A heading slug (``1-probability-and-counting``, how the Markdown
    extractor keys sections) back into words; real titles pass unchanged."""

    if " " in label or "-" not in label or label != label.lower():
        return label
    words = [word for word in label.split("-") if word]
    for index, word in enumerate(words):
        if word[:1].isalpha():
            words[index] = word.capitalize()
            break
    return " ".join(words)


def _is_front_matter(chapter: Chapter) -> bool:
    return chapter.front_matter or bool(FRONT_MATTER.match(chapter.label))


def reading_order_scope(
    chapters: Sequence[Chapter],
    *,
    built: Iterable[str] = (),
    start_unit_id: str | None = None,
    cap_tokens: int,
    floor_tokens: int = FLOOR_TOKENS,
    ahead: int = 1,
) -> list[Chapter]:
    """The first build: the chapter the learner starts in, plus ``ahead`` more.

    Front matter is skipped. Tiny chapters (one page per unit) keep
    accumulating until ``floor_tokens``. Never more than ``cap_tokens``, except
    that the first chapter is always built, alone if it is over the cap."""

    built_ids = set(built)
    index = 0
    if start_unit_id is not None:
        index = next(
            (i for i, chapter in enumerate(chapters) if start_unit_id in chapter.unit_ids), 0
        )
    candidates = [
        chapter for chapter in chapters[index:]
        if not _is_front_matter(chapter) and chapter.unit_id not in built_ids
    ]
    picked: list[Chapter] = []
    tokens = 0
    for chapter in candidates:
        if picked and tokens + chapter.tokens > cap_tokens:
            break
        picked.append(chapter)
        tokens += chapter.tokens
        if len(picked) >= 1 + ahead and tokens >= floor_tokens:
            break
    return picked


def chapters_to_keep_ahead(chapters: Sequence[Chapter], section_unit_id: str, built: Iterable[str]) -> list[Chapter]:
    """While reading: the chapter holding ``section_unit_id`` and the next one,
    minus what is already built (or nothing, outside every chapter)."""

    built_ids = set(built)
    index = next((i for i, chapter in enumerate(chapters) if section_unit_id in chapter.unit_ids), None)
    if index is None:
        return []
    wanted = [chapter for chapter in chapters[index:index + 2] if not _is_front_matter(chapter)]
    return [chapter for chapter in wanted if chapter.unit_id not in built_ids]


def chapter_phrase(labels: Sequence[str], *, whole: bool = False, noun: str = "book") -> str:
    """``Ch. 1–2``, ``Ch. 3``, ``this article`` or a short chapter title."""

    if whole or not labels:
        return f"this {noun}"
    numbers: list[int] = []
    for label in labels:
        match = _CHAPTER_NUMBER.match(label)
        if match is None:
            numbers = []
            break
        numbers.append(int(match.group(1)))
    if numbers:
        if len(numbers) == 1:
            return f"Ch. {numbers[0]}"
        if numbers == list(range(numbers[0], numbers[0] + len(numbers))):
            return f"Ch. {numbers[0]}–{numbers[-1]}"
        return "Ch. " + ", ".join(str(number) for number in numbers)
    if len(labels) == 1:
        label = labels[0].strip()
        return label if len(label) <= 40 else label[:39].rstrip() + "…"
    return f"{len(labels)} chapters"


# ---------------------------------------------------------------------------
# Who writes the questions, the learner's OK, and money (Q4, Q5)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class AuthoringRoute:
    provider: str
    ready: bool
    message: str | None = None
    subscription: bool = True
    consent_key: str = "codex"
    #: Served through the learner's "Use OpenRouter instead" for this action
    #: (T1 redesign D). That yes picks the provider for one action; it is not
    #: the learner's OK to use AI.
    granted: bool = False

    def consented(self, vault_root: Path) -> bool:
        """The learner's one OK to use AI (:mod:`learnloop.ai.model_use`), whichever provider
        serves: a route or provider that changes never asks again."""

        from learnloop.ai import model_use

        return model_use.accepted(vault_root)


def consent_key(config, provider_name: str) -> str:
    """The consent identity for a provider: one OK covers its whole family."""

    from learnloop.config import CODEX_PROVIDER_NAMES

    profile = config.ai.providers.get(provider_name)
    provider_type = str(getattr(profile, "type", "") or "")
    if provider_name in CODEX_PROVIDER_NAMES or provider_type in {"codex_sdk", "http", "http_adapter"}:
        return "codex"
    if provider_type == "chatgpt_plan":
        return "chatgpt"
    if provider_type == "openrouter" or provider_name.startswith("openrouter"):
        return "openrouter"
    return provider_name


def consent_label(key: str) -> str:
    return _CONSENT_LABEL.get(key, key)


def what_leaves(label: str) -> str:
    return (
        f"LearnLoop sends passages of the books you add, and your answers, to {label} "
        "to write questions and give feedback."
    )


def upload_consent_key(flow: str | None) -> str:
    """Which recorded OK covers an upload ``flow`` (jobs' guard flows)."""

    return GLM_OCR_UPLOAD_CONSENT if flow == "glm_ocr_upload" else FILE_UPLOAD_CONSENT


def file_upload_allowed(config, flow: str | None = None) -> bool:
    """The learner's separate OK for sending a whole file out (a recording to
    be transcribed, a whole PDF to a model that reads PDFs, a document to z.ai
    for GLM-OCR, which has its own). The connection's OK covers passages and
    answers only (spec §6.6)."""

    return upload_consent_key(flow) in config.ai.consent


def pending_upload_flow(repo, *, source_id: str | None = None, batch_id: str | None = None) -> str | None:
    """The upload a book's (or an Add's) import is waiting for the OK on, so
    the OK given is the one its card named."""

    if source_id:
        jobs = import_jobs(repo, source_id)[:1]  # the import the card speaks for
    elif batch_id:
        jobs = [job for job in repo.ingest_jobs_for_batch(batch_id) if job["job_type"] == "import"]
    else:
        jobs = []
    for job in jobs:
        error = job.get("error") or {}
        if error.get("code") == "needs_upload_ok":
            return str((error.get("details") or {}).get("flow") or "") or None
    return None


def authoring_route_for(vault_root: Path, config) -> AuthoringRoute:
    """The route that would write questions for a build, and whether it is
    ready, the way the build resolves it.

    Resolved through routing's one path (review F3, F6): the routed provider,
    else ``ai.fallback_provider`` under :func:`~learnloop.ai.routing.configured_fallback`
    (never Codex, never a silent metered fallback for the ChatGPT plan); a
    plan that cannot serve offers OpenRouter (the request's hint) and a
    learner's grant of ``canonical_ingest`` routes the build there. The route
    named is the one that serves, so the build is priced (and consented) as
    that profile: a granted OpenRouter build is metered, never "subscription".
    """

    from learnloop.ai.routing import ready_client_for_task
    from learnloop.ai.spend import is_subscription_transport

    from learnloop.ai import plan_fallback
    from learnloop.ai.routing import is_plan_profile

    resolved = ready_client_for_task(vault_root, config, "canonical_ingest")
    chosen = resolved.provider_name
    ready = bool(resolved.ready)
    profile = config.ai.providers.get(chosen)
    granted = bool(ready and resolved.fallback_from and is_plan_profile(config, resolved.fallback_from)
                   and chosen == plan_fallback.offer_profile(config))
    return AuthoringRoute(
        provider=chosen,
        ready=ready,
        message=None if ready else resolved.runtime.message,
        subscription=is_subscription_transport(profile=profile),
        consent_key=consent_key(config, chosen),
        granted=granted,
    )


def default_authoring_route(ctx) -> AuthoringRoute:
    from learnloop.vault.loader import load_vault

    vault = load_vault(ctx.vault_root)
    return authoring_route_for(vault.root, vault.config)


# -- Money (Q5; review F2; the owner's 2026-10-13 caps direction) -------------
#
# Two different things, kept apart:
# * a *confirmation threshold* (``threshold_usd``, ``daily_cap_fraction``): an
#   automatic build above it asks first ("would cost about $3.10 · Build them"),
#   and the learner's "Build them" passes it once;
# * the *daily guard* ``daily_cap_usd`` (5.00), the one enforceable limit.
#   "Build them" never passes it. Every paid job of an automatic build is
#   admitted through ``learnloop.ai.spend.SpendBudget`` against what is left of
#   it today, priced at the route resolved when the job runs (a runtime
#   fallback is priced as itself) and counted from the receipts of every
#   attempt, and so is every physical request inside the job.
# No per-operation money cap by default (owner, 2026-10-13, applied to
# automatic book preparation when UX Phase 1 landed on main): the branch's
# per-build authorization (the estimate with headroom, or the threshold) is
# no longer a limit. Caps sized from estimates refused ordinary work; spend is
# observed in real use instead (the receipts, and the dry run's
# ``daily_remaining_usd``), and the provider key's own limit is the hard
# backstop. A build planned earlier with a recorded authorization keeps it.
# Spending is counted from ``model_call_receipts`` (every model call LearnLoop
# makes, whatever started it), not from planner estimates. Subscription routes
# (Codex, the ChatGPT plan) are never paused or capped (Slice A §5 rule 6);
# their estimate is kept in tokens, ``cost_basis = estimated_only``.


def _price_per_million(config, provider_name: str | None) -> float:
    if provider_name == "zai-glm-ocr":
        return config.ingest.pdf.glm_ocr.price_per_million_tokens
    if provider_name == "glm-ocr-local":
        return 0.0
    pause = config.ingest.cost_pause
    return float(pause.prices.get(provider_name or "", pause.default_price_per_million_tokens))


def is_subscription_route(config, provider_name: str | None) -> bool:
    from learnloop.ai.spend import is_subscription_transport
    from learnloop.config import CODEX_PROVIDER_NAMES

    profile = config.ai.providers.get(provider_name or "")
    if profile is not None:
        return is_subscription_transport(profile=profile)
    return (provider_name or "") in CODEX_PROVIDER_NAMES


def plan_tokens(totals: Mapping[str, Any]) -> int:
    return int(totals.get("input_tokens") or 0) + int(totals.get("max_output_tokens") or 0)


def estimate_usd(config, provider_name: str, totals: Mapping[str, Any]) -> float:
    """A metered route's price for a build plan: input plus maximum output."""

    return plan_tokens(totals) * _price_per_million(config, provider_name) / 1_000_000


def cost_pause_reason(config, usd: float, spent_today_usd: float) -> str | None:
    """``over_threshold`` / ``daily_cap`` when a build should ask first (Q5).

    A confirmation threshold only; :func:`decide_cost` enforces the limits."""

    pause = config.ingest.cost_pause
    if usd <= 0:
        return None
    if usd > pause.threshold_usd:
        return "over_threshold"
    if pause.daily_cap_usd is not None:
        remaining = max(float(pause.daily_cap_usd) - spent_today_usd, 0.0)
        if usd > remaining * pause.daily_cap_fraction:
            return "daily_cap"
    return None


def _receipt_usd(config, row: Mapping[str, Any]) -> float:
    """What one model call cost in money: the provider's reported cost, else
    its tokens at the route's price; nothing for a subscription call."""

    usage = str(row.get("usage_json") or "")
    if "estimated_only" in usage or is_subscription_route(config, row.get("provider")):
        return 0.0
    if row.get("cost") is not None:
        return float(row["cost"])
    tokens = int(row.get("input_tokens") or 0) + int(row.get("output_tokens") or 0)
    return tokens * _price_per_million(config, row.get("provider")) / 1_000_000


def metered_spend_usd(config, rows: Iterable[Mapping[str, Any]]) -> float:
    return sum(_receipt_usd(config, row) for row in rows)


def _day_start_iso(now: datetime) -> str:
    from datetime import UTC

    return now.astimezone(UTC).date().isoformat() + "T00:00:00"


def _active_auto_build_batches(repo) -> list[dict[str, Any]]:
    return [
        batch for batch in repo.ingest_batches_by_workflow(
            "bootstrap_synthesis", exclude_statuses=("completed", "failed", "cancelled", "blocked"),
        )
        if str(batch["id"]).startswith(AUTO_BUILD_BATCH_PREFIX)
    ]


def _batch_job_ids(repo, batch_id: str) -> list[str]:
    return [job["id"] for job in repo.ingest_jobs_for_batch(batch_id)]


def build_spend_usd(repo, config, batch_id: str) -> float:
    """What one automatic build has cost so far, every attempt included."""

    rows = repo.model_call_spend_rows(owner_kind="ingest_job", owner_ids=_batch_job_ids(repo, batch_id))
    return metered_spend_usd(config, rows)


def spent_today_usd(repo, config, now: datetime) -> float:
    """Money spent today on every model call LearnLoop made (receipts), plus
    what automatic builds still running are allowed to spend."""

    spent = metered_spend_usd(config, repo.model_call_spend_rows(started_since=_day_start_iso(now)))
    reserved = 0.0
    for batch in _active_auto_build_batches(repo):
        auto = _child_auto_info(repo, batch["id"]) or {}
        estimate = auto.get("estimate_usd")
        if estimate is None or auto.get("subscription"):
            continue
        reserved += max(float(estimate) - build_spend_usd(repo, config, batch["id"]), 0.0)
    return spent + reserved


def _receipt_tokens(row: Mapping[str, Any]) -> int:
    return int(row.get("input_tokens") or 0) + int(row.get("output_tokens") or 0)


def auto_build_spend_report(vault, repo, *, days: int = 7, top: int = 5,
                            now: datetime | None = None) -> dict[str, Any]:
    """Automatic book preparation's actual spend, for setting caps from real
    use (owner, 2026-10-13: spend is observed before caps are set). Reads only.

    * ``daily_guard``: today, as admission counts it against
      ``ingest.cost_pause.daily_cap_usd`` (every metered receipt today, of
      which automatic builds'), what builds still running hold back
      (``reserved_usd``: their estimate less what they spent) and what is left;
    * ``days``: per UTC day (``days`` of them, today included), automatic
      builds' metered receipts and dollars (``settled_usd``), the estimates
      of the metered builds planned that day (``reserved_usd``), subscription
      receipts (``estimated_only``, never counted against a cap) and every
      metered receipt that day;
    * ``largest_builds``: the costliest builds with receipts in the span,
      reserved (their estimate) vs settled (their receipts)."""

    from datetime import timedelta

    config = vault.config
    pause = config.ingest.cost_pause
    moment = (now or datetime.now(UTC)).astimezone(UTC)
    today = moment.date()
    span = [(today - timedelta(days=offset)).isoformat() for offset in reversed(range(max(1, int(days))))]
    since = span[0] + "T00:00:00"

    def day_of(row: Mapping[str, Any]) -> str:
        return str(row.get("started_at") or "")[:10]

    daily: dict[str, dict[str, Any]] = {
        day: {"day": day, "auto_builds": {"receipts": 0, "metered_receipts": 0, "settled_usd": 0.0,
                                          "estimated_only": {"receipts": 0, "tokens": 0}},
              "reserved_usd": 0.0, "all_metered_usd": 0.0}
        for day in span
    }
    for row in repo.model_call_spend_rows(started_since=since):
        entry = daily.get(day_of(row))
        if entry is not None:
            entry["all_metered_usd"] += _receipt_usd(config, row)
    builds: dict[str, dict[str, Any]] = {}
    for row in repo.ingest_batch_spend_rows(batch_prefix=AUTO_BUILD_BATCH_PREFIX, started_since=since):
        entry = daily.get(day_of(row))
        if entry is None:
            continue
        usd = _receipt_usd(config, row)
        auto = entry["auto_builds"]
        auto["receipts"] += 1
        build = builds.setdefault(str(row["batch_id"]), {"receipts": 0, "settled_usd": 0.0, "estimated_only_tokens": 0})
        build["receipts"] += 1
        if usd > 0 or not (is_subscription_route(config, row.get("provider"))
                           or "estimated_only" in str(row.get("usage_json") or "")):
            auto["metered_receipts"] += 1
            auto["settled_usd"] += usd
            build["settled_usd"] += usd
        else:
            auto["estimated_only"]["receipts"] += 1
            auto["estimated_only"]["tokens"] += _receipt_tokens(row)
            build["estimated_only_tokens"] += _receipt_tokens(row)

    planned: dict[str, dict[str, Any]] = {}
    for batch in repo.ingest_batches_by_workflow("bootstrap_synthesis"):
        batch_id = str(batch["id"])
        if not batch_id.startswith(AUTO_BUILD_BATCH_PREFIX):
            continue
        created = str(batch.get("created_at") or "")[:10]
        if batch_id not in builds and created not in daily:
            continue
        info = _child_auto_info(repo, batch_id) or {}
        planned[batch_id] = {"batch": batch, "info": info}
        if created in daily and not info.get("subscription") and info.get("estimate_usd") is not None:
            daily[created]["reserved_usd"] += float(info["estimate_usd"])

    titles: dict[str, str] = {}

    def title_of(source_id: str) -> str:
        if source_id not in titles:
            artifact = repo.get_source_artifact(source_id) or {}
            revision_id = artifact.get("current_revision_id")
            revision = repo.get_source_revision(revision_id) if revision_id else None
            titles[source_id] = learner_title(artifact, revision) if artifact else source_id
        return titles[source_id]

    largest = []
    for batch_id, spent in builds.items():
        entry = planned.get(batch_id) or {"batch": repo.get_ingest_batch(batch_id) or {}, "info": _child_auto_info(repo, batch_id) or {}}
        info, batch = entry["info"], entry["batch"]
        source_id = str(info.get("source_id") or "")
        largest.append({
            "batch_id": batch_id,
            "source_id": source_id or None,
            "title": title_of(source_id) if source_id else None,
            "chapters": list(info.get("chapters") or []),
            "status": batch.get("status"),
            "created_at": batch.get("created_at"),
            "subscription": bool(info.get("subscription")),
            "reserved_usd": None if info.get("estimate_usd") is None or info.get("subscription")
            else round(float(info["estimate_usd"]), 4),
            "settled_usd": round(spent["settled_usd"], 4),
            "receipts": spent["receipts"],
            "estimated_only_tokens": spent["estimated_only_tokens"],
        })
    largest.sort(key=lambda build: (-build["settled_usd"], -(build["reserved_usd"] or 0.0), build["batch_id"]))

    for entry in daily.values():
        entry["all_metered_usd"] = round(entry["all_metered_usd"], 4)
        entry["reserved_usd"] = round(entry["reserved_usd"], 4)
        entry["auto_builds"]["settled_usd"] = round(entry["auto_builds"]["settled_usd"], 4)

    counted = metered_spend_usd(config, repo.model_call_spend_rows(started_since=_day_start_iso(moment)))
    planned_today = spent_today_usd(repo, config, moment)
    cap = pause.daily_cap_usd
    return {
        "daily_guard": {
            "day": today.isoformat(),
            "cap_usd": None if cap is None else float(cap),
            "counted_usd": round(counted, 4),
            "auto_build_usd": daily[today.isoformat()]["auto_builds"]["settled_usd"],
            "reserved_usd": round(max(planned_today - counted, 0.0), 4),
            "remaining_usd": None if cap is None else round(max(float(cap) - planned_today, 0.0), 4),
            "threshold_usd": float(pause.threshold_usd),
        },
        "days": [daily[day] for day in span],
        "largest_builds": largest[:max(0, int(top))],
        "basis": ("metered dollars from the receipts of automatic builds' jobs (reported cost, else tokens at "
                  "ingest.cost_pause prices); the daily guard counts every metered receipt today plus what builds "
                  "still running hold back (their estimate less what they spent); subscription requests are "
                  "estimated_only and never counted against a cap"),
    }


@dataclass(frozen=True)
class CostDecision:
    """What an automatic build may spend, and whether it must ask first."""

    subscription: bool
    tokens: int
    estimate_usd: float | None
    pause: str | None = None
    authorized_usd: float | None = None
    daily_remaining_usd: float | None = None

    @property
    def cost_basis(self) -> str:
        return "estimated_only" if self.subscription else "metered"

    def as_dict(self) -> dict[str, Any]:
        return {
            "subscription": self.subscription,
            "cost_basis": self.cost_basis,
            "estimate_tokens": self.tokens,
            "estimate_usd": None if self.estimate_usd is None else round(self.estimate_usd, 4),
            "authorized_usd": None if self.authorized_usd is None else round(self.authorized_usd, 4),
            "daily_remaining_usd": None if self.daily_remaining_usd is None else round(self.daily_remaining_usd, 4),
            "pause": self.pause,
        }


def decide_cost(config, repo, provider_name: str, totals: Mapping[str, Any], *,
                approved: bool, now: datetime) -> CostDecision:
    """Price a build plan and decide: run silently, ask first (``over_threshold``
    / ``daily_cap``: "Build them" passes these), or stop (``budget_used``: the
    daily cap is spent; "Build them" does not pass it)."""

    tokens = plan_tokens(totals)
    pause_config = config.ingest.cost_pause
    if is_subscription_route(config, provider_name):
        # Billed to the subscription: no pause and no dollar cap, tokens kept.
        owner_price = pause_config.prices.get(provider_name)
        usd = tokens * float(owner_price) / 1_000_000 if owner_price is not None else None
        return CostDecision(subscription=True, tokens=tokens, estimate_usd=usd)
    usd = estimate_usd(config, provider_name, totals)
    spent = spent_today_usd(repo, config, now)
    remaining = None
    if pause_config.daily_cap_usd is not None:
        remaining = max(float(pause_config.daily_cap_usd) - spent, 0.0)
    if remaining is not None and usd > remaining:
        return CostDecision(subscription=False, tokens=tokens, estimate_usd=usd, pause="budget_used",
                            daily_remaining_usd=remaining)
    if not approved:
        reason = cost_pause_reason(config, usd, spent)
        if reason is not None:
            return CostDecision(subscription=False, tokens=tokens, estimate_usd=usd, pause=reason,
                                daily_remaining_usd=remaining)
    # No per-operation cap (owner, 2026-10-13): the build may spend what the
    # daily guard leaves, checked again before every job and request.
    return CostDecision(subscription=False, tokens=tokens, estimate_usd=usd, authorized_usd=None,
                        daily_remaining_usd=remaining)


def admit_auto_build_job(ctx, *, planned_tokens: int | None = None) -> None:
    """Admit one paid job attempt of an automatic build, or stop it (F1-F5),
    and admit each of its model requests (re-review F2).

    Runs at the start of every attempt (a retry is admitted again):
    * the kill switch ``[ingest] auto_build`` and the book's Undo generation
      are read now, not when the build was planned: work they no longer allow
      is cancelled before any model call;
    * money: the job's ceiling-priced estimate must fit what is left of the
      build's authorization and of today's cap (priced at the route resolved
      now), and then, for the rest of the attempt, EVERY physical request
      (transport retries, a provider's JSON repair, append reconciliation's
      follow-up call, parallel inventory workers) passes a
      :class:`~learnloop.ai.spend.MeteredRequestGate` over the same limit,
      settled with what each request reported. A refused request stops the
      job as ``spend_paused`` before it is sent;
    * once the build is cancelled (Undo, the kill switch) it starts no
      further request, on any route.
    No-op for jobs that are not part of an automatic build."""

    from learnloop.ai.spend import SpendBudget, SpendCaps, SpendEstimate, SpendLimitExceeded
    from learnloop.content.pipeline.runner import JobCancelled
    from learnloop.vault.loader import load_vault

    auto = ctx.payload.get("auto_build")
    if not isinstance(auto, Mapping):
        return
    repo = ctx.repo
    source_id = str(auto.get("source_id") or "")
    vault = load_vault(ctx.vault_root)
    config = vault.config
    batch_id = str(ctx.job["batch_id"])
    if not config.ingest.auto_build:
        _cancel_rest_of_batch(ctx)
        raise JobCancelled("Automatic question building was turned off.")
    if int(repo.source_auto_build_state(source_id)["generation"]) != int(auto.get("generation") or 0):
        _cancel_rest_of_batch(ctx)
        raise JobCancelled("This book's questions were taken back out.")
    route = ctx.services.authoring_route(ctx)
    tokens = int(planned_tokens if planned_tokens is not None else auto.get("job_tokens") or 0)
    spent_build = build_spend_usd(repo, config, batch_id)
    authorized = auto.get("authorized_usd")
    if authorized is None and getattr(ctx, "retrying_on_its_own", False) and auto.get("estimate_usd") is not None:
        # Nobody asked for this try: it spends only what the estimate the
        # build was planned under still leaves, so the build never costs more
        # than the learner was shown (or than ran without asking).
        authorized = auto.get("estimate_usd")
    limit = max(float(authorized) - spent_build, 0.0) if authorized is not None else None
    authorization_left = limit
    reason = "authorization"
    cap = config.ingest.cost_pause.daily_cap_usd
    if cap is not None:
        today = metered_spend_usd(config, repo.model_call_spend_rows(started_since=_day_start_iso(ctx.clock.now())))
        daily_left = max(float(cap) - today, 0.0)
        if limit is None or daily_left < limit:
            limit, reason = daily_left, "daily_cap"
    # limit None: no per-operation cap and no daily guard set (owner,
    # 2026-10-13): nothing limits the money, and the gate below still stops
    # a cancelled build's requests and settles what each one cost.
    details = {"reason": reason if limit is not None else None, "provider": route.provider,
               "limit_usd": None if limit is None else round(limit, 4),
               "spent_by_build_usd": round(spent_build, 4)}
    if limit is not None and not is_subscription_route(config, route.provider):
        usd = tokens * _price_per_million(config, route.provider) / 1_000_000
        budget = SpendBudget(
            SpendCaps(max_candidates=10**9, max_pairs=10**9, max_retries=10**9, max_calls=10**9,
                      max_total_tokens=10**15, max_estimated_usd=limit),
            cancelled=ctx.cancelled,
        )
        try:
            budget.check(SpendEstimate(calls=1, total_tokens=tokens, estimated_usd=usd))
        except SpendLimitExceeded as exc:
            raise _spend_paused(reason, {**details, "estimate_usd": round(usd, 4), "spend_check": str(exc)}) from exc
    # Every request of the rest of this attempt, whatever route it really
    # takes (a subscription route is never limited; a metered fallback is).
    def daily_envelope():
        from learnloop.source_retrieval.service_spend import SharedDailyEnvelope, midnight

        prices = {name: _price_per_million(config, name) for name in
                  {*config.ingest.cost_pause.prices, "zai-glm-ocr", "glm-ocr-local"}}
        return SharedDailyEnvelope(vault, repo, day=midnight(ctx.clock), clock=ctx.clock, cap=cap,
                                   name="ingest.cost_pause.daily_cap_usd", owner_kinds=None,
                                   price_per_million=_price_per_million(config, None), provider_prices=prices)

    gate = _request_gate(config, authorization_left, _request_output_ceiling(config, str(ctx.job.get("job_type") or "")),
                         cancelled=ctx.cancelled, daily_envelope=daily_envelope if cap is not None else None)
    ctx.hold(_requests_admitted(gate, details))


def _request_output_ceiling(config, job_type: str) -> int:
    """The output a request is reserved for when it names no ceiling of its
    own (epigraphs; append reconciliation names its own since K3.4): the most
    the pipeline keeps from one operation (an inventory window's ceiling; a
    synthesis run's total)."""

    budgets = config.ingest.budgets
    if job_type == "inventory":
        return max(int(budgets.inventory_output_tokens), int(budgets.inventory_output_ceiling_tokens))
    return max(int(budgets.synthesis_output_tokens), int(budgets.synthesis_shard_output_tokens),
               int(budgets.append_output_tokens))


def _request_gate(config, limit_usd: float | None, default_output_tokens: int, *, cancelled=None, daily_envelope=None):
    from learnloop.ai.spend import MeteredRequestGate, is_subscription_transport

    return MeteredRequestGate(
        cancelled=cancelled,
        limit_usd=limit_usd, daily_envelope=daily_envelope,
        price_per_token=lambda provider: _price_per_million(config, provider) / 1_000_000,
        is_subscription=lambda client: (
            is_subscription_transport(client=client)
            or is_subscription_route(config, getattr(client, "provider_name", None))
        ),
        default_output_tokens=max(int(default_output_tokens), 0),
    )


def _spend_paused(reason: str, details: Mapping[str, Any]):
    from learnloop.content.pipeline.runner import IngestRunnerError

    return IngestRunnerError(
        "Paused: this would spend more than allowed." if reason == "authorization"
        else "Paused: today's AI budget is used.",
        code="spend_paused",
        retryable=True,
        details=dict(details),
    )


@contextmanager
def _requests_admitted(gate, details: Mapping[str, Any]):
    """Hold ``gate`` over every model request of the attempt; a request it
    refused stops the job as ``spend_paused`` (whatever the pipeline made of
    the refusal on its way out)."""

    from learnloop.ai.execution import gate_model_requests
    from learnloop.content.pipeline.runner import IngestRunnerError, JobCancelled, WaitingForInput
    from learnloop.db.scopes import JobOwnershipLost

    try:
        with gate_model_requests(gate):
            yield gate
    except (JobCancelled, JobOwnershipLost, WaitingForInput):
        raise
    except Exception as exc:
        if gate.refusal is None or (isinstance(exc, IngestRunnerError) and exc.code == "spend_paused"):
            raise
        # What the job reported on its way out is kept (a preserved
        # candidate, for Retry's zero-model repair first).
        earlier = dict(exc.details) if isinstance(exc, IngestRunnerError) else {}
        reason = "daily_cap" if gate.refusal["reason"] == "daily_cap" else "authorization"
        raise _spend_paused(reason, {**earlier, **details, "reason": reason, "request": dict(gate.refusal),
                                     "spent_by_job_usd": round(gate.spent_usd, 4)}) from exc


def _cancel_rest_of_batch(ctx) -> None:
    """Stop the automatic build this job belongs to: the batch is flagged and
    its jobs still waiting go straight to cancelled (as a batch cancel does);
    the runner finishes this job as cancelled."""

    repo = ctx.repo
    batch_id = str(ctx.job["batch_id"])
    repo.request_ingest_batch_cancel(batch_id)
    for job in repo.ingest_jobs_for_batch(batch_id):
        if job["id"] != ctx.job_id and job["status"] in {"queued", "blocked", "waiting_for_input"}:
            repo.transition_unleased_ingest_job(
                job["id"], status="cancelled", phase="cancelled", message="Batch cancelled",
                error={"code": "cancelled", "message": "The batch was cancelled."}, clock=ctx.clock,
            )


def auto_apply_refusal(ctx) -> str | None:
    """Read immediately before an automatic build applies (F4, F5): the kill
    switches and the Undo generation, as they are now. A refusal (``auto_build_off``,
    ``auto_apply_off``, ``undone``) keeps the build's result as an unapplied record."""

    from learnloop.vault.loader import load_vault

    auto = ctx.payload.get("auto_build")
    if not isinstance(auto, Mapping):
        return None
    config = load_vault(ctx.vault_root).config
    if not config.ingest.auto_build:
        return "auto_build_off"
    if not config.ingest.auto_apply_passing_builds:
        return "auto_apply_off"
    source_id = str(auto.get("source_id") or "")
    if int(ctx.repo.source_auto_build_state(source_id)["generation"]) != int(auto.get("generation") or 0):
        return "undone"
    return None


def auto_apply_allowed(ctx) -> bool:
    return auto_apply_refusal(ctx) is None


class AutoApplyGate:
    """``apply_gate`` for a synthesis job: :func:`auto_apply_allowed`, keeping the refusal it last read so the run's
    auto-apply record can say which switch or Undo kept the build unapplied."""

    def __init__(self, ctx) -> None:
        self._ctx = ctx
        self.refusal: str | None = None

    def __call__(self) -> bool:
        self.refusal = auto_apply_refusal(self._ctx)
        return self.refusal is None


# ---------------------------------------------------------------------------
# Automatic subjects (Q7)
# ---------------------------------------------------------------------------


def subject_title_from(title: str) -> str:
    """A subject name from a book title: drop the author part, editions and
    subtitles, keep at most eight words."""

    name = re.split(r"\s+[—–]\s+|\s+-\s+|:\s+", title or "", maxsplit=1)[0]
    name = re.sub(r"\(.*?\)|\[.*?\]", "", name)
    name = re.sub(r"\b\d+(?:st|nd|rd|th)\s+edition\b", "", name, flags=re.IGNORECASE)
    words = name.split()[:8]
    return " ".join(words).strip() or "My library"


def ensure_subject(vault_root: Path, vault, source_id: str, title: str, *, clock: Clock | None = None) -> tuple[str, bool]:
    """The subject this source is filed under, creating a provisional one
    named from the book when nothing fits. ``(subject_id, created)``."""

    from learnloop.vault.loader import add_subject

    for source_set in vault.source_sets:
        if any(member.source_id == source_id for member in source_set.members):
            return source_set.subject_id, False
    name = subject_title_from(title)
    wanted = kebab_case(name) or "my-library"
    if wanted in vault.subjects:
        return wanted, False
    for subject_id, subject in vault.subjects.items():
        metadata = getattr(subject, "metadata", None)
        if kebab_case(str(getattr(metadata, "title", "") or "")) == wanted:
            return subject_id, False
    add_subject(vault_root, wanted, name, clock=clock)
    return kebab_case(wanted), True


# ---------------------------------------------------------------------------
# The job ledger
# ---------------------------------------------------------------------------


def child_batch_id(planner_job_id: str) -> str:
    """The build batch a planning job queues: derived from the planner, so a
    planner that dies after queuing it finds it again (review F3) and status,
    coverage and Undo find it even when the planner never saved its result."""

    return f"{AUTO_BUILD_BATCH_PREFIX}{planner_job_id}"


def _job_source_id(job: Mapping[str, Any]) -> str | None:
    payload = job.get("payload") or {}
    result = job.get("result") or {}
    return payload.get("source_id") or result.get("source_id")


def auto_jobs(repo, source_id: str) -> list[dict[str, Any]]:
    """This source's planning jobs, newest first: the whole history, filtered
    by source in SQL before anything is limited (review F10)."""

    return repo.ingest_jobs_for_source((AUTO_STUDY_MAP_JOB,), source_id)


def import_jobs(repo, source_id: str) -> list[dict[str, Any]]:
    return repo.ingest_jobs_for_source(("import",), source_id)


def _child_auto_info(repo, batch_id: str) -> dict[str, Any] | None:
    """The plan an automatic build batch carries on its synthesis job."""

    for job in repo.ingest_jobs_for_batch(batch_id):
        auto = (job.get("payload") or {}).get("auto_build")
        if job["job_type"] in {"bootstrap_synthesis", "append_synthesis"} and isinstance(auto, Mapping):
            return dict(auto)
    return None


def _outcome_from_child(repo, batch_id: str) -> dict[str, Any] | None:
    auto = _child_auto_info(repo, batch_id)
    if auto is None:
        return None
    outcome = {key: value for key, value in auto.items() if key not in {"job_tokens", "planner_job_id"}}
    outcome.update(outcome="building", build_batch_id=batch_id, recovered=True)
    return outcome


def planner_outcome(repo, job: Mapping[str, Any]) -> dict[str, Any] | None:
    """What a planning job decided: its saved result, or (when it died after
    queuing its build) the plan its build batch carries."""

    result = job.get("result") or {}
    if job.get("status") == "completed" and result:
        return dict(result)
    child = child_batch_id(str(job["id"]))
    if repo.get_ingest_batch(child) is not None:
        return _outcome_from_child(repo, child)
    return None


def latest_auto_outcome(repo, source_id: str) -> dict[str, Any] | None:
    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if outcome is not None:
            return outcome
    return None


def current_generation(repo, source_id: str) -> int:
    return int(repo.source_auto_build_state(source_id)["generation"])


def found_no_topics(job: Mapping[str, Any]) -> bool:
    """Whether a finished build's synthesis wrote no topic to practise: a book's first map (a bootstrap; an
    append may legitimately only link new text to the topics already there) with no learning object. Its answer
    was already asked for twice (``source_set_synthesis``: ``asks_again_without_a_topic``)."""

    result = job.get("result") or {}
    return (
        job.get("status") == "completed"
        and result.get("mode") == "bootstrap"
        and not int((result.get("item_counts") or {}).get("learning_object") or 0)
    )


def found_no_topics_before(repo, source_id: str, *, batch_id: str | None) -> bool:
    """Whether every finished build of the book other than ``batch_id`` (the build now applying) found no topic,
    and there was one: a section finished meanwhile was settled as needing nothing with no topic to cite it, so
    that answer was about the empty build, not the section. Undone builds count for nothing."""

    generation = current_generation(repo, source_id)
    empty = False
    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if not outcome or outcome.get("outcome") != "building" or outcome.get("build_batch_id") == batch_id:
            continue
        state = _build_state(repo, outcome, generation=generation)
        if state["undone"] or state["status"] != "completed":
            continue
        if not state["no_topics"]:
            return False
        empty = True
    return empty


def _build_state(repo, outcome: Mapping[str, Any], *, generation: int | None = None) -> dict[str, Any]:
    """What became of a ``building`` outcome's batch: its status, proposal,
    whether it applied, was taken back out, or left changes to look at."""

    batch_id = outcome.get("build_batch_id")
    batch = repo.get_ingest_batch(batch_id) if batch_id else None
    state: dict[str, Any] = {"batch": batch, "status": (batch or {}).get("status"), "proposal_id": None,
                             "applied": False, "undone": False, "pending": 0, "error": None,
                             "error_code": None, "error_details": {}, "no_topics": False, "append": False}
    source_id = outcome.get("source_id")
    if generation is None and source_id:
        generation = current_generation(repo, str(source_id))
    if generation is not None and int(outcome.get("generation") or 0) < generation:
        # Planned before the learner's Undo: never applies, never counts.
        state["undone"] = True
    if batch is None:
        return state
    for job in repo.ingest_jobs_for_batch(batch_id):
        error = job.get("error") or {}
        if error and job["status"] in {"failed", "blocked", "cancelled"} and state["error"] is None:
            state["error"] = error.get("message")
            state["error_code"] = error.get("code")
            state["error_details"] = dict(error.get("details") or {})
        if job["job_type"] not in {"bootstrap_synthesis", "append_synthesis"}:
            continue
        result = job.get("result") or {}
        state["proposal_id"] = result.get("proposal_id")
        state["applied"] = bool(result.get("applied") or result.get("auto_applied_item_ids"))
        state["append"] = "change_kind" in result
        state["no_topics"] = found_no_topics(job)
    if state["proposal_id"]:
        items = repo.proposal_items(state["proposal_id"])
        revertable = [item for item in items if _revertable(item)]
        if revertable and all(item.get("decision") == "rejected" for item in revertable):
            state["undone"] = True
        state["pending"] = sum(1 for item in items if item.get("decision") == "pending")
    return state


# What "take this book's questions back out" reverts: the topics (made
# dormant), the questions (made inactive) and the links between ideas. Ideas,
# skills and question recipes stay as inert records, so no evidence the
# learner earned is deleted (the proposal revert path cannot remove them).
_REVERTABLE_ITEM_TYPES = frozenset({"learning_object", "practice_item", "concept_edge"})


def _revertable(item: Mapping[str, Any]) -> bool:
    return item.get("item_type") in _REVERTABLE_ITEM_TYPES and item.get("operation") == "create"


@dataclass
class Coverage:
    """Which chapters of a book automatic builds cover (review F6).

    ``built``: a build finished (applied, or waiting for a look); ``reserved``:
    planned or building now; ``failed``: the last build for it failed or was
    stopped, or found no topic to practise (``empty``, a subset), and nothing
    later covers it. Undone builds count for nothing.

    A chapter whose build found no topic is not built: a press plans it again
    (the card's Try again, the whole book), while reading on never does, as
    with a failed one, so an empty answer is never asked for again unasked."""

    built: set[str] = field(default_factory=set)
    reserved: set[str] = field(default_factory=set)
    failed: set[str] = field(default_factory=set)
    empty: set[str] = field(default_factory=set)

    @property
    def covered(self) -> set[str]:
        """What a new build must not plan again."""

        return self.built | self.reserved


def coverage(repo, source_id: str, *, exclude_job_id: str | None = None) -> Coverage:
    generation = current_generation(repo, source_id)
    result = Coverage()
    for job in auto_jobs(repo, source_id):
        if job["id"] == exclude_job_id:
            continue
        outcome = planner_outcome(repo, job)
        if outcome is None:
            if _active(job):
                # A planner still to run reserves the chapters it was asked for.
                result.reserved.update((job.get("payload") or {}).get("chapter_ids") or [])
            continue
        if outcome.get("outcome") != "building":
            continue
        state = _build_state(repo, outcome, generation=generation)
        if state["undone"]:
            continue
        chapters = set(outcome.get("chapter_ids") or [])
        if state["batch"] is None or state["status"] in {"failed", "blocked", "cancelled"}:
            result.failed.update(chapters)
        elif _active(state["batch"]):
            result.reserved.update(chapters)
        elif state["no_topics"]:
            result.empty.update(chapters)
        else:
            result.built.update(chapters)
    result.empty -= result.covered
    result.failed = (result.failed | result.empty) - result.covered
    return result


def built_unit_ids(repo, source_id: str) -> set[str]:
    """Chapters an automatic build covers or is building, and not undone.
    Failed and stopped builds do not count (review F6)."""

    return coverage(repo, source_id).covered


def _active(job_or_batch: Mapping[str, Any] | None) -> bool:
    return bool(job_or_batch) and job_or_batch.get("status") in {"queued", "running", "waiting_for_input"}


def _source_work_active(repo, source_id: str, *, ignore_batch_id: str | None = None) -> bool:
    return _source_work_waiting_on(repo, source_id, ignore_batch_id=ignore_batch_id) is not None


def _source_work_waiting_on(repo, source_id: str, *, ignore_batch_id: str | None = None) -> str | None:
    """Whether the book's automatic-build work is unfinished, and on whom:
    ``"worker"`` (some of it is queued or running), ``"learner"`` (all of it
    waits for the learner's input), or ``None`` (none is unfinished)."""

    statuses: list[str] = []
    for job in auto_jobs(repo, source_id):
        if job["batch_id"] != ignore_batch_id and _active(job):
            statuses.append(str(job["status"]))
        outcome = planner_outcome(repo, job)
        if outcome and outcome.get("outcome") == "building":
            batch_id = outcome.get("build_batch_id")
            batch = repo.get_ingest_batch(batch_id) if batch_id and batch_id != ignore_batch_id else None
            if _active(batch):
                statuses.append(str(batch["status"]))
    if not statuses:
        return None
    return "learner" if all(status == "waiting_for_input" for status in statuses) else "worker"


# ---------------------------------------------------------------------------
# The planning job (handler for AUTO_STUDY_MAP_JOB)
# ---------------------------------------------------------------------------


def _source_from_dependency(ctx) -> str | None:
    for dep_id in ctx.repo.ingest_job_dependency_ids(ctx.job_id):
        dependency = ctx.repo.get_ingest_job(dep_id)
        if dependency and dependency.get("job_type") == "import":
            source_id = (dependency.get("result") or {}).get("source_id")
            if source_id:
                return str(source_id)
    return None


@dataclass
class BuildPlanChoice:
    """What a build would cover, and its plan totals (no writes, no calls)."""

    extraction_id: str
    revision_id: str
    chapters: list[Chapter]
    whole: bool
    unit_ids: list[str]
    stages: dict[str, int]
    totals: dict[str, Any]
    outline: Any
    #: Units of the book that are exam material (the one exam predicate,
    #: ``content.sources.exam_material``: ``held_out_evaluation`` units, exam
    #: roles): never built as teaching.
    withheld_unit_ids: frozenset[str] = frozenset()

    @property
    def info(self) -> dict[str, Any]:
        return {"chapters": [chapter.label for chapter in self.chapters],
                "chapter_ids": [chapter.unit_id for chapter in self.chapters],
                "whole_source": self.whole}


@dataclass(frozen=True)
class ScopeDecision:
    """What :func:`_choose_scope` decided and from what: the choice (``None`` when nothing is built), the rule that
    picked it, and what it passed over, for the build's decision record (:func:`build_scope_record`)."""

    choice: BuildPlanChoice | None
    rule: str
    #: Exam-material units left out; ``None``: the whole reading is exam material.
    withheld: frozenset[str] | None
    #: The chapters left once exam material is out, and the book's automatic-build coverage then.
    chapters: tuple[Chapter, ...] = ()
    coverage: Coverage | None = None


def _choose_scope(repo, config, vault, source_id: str, resolved: tuple[str, str], *,
                  chapter_ids: Sequence[str] | None, start_unit_id: str | None,
                  exclude_job_id: str | None) -> ScopeDecision:
    from learnloop.content.pipeline.build_plan import build_build_plan
    from learnloop.content.sources.source_outline import build_source_outline

    revision_id, extraction_id = resolved
    outline = build_source_outline(repo, extraction_id)
    withheld = exam_material_units(vault, repo, source_id, revision_id, extraction_id)
    if withheld is None:
        # The whole book is exam material: nothing is built from it.
        return ScopeDecision(None, SCOPE_WHOLE_READING_EXAM, None)
    chapters = _without_units(outline_chapters(outline), withheld)
    book_coverage = coverage(repo, source_id, exclude_job_id=exclude_job_id)
    covered = book_coverage.covered
    whole = False
    if chapter_ids:
        rule = SCOPE_CHAPTERS_ASKED
        wanted = set(chapter_ids)
        picked = [
            chapter for chapter in chapters
            if chapter.unit_id in wanted and chapter.unit_id not in covered and not _is_front_matter(chapter)
        ]
    else:
        cap = int(config.ingest.budgets.quick_add_scope_input_tokens)
        if not covered and outline.approx_tokens <= cap:
            rule = SCOPE_WHOLE_SOURCE
            picked, whole = list(chapters), True
        else:
            rule = SCOPE_READING_ORDER
            picked = reading_order_scope(
                chapters, built=covered, start_unit_id=start_unit_id,
                cap_tokens=cap, floor_tokens=min(FLOOR_TOKENS, max(cap // 4, 1)),
            )
    decided = partial(ScopeDecision, withheld=frozenset(withheld), chapters=tuple(chapters), coverage=book_coverage)
    if not picked:
        return decided(None, rule)
    unit_ids = [unit_id for chapter in picked for unit_id in chapter.unit_ids]
    plan = build_build_plan(
        repo, config, vault, subject_id=None,
        selections=[{"extraction_id": extraction_id, "selected_unit_ids": unit_ids}],
    ).as_dict()
    stages = {str(stage.get("stage")): int(stage.get("input_tokens") or 0) + int(stage.get("max_output_tokens") or 0)
              for stage in plan.get("stages") or []}
    return decided(BuildPlanChoice(
        extraction_id=extraction_id, revision_id=revision_id, chapters=picked, whole=whole and not withheld,
        unit_ids=unit_ids, stages=stages, totals=dict(plan["totals"]), outline=outline,
        withheld_unit_ids=frozenset(withheld),
    ), rule)


#: The decision record of an automatic build's scope: which chapters it takes and which it passes over, and why.
INGEST_BUILD_SCOPE = "ingest_build_scope"
#: How :func:`_choose_scope` picked: the chapters the learner asked for, the whole book (it fits the cap and nothing
#: is built), reading order from where the learner is (up to the cap), or nothing (the reading is all exam material).
SCOPE_CHAPTERS_ASKED = "chapters_asked"
SCOPE_WHOLE_SOURCE = "whole_source"
SCOPE_READING_ORDER = "reading_order"
SCOPE_WHOLE_READING_EXAM = "whole_reading_exam_material"


def build_scope_record(decision: ScopeDecision, *, source_id: str, job_id: str | None,
                       resolved: tuple[str, str]) -> Any:
    """The build scope's decision record (pure): the chapters chosen, the exam-material units withheld, the chapters
    skipped because a build already covers them (built or being built), and how many were left for later."""

    from learnloop import provenance

    revision_id, extraction_id = resolved
    choice = decision.choice
    chosen = {chapter.unit_id for chapter in choice.chapters} if choice is not None else set()
    alternatives: list[dict[str, Any]] = []
    if decision.withheld:
        alternatives += [{"ref": provenance.ref(unit_id), "lost_by": "exam_material"}
                         for unit_id in sorted(decision.withheld)]
    built = decision.coverage.built if decision.coverage is not None else set()
    reserved = decision.coverage.reserved if decision.coverage is not None else set()
    left = 0
    for chapter in decision.chapters:
        if chapter.unit_id in chosen:
            continue
        if chapter.unit_id in built:
            alternatives.append({"ref": provenance.ref(chapter.unit_id), "lost_by": "already_built"})
        elif chapter.unit_id in reserved:
            alternatives.append({"ref": provenance.ref(chapter.unit_id), "lost_by": "being_built"})
        else:
            left += 1
    job = provenance.ref(job_id)
    return provenance.DecisionRecord(
        kind=INGEST_BUILD_SCOPE,
        status="chosen" if choice is not None else "excluded",
        subject_kind="job" if job else None,
        subject_id=job,
        chosen_ref=provenance.ref(source_id),
        decided_by="auto_study_map",
        rule=decision.rule,
        alternatives=tuple(alternatives),
        facts={
            "source_id": provenance.ref(source_id),
            "revision_id": provenance.ref(revision_id),
            "extraction_id": provenance.ref(extraction_id),
            "chapter_ids": [provenance.ref(chapter.unit_id) for chapter in choice.chapters] if choice else [],
            "unit_count": len(choice.unit_ids) if choice else 0,
            "whole_source": bool(choice.whole) if choice else False,
            "withheld_unit_count": len(decision.withheld) if decision.withheld is not None else None,
            "chapters_left_for_later": left,
        },
    )


def _record_build_scope(ctx, decision: ScopeDecision, *, source_id: str, resolved: tuple[str, str]) -> None:
    """Write :func:`build_scope_record` in a short transaction of its own; never raises."""

    from learnloop import provenance
    from learnloop.db.stores.provenance import write_decision

    try:
        record = build_scope_record(decision, source_id=source_id, job_id=ctx.job_id, resolved=resolved)
    except Exception as exc:  # noqa: BLE001 - a record never changes the decision it describes
        logging.getLogger(__name__).warning("decision record %r not built (trace %s): %s", INGEST_BUILD_SCOPE,
                                            provenance.current_trace(), type(exc).__name__)
        return
    write_decision(ctx.repo, record)


def exam_material_units(vault, repo, source_id: str, revision_id: str | None,
                        extraction_id: str) -> frozenset[str] | None:
    """The book's units that are exam material, by the one exam predicate
    (``content.sources.exam_material``, read through
    ``source_retrieval.corpus.source_exam_exclusions``: exam-role members and
    unit overrides in every revision, outline role picks ``exam``, and every
    ``held_out_evaluation`` unit whatever its member's role, the book's own
    before its first study map included; unresolvable units fail closed).
    ``None``: the whole extraction is exam material. An automatic build never
    takes them as teaching (the exam composition checks at UX Phase 1's and
    exam protection's landings on main)."""

    from learnloop.db.stores.source_block_fts import extraction_units
    from learnloop.source_retrieval.corpus import source_exam_exclusions

    exam = source_exam_exclusions(vault, repo, source_id=source_id, revision_id=revision_id)
    if extraction_id in exam.extractions:
        return None
    if not exam.spans:
        return frozenset()
    with repo.connection() as connection:
        units = extraction_units(connection, extraction_id)
    return frozenset(
        unit.unit_id for unit in units
        if any((extraction_id, span_id) in exam.spans for span_id in unit.span_ids)
    )


def _without_units(chapters: Sequence[Chapter], withheld: frozenset[str]) -> list[Chapter]:
    """Chapters minus their withheld units; a chapter left with none is dropped."""

    if not withheld:
        return list(chapters)
    kept: list[Chapter] = []
    for chapter in chapters:
        unit_ids = tuple(unit_id for unit_id in chapter.unit_ids if unit_id not in withheld)
        if not unit_ids:
            continue
        if len(unit_ids) == len(chapter.unit_ids):
            kept.append(chapter)
        else:
            kept.append(replace(chapter, unit_ids=unit_ids))
    return kept


def preview_auto_build(vault_root: Path, repo, source_id: str, *, whole_book: bool = False,
                       chapter_ids: Sequence[str] | None = None, approved: bool = False,
                       route: AuthoringRoute | None = None, now: datetime | None = None) -> dict[str, Any]:
    """The zero-call dry run of an automatic build (review F2): what it would
    cover, the route, tokens, money and whether it would ask first or stop.
    Writes nothing and calls no model."""

    from learnloop.clock import SystemClock
    from learnloop.vault.loader import load_vault

    vault = load_vault(vault_root)
    config = vault.config
    report: dict[str, Any] = {"source_id": source_id, "model_calls": 0, "writes": 0}
    artifact = repo.get_source_artifact(source_id)
    if artifact is None:
        return {**report, "status": "unknown_source"}
    if not config.ingest.auto_build:
        return {**report, "status": "auto_build_off"}
    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return {**report, "status": "not_ready"}
    if whole_book and not chapter_ids:
        from learnloop.content.sources.source_outline import build_source_outline

        chapter_ids = [chapter.unit_id for chapter in outline_chapters(build_source_outline(repo, resolved[1]))]
    choice = _choose_scope(repo, config, vault, source_id, resolved, chapter_ids=chapter_ids,
                           start_unit_id=None, exclude_job_id=None).choice
    if choice is None:
        return {**report, "status": "nothing_to_build"}
    route = route or authoring_route_for(vault.root, config)
    cost = decide_cost(config, repo, route.provider, choice.totals, approved=approved,
                       now=now or SystemClock().now())
    status = "would_build"
    if not route.ready:
        status = "needs_ai"
    elif not route.consented(vault.root):
        status = "needs_ok"
    elif cost.pause == "budget_used":
        status = "would_stop_budget_used"
    elif cost.pause is not None:
        status = "would_ask_first"
    return {
        **report,
        "status": status,
        "provider": route.provider,
        "route_ready": route.ready,
        **choice.info,
        "unit_count": len(choice.unit_ids),
        "stages": choice.stages,
        "totals": choice.totals,
        **cost.as_dict(),
        "threshold_usd": float(config.ingest.cost_pause.threshold_usd),
        "daily_cap_usd": config.ingest.cost_pause.daily_cap_usd,
        "applies": bool(config.ingest.auto_apply_passing_builds),
    }


def run_auto_study_map(ctx) -> dict[str, Any]:
    """Plan (and queue) the automatic question build for one source."""

    from learnloop.content.pipeline.quick_add import _default_brief
    from learnloop.content.pipeline.runner import IngestRunnerError, JobSpec
    from learnloop.vault.loader import load_vault
    from learnloop.vault.writer import upsert_source_set
    from learnloop.vault_lock import vault_mutation_lock

    payload = ctx.payload
    # An earlier attempt of this job may have queued its build and died before
    # saving its result (review F3): that build is the answer.
    recovered = _outcome_from_child(ctx.repo, child_batch_id(ctx.job_id))
    if recovered is not None:
        return recovered
    source_id = payload.get("source_id") or _source_from_dependency(ctx)
    if not source_id:
        raise IngestRunnerError("The automatic build has no source to plan for.", code="source_missing")
    base = {"source_id": source_id}
    vault = load_vault(ctx.vault_root)
    config = vault.config
    if not config.ingest.auto_build:
        return {"outcome": "skipped", "reason": "auto_build_off", **base}
    artifact = ctx.repo.get_source_artifact(source_id)
    if artifact is None:
        raise IngestRunnerError(f"Source {source_id!r} is not in the library.", code="source_missing")
    if payload.get("problem_set") or not artifact.get("reader_enabled", 1):
        return {"outcome": "skipped", "reason": "problem_set", **base}
    resolved = _completed_extraction(ctx.repo, source_id)
    if resolved is None:
        raise IngestRunnerError("This source has no text yet.", code="not_extracted", retryable=True)
    revision_id, extraction_id = resolved
    generation = current_generation(ctx.repo, source_id)

    ctx.report("inventoried", message="Choosing what to build first")
    decision = _choose_scope(
        ctx.repo, config, vault, source_id, resolved,
        chapter_ids=payload.get("chapter_ids"), start_unit_id=payload.get("start_unit_id"),
        exclude_job_id=ctx.job_id,
    )
    _record_build_scope(ctx, decision, source_id=source_id, resolved=resolved)
    choice = decision.choice
    if choice is None:
        return {"outcome": "skipped", "reason": "nothing_to_build", **base}
    plan_info = choice.info
    unit_ids = choice.unit_ids

    route = ctx.services.authoring_route(ctx)
    if not route.ready:
        return {"outcome": "waiting", "reason": "no_ai", "provider": route.provider,
                "message": route.message, **plan_info, **base}
    if not route.consented(ctx.vault_root):
        return {"outcome": "waiting", "reason": "needs_consent", "provider": route.provider,
                "consent_key": route.consent_key, **plan_info, **base}

    cost = decide_cost(config, ctx.repo, route.provider, choice.totals,
                       approved=bool(payload.get("approved")), now=ctx.clock.now())
    if cost.pause is not None:
        return {"outcome": "paused", "reason": "cost", "cost_reason": cost.pause,
                "provider": route.provider, **cost.as_dict(), **plan_info, **base}

    revision = ctx.repo.get_source_revision(revision_id)
    title = learner_title(artifact, revision)
    category = artifact.get("acquisition_kind")
    role = source_kind(category).suggested_role
    source_set_id = f"sset_quickadd_{source_id}"
    with vault_mutation_lock(ctx.vault_root, purpose="auto_study_map"):
        subject_id, created = ensure_subject(ctx.vault_root, vault, source_id, title, clock=ctx.clock)
        vault = load_vault(ctx.vault_root)
        existing = next((s for s in vault.source_sets if s.id == source_set_id), None)
        before = [member for member in (existing.members if existing else []) if member.source_id == source_id]
        overrides = {entry.unit_id: entry.role_override for member in before for entry in member.scope
                     if entry.role_override}
        previous = [entry.unit_id for member in before for entry in member.scope]
        order = {unit.unit_id: index for index, unit in enumerate(choice.outline.units)}
        # Exam material marked since an earlier build leaves the scope too; a
        # unit with a role override (an owner's exam scope among them) never does.
        scope = sorted((set(previous) | set(unit_ids)) - (choice.withheld_unit_ids - set(overrides)),
                       key=lambda unit_id: order.get(unit_id, len(order)))
        # The scope names the reading its unit ids were chosen on (exam
        # protection by extraction identity): this reading, unless earlier
        # entries came from a reading not recorded as this one, whose ids are
        # then kept as they were and the scope names no reading.
        recorded = {member.scope_extraction_id for member in before if member.scope}
        reading = ({"scope_extraction_id": extraction_id, "scope_revision_id": revision_id}
                   if recorded <= {extraction_id} else {})
        upsert_source_set(
            ctx.vault_root,
            {
                "id": source_set_id,
                "subject_id": existing.subject_id if existing else subject_id,
                "title": title or source_set_id,
                "members": [{
                    "source_id": source_id,
                    "revision_id": revision_id,
                    "default_role": role,
                    "scope": [{"unit_id": unit_id, **({"role_override": overrides[unit_id]}
                                                      if unit_id in overrides else {})} for unit_id in scope],
                    "priority": 1,
                    **reading,
                }],
            },
            clock=ctx.clock,
        )
    brief = _default_brief({"practice_items": "as_you_read"}, title, subject_id, vault=vault)
    apply = bool(config.ingest.auto_apply_passing_builds)
    outcome = {
        "outcome": "building",
        "subject_id": subject_id,
        "subject_created": created,
        "source_set_id": source_set_id,
        "unit_ids": unit_ids,
        "provider": route.provider,
        "applies": apply,
        "generation": generation,
        **cost.as_dict(),
        **plan_info,
        **base,
    }
    # The plan travels with the build (same enqueue transaction), so the build
    # is never orphaned from its book: status, coverage and Undo read it there.
    auto = {key: value for key, value in outcome.items() if key not in {"outcome", "applies"}}
    auto["planner_job_id"] = ctx.job_id
    synthesis_tokens = sum(tokens for stage, tokens in choice.stages.items() if stage != "inventory")
    build_batch_id = ctx.enqueue_batch(
        "bootstrap_synthesis",
        [
            JobSpec("inventory", {"extraction_id": extraction_id,
                                  "units": [{"unit_id": unit_id, "role": role} for unit_id in unit_ids],
                                  "auto_build": {**auto, "job_tokens": choice.stages.get("inventory", 0)}}),
            JobSpec(
                "bootstrap_synthesis",
                {"source_set_id": source_set_id, "brief": brief, "mode": "auto", "apply": apply,
                 "auto_build_source_id": source_id,
                 # An append sends only these chapters' inventories: each
                 # earlier chapter went with its own build, and re-sending
                 # them made every append grow with the book. A first build
                 # (bootstrap) reads the whole scope and ignores this.
                 "new_unit_ids": {revision_id: list(unit_ids)},
                 "auto_build": {**auto, "job_tokens": synthesis_tokens}},
                depends_on=(0,),
            ),
        ],
        subject_id=subject_id,
        source_set_id=source_set_id,
        priority=BUILD_PRIORITY,
        batch_id=child_batch_id(ctx.job_id),
        # The planned build is this pressed planner's own work: it carries the
        # planner's grant, if any (T1 landing review round 2).
        inherit_grant=True,
    )
    return {**outcome, "build_batch_id": build_batch_id}


def practice_expansion_payload(learning_object_ids: Sequence[str], reason: str,
                               source_refs: Sequence[Mapping[str, Any]] | None = None,
                               topic_keys: Mapping[str, str] | None = None) -> dict[str, Any]:
    """A practice_expansion job's payload, whoever queues it (the sidecar, or a build that just applied).

    ``topic_keys`` marks topic work (``reader_topic_question_work``): each topic's checkpoint scope. A payload
    without it is a section job's, keyed by its whole topic list, as every one queued before topic work."""

    payload = {
        "learning_object_ids": list(learning_object_ids),
        "reason": reason,
        "source_refs": [dict(ref) for ref in source_refs or []],
    }
    if topic_keys is not None:
        payload["topic_keys"] = {str(lo): str(key) for lo, key in topic_keys.items()}
    return payload


def start_waiting_sections(ctx: JobContext, source_id: str) -> int:
    """A build's synthesis finished: start the question writing of every
    section the learner finished while this book's topics were not in yet,
    now that they may be, and the first sets of the topics it applied whose
    every cited passage the learner has seen (``reader.part_read``). Returns
    how many batches were queued. Best effort.

    A section none of whose topics is in yet stays waiting: the build may
    have left them for a look, and the next read of the books, once the build
    has settled, either starts it or settles it as needing nothing. Each claim,
    its queueing and the batch it names are one transaction, so a section
    either keeps waiting or has exactly one batch.

    While every earlier build of the book found no topic, a section finished
    meanwhile was settled as needing nothing with nothing to cite it: it is
    decided again here, from the topics this build applied (its stamp moves
    from :data:`~learnloop.reader.section_generation.NONE_NEEDED` to the
    claim, as a waiting one's does)."""

    from learnloop.ai import plan_fallback
    from learnloop.content.pipeline.add_source import _completed_extraction, found_no_topics_before
    from learnloop.vault.loader import load_vault

    queued = 0
    try:
        resolved = _completed_extraction(ctx.repo, source_id)
        if resolved is None:
            return 0
        extraction_id = resolved[1]
        rows = [(SG.WAITING_FOR_BUILD, row)
                for row in ctx.repo.deferred_section_generations(SG.WAITING_FOR_BUILD, extraction_id=extraction_id)]
        settled = ctx.repo.deferred_section_generations(SG.NONE_NEEDED, extraction_id=extraction_id)
        if settled and found_no_topics_before(ctx.repo, source_id, batch_id=ctx.job.get("batch_id")):
            rows.extend((SG.NONE_NEEDED, row) for row in settled)
        # The part read: a learner who stopped reading while this build ran gets the first sets of the topics it
        # applied whose passages they saw, now, not on their next visit.
        part_read = extraction_id in PART_READ.read_readings(ctx.repo)
        if not rows and not part_read:
            return 0
        vault = load_vault(ctx.vault_root)  # the topics this build just applied

        def enqueue(lo_ids, reason, refs, topic_keys):
            return ctx.enqueue_batch(
                "practice_expansion",
                [JobSpec("practice_expansion", practice_expansion_payload(lo_ids, reason, refs, topic_keys))],
            )

        for stamp, row in rows:
            section_id = str(row["section_id"])
            lo_ids = SG.section_generation_candidates(vault, ctx.repo, extraction_id=extraction_id,
                                                      section_id=section_id)
            if not lo_ids:
                continue
            refs = RPROG.source_refs_for_section(vault, ctx.repo, extraction_id=extraction_id, section_id=section_id,
                                                 learning_object_ids=lo_ids)
            # Reading progress is not a press: the writing asks nothing and carries no grant. The stamp's move,
            # the topics' claims and the batch are one transaction (a section started elsewhere meanwhile is
            # left to it).
            with plan_fallback.quiet():
                batch_id = SG.claim_section_topics(
                    ctx.repo, extraction_id=extraction_id, section_id=section_id, lo_ids=lo_ids, refs=refs,
                    enqueue=enqueue, from_stamp=stamp, source_id=source_id,
                    requested=SG.section_topic_requests(vault, ctx.repo, lo_ids),
                )
            if batch_id is not None:
                queued += 1
        if part_read:
            # The build's own batch is still running here, so its chapter is not "settled" yet by the shared
            # definition; what it applied is in ``vault`` (topics it left for a look are not, and come in when a
            # review applies them). Not remembered: this readiness is this hook's alone.
            with plan_fallback.quiet():
                queued += len(PART_READ.reconcile_part_read(vault, ctx.repo, extraction_id=extraction_id, enqueue=enqueue,
                                                  topics_settled=lambda _section_id: (True, None), remember=False))
    except JobCancelled:
        pass  # this build was cancelled meanwhile: the sections keep waiting, nothing was queued
    except Exception:  # noqa: BLE001 - starting a section's writing must never fail the build that applied
        logging.getLogger(__name__).warning("could not start a waiting section's questions", exc_info=True)
    return queued


def after_auto_build(ctx) -> None:
    """An automatic build's synthesis finished: act on reading progress that
    arrived while it ran (review F7). Best effort.

    It holds no reading lock (it runs on the worker, or in a CLI drain), so
    the follow-on and the settle are one transaction, and the settle is
    exactly the revision read (reading-hardening verify, F1): a cancel that
    settled the request first, or a newer request, leaves nothing to queue,
    and a cancel of this build that committed first queues nothing either. A
    request left pending that way is due for the reading sweep."""

    auto = ctx.payload.get("auto_build")
    if not isinstance(auto, Mapping) or not auto.get("source_id"):
        return
    from learnloop.content.pipeline.runner import JobCancelled, JobSpec

    start_waiting_sections(ctx, str(auto["source_id"]))
    try:
        source_id = str(auto["source_id"])
        request = ctx.repo.pending_reading_request(source_id)
        if request is None:
            return
        wanted = _wanted_chapters(ctx.repo, ctx.vault_root, source_id, request)
        with ctx.repo.atomic():
            # Exactly the request acted on (F9): a newer one recorded meanwhile
            # stays, and one already settled (by a cancel) queues nothing.
            if not ctx.repo.settle_reading_request(source_id, request["revision"]):
                return
            if wanted:
                ctx.enqueue_batch(
                    AUTO_BUILD_WORKFLOW,
                    [JobSpec(AUTO_STUDY_MAP_JOB, {"source_id": source_id, "chapter_ids": wanted})],
                    priority=BUILD_PRIORITY,
                )
    except JobCancelled:
        return  # this build was cancelled meanwhile: nothing queued, nothing settled
    except Exception:  # noqa: BLE001 - a follow-up must never fail the build that applied
        import logging

        logging.getLogger(__name__).warning("could not act on reading progress after a build", exc_info=True)


# ---------------------------------------------------------------------------
# Follow-ups the shell and the Reader ask for
# ---------------------------------------------------------------------------


def request_auto_build(ingest_jobs, source_id: str, *, approved: bool = False,
                       chapter_ids: Sequence[str] | None = None, start_unit_id: str | None = None,
                       answers_revision: int | None = None) -> str | None:
    """Plan another automatic build for ``source_id`` (connect, build now,
    keep ahead). ``approved`` is the learner's explicit "Build them": it passes
    the confirmation threshold once, for the chapters the pause named (never
    the daily cap). ``answers_revision``: the book's reading request this
    build answers, settled in the same transaction; ``None`` is returned and
    nothing queued when that request is no longer pending (see
    :meth:`~learnloop.content.pipeline.jobs.DurableIngestJobs.enqueue_auto_build`)."""

    if approved and chapter_ids is None:
        repo = ingest_jobs.repository
        outcome = latest_auto_outcome(repo, source_id) or {}
        if outcome.get("outcome") == "paused":
            chapter_ids = outcome.get("chapter_ids")
        elif outcome.get("outcome") == "building":
            state = _build_state(repo, outcome)
            if state["error_code"] == "spend_paused":
                chapter_ids = outcome.get("chapter_ids")
    return ingest_jobs.enqueue_auto_build(
        source_id, approved=approved, chapter_ids=chapter_ids, start_unit_id=start_unit_id,
        answers_revision=answers_revision,
    )


def release_waiting_builds(ingest_jobs) -> list[str]:
    """After an AI is connected: plan again for every book waiting on it, and
    act on reading progress that waited (complete history, review F10)."""

    repo = ingest_jobs.repository
    released: list[str] = []
    for job in repo.latest_ingest_job_per_source(AUTO_STUDY_MAP_JOB):
        source_id = _job_source_id(job)
        if not source_id or _active(job):
            continue
        result = job.get("result") or {}
        if job["status"] == "completed" and result.get("outcome") == "waiting" and result.get("reason") in {"no_ai", "needs_consent"}:
            request_auto_build(ingest_jobs, source_id)
            released.append(source_id)
    reconcile_reading_builds(ingest_jobs, skip=set(released))
    return released


def _keep_ahead_ready(repo, vault_root: Path, source_id: str) -> bool:
    """Whether a book's questions may grow with reading now: it has an
    automatic build that was not undone, auto-build is on and nothing for it
    is running."""

    from learnloop.config.loader import load_config

    # The config alone (review F1): this runs on the Reader's progress path,
    # and parsing the whole vault there stalled the serial sidecar.
    if not load_config(Path(vault_root) / "learnloop.toml").ingest.auto_build:
        return False
    generation = current_generation(repo, source_id)
    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if outcome and outcome.get("outcome") == "building":
            return not _build_state(repo, outcome, generation=generation)["undone"]
    return False


def _wanted_chapters(repo, vault_root: Path, source_id: str, state: Mapping[str, Any]) -> list[str]:
    """The chapters a pending reading request asks for (none: nothing to do)."""

    if not _keep_ahead_ready(repo, vault_root, source_id):
        return []
    extraction_id = str(state.get("extraction_id") or "")
    section_id = str(state.get("section_id") or "")
    if not extraction_id or not section_id or repo.get_extraction_run(extraction_id) is None:
        return []
    chapters = outline_chapters(_unit_tree(repo, extraction_id))
    cover = coverage(repo, source_id)
    # Failed chapters wait for the card's Retry instead of looping here.
    return [chapter.unit_id for chapter in chapters_to_keep_ahead(chapters, section_id, cover.covered | cover.failed)]


def reconcile_reading_builds(ingest_jobs, *, skip: Iterable[str] = ()) -> list[str]:
    """Act on every book's pending reading request: at startup, on reconnection
    (review F7). A failure here is never only logged (finishing pass, F8;
    reading-hardening): a failed act is recorded with a fresh backoff, and a
    request whose act could not even start (its read failed) stays pending,
    which is due for the reading sweep. Returns the books whose build was
    queued."""

    repo = ingest_jobs.repository
    skipped = set(skip)
    started: list[str] = []
    try:
        pending = repo.pending_reading_requests()
    except Exception:  # noqa: BLE001 - the requests stay due for the sweep
        import logging

        logging.getLogger(__name__).warning("could not read the pending reading positions", exc_info=True)
        ingest_jobs.wake_reading_retries()
        return started
    for state in pending:
        source_id = str(state["source_id"])
        if source_id in skipped:
            continue  # a build was just asked for; the sweep acts after it
        try:
            outcome = act_on_reading_request(ingest_jobs, source_id, rearm=True)
        except Exception:  # noqa: BLE001 - one book's failure is kept for the sweep
            import logging

            logging.getLogger(__name__).warning("could not act on a book's pending reading position", exc_info=True)
            ingest_jobs.wake_reading_retries()
            continue
        if outcome and outcome.get("batch_id"):
            started.append(source_id)
    return started


def plan_reading_advance(ingest_jobs, source_id: str, extraction_id: str, section_id: str) -> dict[str, Any] | None:
    """Keep one chapter ahead of ``section_id`` (Q6), or say why not now.

    ``None``: nothing to do (not a book whose questions grow with reading, or
    the next chapter is already covered). ``{"deferred": True}``: the book's
    work is running; the request waits for it. Otherwise the chapters to
    build (``chapter_ids``, ``chapters``). It only reads: the caller queues
    the build and settles the request it acted on, in one transaction
    (:func:`act_on_reading_request`; reading-hardening verify, F1).

    It runs on the Reader's progress RPC, so it stays cheap (round-2 review
    F1): the chapter list comes from the unit tree, never the full outline
    (which loads the book's text once per unit), the switch from the config,
    never the whole vault, and the build itself is only queued; its planning
    runs on the ingest worker."""

    repo = ingest_jobs.repository
    if not _keep_ahead_ready(repo, ingest_jobs.vault_root, source_id):
        return None
    waiting_on = _source_work_waiting_on(repo, source_id)
    if waiting_on is not None:
        return {"deferred": True, "source_id": source_id, "section_id": section_id, "waiting_on": waiting_on}
    if repo.get_extraction_run(extraction_id) is None:
        return None
    chapters = outline_chapters(_unit_tree(repo, extraction_id))
    cover = coverage(repo, source_id)
    wanted = chapters_to_keep_ahead(chapters, section_id, cover.covered | cover.failed)
    if not wanted:
        return None
    return {"source_id": source_id, "chapter_ids": [chapter.unit_id for chapter in wanted],
            "chapters": [chapter.label for chapter in wanted]}


def act_on_reading_request(ingest_jobs, source_id: str, *, rearm: bool = False,
                           now: datetime | None = None) -> dict[str, Any] | None:
    """Act on the book's pending reading request, exactly its current revision
    (finishing pass, F8 and F9). Raises when acting fails, after recording it.

    One lock serialises the acting (the Reader's RPC, the reading sweep, the
    start and a cancel), so a request is never acted on twice at once.
    Recording a newer request does not wait for the lock: it advances the
    revision, so settling the older one cannot erase it, and the newer one is
    acted on next.

    * queued, or nothing to do: the request is settled. A build is queued in
      the settle's own transaction, and only while the request is still
      pending at the revision read (reading-hardening verify, F1): a cancel
      that settled it first (in this process the lock rules that out; the
      CLI's cancel does not hold it) or a newer request leaves nothing queued
      and the outcome says ``superseded``. A newer request is acted on next;
    * deferred (the book's work is unfinished): it stays due, and the reading
      sweep acts on it once that work ends. A deferral is not a failure: a
      failed attempt it follows is forgotten. Work that waits on the worker
      makes sure the worker runs (after a restart nothing else may start it);
    * failed: its attempts are counted and its retry time is set, backed off
      from ``now`` (default: the host's reading clock); ``rearm`` starts a
      fresh backoff, as the start does. The Reader's next report asks again
      meanwhile. A request is never given up."""

    repo = ingest_jobs.repository
    with ingest_jobs.reading_lock:
        request = repo.pending_reading_request(source_id)
        if request is None:
            return None
        try:
            outcome = plan_reading_advance(ingest_jobs, source_id, request["extraction_id"], request["section_id"])
            if outcome and not outcome.get("deferred") and outcome.get("chapter_ids"):
                batch_id = request_auto_build(ingest_jobs, source_id, chapter_ids=list(outcome["chapter_ids"]),
                                              answers_revision=request["revision"])
                outcome = ({"batch_id": batch_id, "source_id": source_id, "chapters": outcome.get("chapters")}
                           if batch_id else {"superseded": True, "source_id": source_id})
                return outcome  # queued and settled together, or a cancel or a newer request came first
        except Exception:
            attempts = 1 if rearm else request["attempts"] + 1
            _note_reading_failure(ingest_jobs, source_id, request["revision"], attempts, now=now)
            raise
        if not (outcome or {}).get("deferred"):
            repo.settle_reading_request(source_id, request["revision"])
            return outcome
        if request["attempts"] or request["retry_at"] is None:
            repo.defer_reading_request(source_id, request["revision"],
                                       retry_at=utc_now_iso(FrozenClock(now or ingest_jobs.reading_now())))
    if outcome.get("waiting_on") == "worker":
        ingest_jobs.wake_blocking_work()
    return outcome


def _reading_retry_delay(ingest_jobs, attempts: int) -> float:
    """Seconds before the ``attempts``-th failed attempt is tried again: the
    host's delays in turn, the last one repeating (never given up)."""

    delays = tuple(ingest_jobs.READING_RETRY_DELAYS) or (0.0,)
    return float(delays[min(max(attempts, 1), len(delays)) - 1])


def _note_reading_failure(ingest_jobs, source_id: str, revision: int, attempts: int, *,
                          now: datetime | None = None) -> None:
    """Best effort: count a failed attempt, set its retry time and bring the
    sweep's next pass forward. If even that write fails, the request stays
    due and the sweep's next pass acts on it."""

    from datetime import timedelta

    moment = now or ingest_jobs.reading_now()
    retry_at = utc_now_iso(FrozenClock(moment + timedelta(seconds=_reading_retry_delay(ingest_jobs, attempts))))
    try:
        ingest_jobs.repository.fail_reading_request(source_id, revision, attempts=attempts, retry_at=retry_at)
    except Exception:  # noqa: BLE001 - the request itself is durable already
        import logging

        logging.getLogger(__name__).warning("could not record a failed reading request", exc_info=True)
    ingest_jobs.wake_reading_retries()


def books_of_batch(repo, batch_id: str) -> set[str]:
    """The books whose automatic-build work a batch holds: an Add's or a
    build's planner, or a planner's build batch."""

    books: set[str] = set()
    jobs = repo.ingest_jobs_for_batch(batch_id)
    imported = {
        str(source_id)
        for job in jobs if job["job_type"] == "import"
        for source_id in [(job.get("result") or {}).get("source_id") or (job.get("payload") or {}).get("source_id")]
        if source_id
    }
    for job in jobs:
        if job["job_type"] == AUTO_STUDY_MAP_JOB:
            source_id = _job_source_id(job)
            if source_id:
                books.add(str(source_id))
            else:
                books.update(imported)  # an Add's planner, before it knew its book
        auto = (job.get("payload") or {}).get("auto_build")
        if isinstance(auto, Mapping) and auto.get("source_id"):
            books.add(str(auto["source_id"]))
    if batch_id.startswith(AUTO_BUILD_BATCH_PREFIX):
        planner = repo.get_ingest_job(batch_id[len(AUTO_BUILD_BATCH_PREFIX):])
        source_id = _job_source_id(planner) if planner else None
        if source_id:
            books.add(str(source_id))
    return books


def settle_reading_for_cancelled_batch(repo, batch_id: str) -> list[str]:
    """A cancel answers the reading request of every book whose work the
    batch held (reading-hardening, part 1): each is settled at the revision
    it has now, so nothing re-plans the cancelled work behind the learner's
    back. A request recorded after this (the learner reads on into a new
    section) is a new revision and is acted on as usual. Returns the books
    settled."""

    settled: list[str] = []
    for source_id in sorted(books_of_batch(repo, batch_id)):
        request = repo.pending_reading_request(source_id)
        if request is not None and repo.settle_reading_request(source_id, request["revision"]):
            settled.append(source_id)
    return settled


def _extraction_source(repo, extraction_id: str) -> str | None:
    run = repo.get_extraction_run(extraction_id)
    revision = repo.get_source_revision(run["revision_id"]) if run else None
    source_id = (revision or {}).get("source_id")
    return str(source_id) if source_id else None


def advance_reading_build(ingest_jobs, extraction_id: str, section_id: str) -> dict[str, Any] | None:
    """The Reader reached ``section_id``: keep one chapter ahead (Q6).

    Only for sources added through Add whose questions were built and not
    undone. The position becomes the book's reading request (the newest wins)
    and is acted on now; while a build for the book is running it waits for
    that work to finish (review F7). Raises when acting fails; the request is
    kept and retried (see :func:`act_on_reading_request`)."""

    repo = ingest_jobs.repository
    source_id = _extraction_source(repo, extraction_id)
    if not source_id:
        return None
    repo.record_reading_request(source_id, extraction_id, section_id)
    return act_on_reading_request(ingest_jobs, source_id)


def keep_ahead_for_reader(ingest_jobs, extraction_id: str, section_id: str) -> dict[str, Any] | None:
    """The Reader's progress RPC asks to keep one chapter ahead. Never raises.

    ``reader.mark_section_progress`` recorded ``section_id`` as the book's
    reading request in the same transaction as the progress itself, so a
    saved report never loses its ask. This acts on that request now. A failure
    is kept (finishing pass, F8): the request is marked failed, the reading
    sweep retries it off the RPC path (reading-hardening), the next start asks
    again, and until it settles the Reader's next report asks again instead of
    being coalesced."""

    try:
        source_id = _extraction_source(ingest_jobs.repository, extraction_id)
        if not source_id:
            return None
        return act_on_reading_request(ingest_jobs, source_id)
    except Exception:  # noqa: BLE001 - planning never fails the Reader
        import logging

        logging.getLogger(__name__).warning(
            "failed to keep questions a chapter ahead of %s; retrying", section_id, exc_info=True
        )
        try:
            ingest_jobs.wake_reading_retries()
        except Exception:  # noqa: BLE001
            pass
        return None


def _record_undo_judgment(repo, source_id: str, proposal_id: str, item_ids: Sequence[str],
                          generation: int, *, clock: Clock | None = None) -> str | None:
    """The learner's Undo is an owner verdict on automatically applied content
    (review F12): one ``judgment_ledger`` row per proposal, idempotent."""

    import json
    import sqlite3
    import uuid

    from learnloop.db.stores.judgments import append_judgment
    from learnloop.ai.execution import content_key

    items = sorted(str(item_id) for item_id in item_ids)
    input_hash = content_key({"proposal_id": proposal_id, "item_ids": items, "source_id": source_id})
    judgment_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"learnloop:auto_apply_undo:{input_hash}"))
    try:
        with repo.connection() as connection:
            if connection.execute("SELECT 1 FROM judgment_ledger WHERE id = ?", (judgment_id,)).fetchone():
                return judgment_id
            append_judgment(
                connection, id=judgment_id, task=UNDO_JUDGMENT_TASK,
                left_kind="proposal", left_id=proposal_id,
                right_kind="source", right_id=source_id,
                judge="owner", input_hash=input_hash, verdict="rejected",
                rationale=json.dumps({"action": "undo_questions", "source_id": source_id,
                                      "proposal_id": proposal_id, "item_ids": items,
                                      "generation": generation}, sort_keys=True),
                created_at=utc_now_iso(clock),
            )
            connection.commit()
    except sqlite3.Error:
        import logging

        logging.getLogger(__name__).warning("could not record the undo verdict", exc_info=True)
        return None
    return judgment_id


def undo_source_questions(ingest_jobs, source_id: str, *, clock: Clock | None = None) -> int:
    """Take a book's automatic questions back out (one-tap undo, Q3).

    First a new generation is recorded (review F5): a build already running
    can no longer apply, queued work for the book is cancelled, and reading
    stops growing the book's questions until the learner builds them again.
    Then every applied proposal of the book is reverted, and the verdict is
    recorded in ``judgment_ledger`` (review F12). Of an append's proposal, what
    the append applied by itself is removed when nothing uses it and no learner
    evidence names it (``undo_removal``; the card names what is kept and why);
    the rest is reverted as before. A bootstrap's is reverted as before.

    Refused (:class:`OutstandingApplyIntentError`) before any of that while an
    earlier apply is pending or conflicted: the revert would be refused after
    the generation had moved and the builds were cancelled."""

    from learnloop.content.proposals.patches import refuse_while_an_apply_is_outstanding
    from learnloop.content.proposals.proposals import reject_items
    from learnloop.vault_lock import vault_mutation_lock

    repo = ingest_jobs.repository
    # One hold from the check to the last revert: an apply commits its intent under
    # this lock, so none can land after the check and leave the undo refused
    # after it moved the generation and cancelled builds.
    with vault_mutation_lock(Path(ingest_jobs.vault_root), purpose="source_undo_questions"):
        refuse_while_an_apply_is_outstanding(repo, action="undo")
        generation = repo.advance_source_auto_build_generation(source_id, clock=clock)
        for job in auto_jobs(repo, source_id):
            if _active(job):
                planner_batch = repo.get_ingest_batch(job["batch_id"]) or {}
                if planner_batch.get("workflow_type") == AUTO_BUILD_WORKFLOW:
                    ingest_jobs.cancel_batch(job["batch_id"])
                else:
                    # The planner only: an Add's batch also holds the book's import.
                    repo.set_ingest_job_cancel_requested(job["id"])
            outcome = planner_outcome(repo, job)
            batch_id = (outcome or {}).get("build_batch_id")
            if batch_id and _active(repo.get_ingest_batch(batch_id)):
                # Waiting jobs are cancelled now; a running one stops at its next
                # checkpoint and, either way, can no longer apply (generation).
                ingest_jobs.cancel_batch(batch_id)
        builds = []
        for job in auto_jobs(repo, source_id):
            outcome = planner_outcome(repo, job)
            if not outcome or outcome.get("outcome") != "building":
                continue
            state = _build_state(repo, outcome, generation=-1)
            if state["proposal_id"]:
                builds.append(state)
        revertable = {state["proposal_id"]: [
            item for item in repo.proposal_items(state["proposal_id"])
            if _revertable(item) and item.get("decision") in {"accepted", "pending"}
        ] for state in builds}
        rejected_pending = {item["id"] for items in revertable.values() for item in items
                            if item.get("decision") == "pending"}
        reverted = 0
        for state in builds:
            proposal_id = state["proposal_id"]
            removed: list[str] = []
            if state["append"]:
                # What the append applied by itself and nothing uses goes; the rest is reverted as before.
                removed = _remove_unused_auto_applied(ingest_jobs, source_id, proposal_id, rejected_pending, clock)
            item_ids = [item["id"] for item in revertable[proposal_id] if item["id"] not in set(removed)]
            if item_ids:
                reverted += reject_items(ingest_jobs.vault_root, proposal_id, item_ids)
            reverted += len(removed)
            if item_ids or removed:
                _record_undo_judgment(repo, source_id, proposal_id, [*item_ids, *removed], generation, clock=clock)
        return reverted


#: What a kept item is called on the card.
_KEPT_NOUNS = {"concept": "idea", "facet": "skill", "learning_object": "topic", "practice_item": "question",
               "concept_edge": "link between ideas", "task_blueprint": "question recipe"}


def _undo_kept_details(repo, vault, source_id: str) -> str | None:
    """What the book's Undo kept and why, in one sentence for the card's details (``None`` when it kept nothing).
    A question or recipe kept only because its topic is kept is not named apart from the topic."""

    from learnloop.content.pipeline.undo_removal import KEPT_WORDS, kept_after_undo, kept_title

    proposals = []
    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if outcome and outcome.get("outcome") == "building":
            proposal_id = _build_state(repo, outcome, generation=-1)["proposal_id"]
            if proposal_id:
                proposals.append(proposal_id)
    named = [entry for entry in kept_after_undo(repo, proposals)
             if not (entry["entity_type"] in {"practice_item", "task_blueprint"} and entry["reason"] == "topic_kept")]
    if not named:
        return None
    parts = [f"the {_KEPT_NOUNS.get(entry['entity_type'], 'item')} “{kept_title(vault, entry)}” "
             f"({KEPT_WORDS.get(entry['reason'], entry['reason'])})" for entry in named]
    return "Kept: " + "; ".join(parts) + "."


def _remove_unused_auto_applied(ingest_jobs, source_id: str, proposal_id: str, rejected_pending: set[str],
                                clock: Clock | None) -> list[str]:
    """Delete what an append applied by itself that holds no learner evidence and nothing else uses
    (``undo_removal``), record what it removed and kept, and return the removed items' ids. The caller holds
    the vault mutation lock."""

    from learnloop.content.pipeline.undo_removal import (
        INGEST_UNDO_REMOVAL,
        execute_removal,
        kept_after_undo,
        plan_removal,
        removal_record,
    )
    from learnloop.content.synthesis.source_set_synthesis import _write_record
    from learnloop.vault.loader import load_vault

    repo, root = ingest_jobs.repository, Path(ingest_jobs.vault_root)
    removal = plan_removal(load_vault(root), repo, proposal_id, rejected_by_undo=rejected_pending)
    if not removal.removed and (not removal.kept or kept_after_undo(repo, [proposal_id])):
        return []  # nothing to remove, and an earlier Undo already recorded what it keeps
    execute_removal(root, repo, removal, clock=clock)
    _write_record(repo, INGEST_UNDO_REMOVAL, lambda: removal_record(removal, source_id=source_id))
    return removal.removed_item_ids


def _import_waiting_for_upload_ok(repo, source_id: str) -> dict[str, Any] | None:
    """The book's latest import, when it waits for an upload OK and its Add
    was not stopped."""

    imports = import_jobs(repo, source_id)
    latest = imports[0] if imports else None
    if latest is None or latest["status"] != "failed":
        return None
    if (latest.get("error") or {}).get("code") != "needs_upload_ok":
        return None
    if (repo.get_ingest_batch(latest["batch_id"]) or {}).get("cancel_requested"):
        return None
    return latest


# ---------------------------------------------------------------------------
# The book card's one status line (§6.3, §6.7)
# ---------------------------------------------------------------------------


def _line(text: str, tone: str = "quiet", action: tuple[str, str] | None = None,
          details: str | None = None) -> dict[str, Any]:
    return {
        "text": text,
        "tone": tone,
        "action": {"kind": action[0], "label": action[1]} if action else None,
        "details": details,
    }


_SCAN_DETAILS = (
    "Reading the words of a scan needs text recognition, which isn't set up. "
    + TEXT_RECOGNITION_HOW_TO
    + " The pages still show in the Reader meanwhile."
)


def _scan_unreadable(text: str) -> dict[str, Any]:
    return _line(text, "quiet", ("open_settings", "Set it up"), _SCAN_DETAILS)


def _is_scan_failure(lowered: str) -> bool:
    """An import that found no text layer at all: a scanned PDF."""

    return "no extractable text" in lowered or "likely scanned" in lowered


def _import_failure_line(job: Mapping[str, Any], category: str | None, *, config=None) -> dict[str, Any]:
    error = job.get("error") or {}
    message = str(error.get("message") or "")
    code = str(error.get("code") or "")
    flow = str((error.get("details") or {}).get("flow") or "")
    lowered = f"{code} {message}".lower()
    retry = ("retry", "Try again")
    if code == "needs_upload_ok":
        if flow == "audio_transcription" or category == "audio":
            return _line("Transcribing this recording sends it to an online service", "quiet",
                         ("allow_upload", "OK"), message or None)
        if flow == "glm_ocr_upload":
            # Pages and the estimated cost where the OK is asked, as the
            # Ingest screen shows them (re-read safety item 5).
            return _line(f"Reading this document{glm_estimate_phrase(error.get('details') or {})} sends the whole "
                         "file to z.ai (GLM-OCR)", "quiet", ("allow_upload", "OK"), message or None)
        return _line("Reading this PDF sends the whole file to your AI", "quiet",
                     ("allow_upload", "OK"), message or None)
    if code == "original_changed":
        return _line("Its original file changed or is missing, so it can't be read again", "problem", None,
                     message or None)
    if code == "kept_local":
        # Refused under the retired "Keep this book on this computer" (owner,
        # 2026-10-13): nothing refuses it now, so trying again reads it.
        return _line(f"This {kind_noun(category)} isn't ready yet", "quiet", ("retry", "Get it ready"))
    if code == "pdf_extractor_unavailable":
        return _line("Text recognition isn't set up", "problem", ("open_settings", "Set it up"), message or None)
    if category == "youtube" and ("caption" in lowered or "transcript" in lowered):
        return _line("This video has no captions", "problem", retry, message or None)
    if _is_scan_failure(lowered):
        # A scan reads the same way on every try (usability round 1, U7): the
        # one action that can help, or one plain line when nothing can.
        if text_recognition_available(config=config):
            return _line("This PDF is a scan", "quiet", ("text_recognition", "Read it with text recognition"),
                         message or None)
        # The extractor's own words ("install marker-pdf for OCR support") are
        # not for the learner: the details say how to get it (usability round 2),
        # and Settings, where the z.ai key goes, is one tap away.
        return _scan_unreadable("This PDF is a scan — LearnLoop can show its pages but can't read them yet")
    if category in {"web", "arxiv", "youtube"} or any(
        marker in lowered for marker in ("http", "fetch", "connection", "timed out", "timeout", "network", "unreachable")
    ):
        return _line("Couldn't reach the page", "problem", retry, message or None)
    if category == "pdf":
        return _line("Couldn't read this PDF", "problem", retry, message or None)
    return _line(f"Couldn't get this {kind_noun(category)} ready", "problem", retry, message or None)


# A build that stopped: the job's own message is an internal sentence (UX-1:
# "inventory output exceeded its configured token budget" reached the card's
# details). It stays with the job, which Imports & builds shows on demand.
BUILD_STOPPED_DETAILS = (
    "LearnLoop stopped before these questions were written. Retry tries again; "
    "“See how it was added and built” shows what went wrong."
)


NO_TOPICS_DETAILS = (
    "LearnLoop read it but came back without a topic to write questions from. "
    "Try again asks once more; your reading and the sections you finished are kept, and they get their "
    "questions once topics are found."
)


_RESTORE_READING_DETAILS = (
    "Reading it again read a file that has changed since (or is missing), so the book showed no reading. "
    "The reading you had is still here: this opens it again."
)


def glm_estimate_phrase(details: Mapping[str, Any]) -> str:
    """" (404 pages, about $0.04)" from a z.ai OK's estimate, or "" without one."""

    from learnloop.content.pipeline.reread import cost_phrase

    pages = details.get("pages")
    if not isinstance(pages, int) or pages <= 0:
        return ""
    usd = details.get("estimated_usd")
    cost = cost_phrase(float(usd)) if isinstance(usd, (int, float)) else None
    noun = "page" if pages == 1 else "pages"
    return f" ({pages} {noun}, {cost})" if cost else f" ({pages} {noun})"


def _reread_refused(repo, source_id: str) -> dict[str, Any] | None:
    """A book that has a reading whose latest import (a re-read) refused
    because its original file changed: one plain line, no action that
    cannot help (re-read safety E1)."""

    imports = import_jobs(repo, source_id)
    latest = imports[0] if imports else None
    if latest is None or latest["status"] != "failed":
        return None
    error = latest.get("error") or {}
    if error.get("code") != "original_changed":
        return None
    return _line("Couldn't read it again: its original file changed or is missing", "quiet", None,
                 str(error.get("message") or "") or None)


def text_recognition_available(*, config=None) -> bool:
    """Whether an extractor that really recognises text can run (review F9):
    GLM-OCR (hosted with a z.ai key, or a self-hosted server), local Marker,
    or the hosted Marker runtime the owner configured."""

    import os

    from learnloop.ingest.extractors import datalab_api_key, marker_available
    from learnloop.ingest.extractors.glm_ocr import selected_backend

    if config is not None and selected_backend(config.ingest.pdf.glm_ocr.model_dump()):
        return True
    if marker_available():
        return True
    return os.environ.get("LEARNLOOP_MARKER_PROVIDER", "").strip().lower() == "datalab" and bool(datalab_api_key())


_GLM_FAILED_DETAILS = (
    "Text recognition (GLM-OCR) couldn't be reached or couldn't read it, so it was read on this computer instead."
)
_GLM_NEEDS_OK_DETAILS = (
    "It was read on this computer. Reading it with text recognition sends the whole file to z.ai, "
    "which asks your OK first."
)


def _health_line(repo, source_id: str, *, config=None, vault_root=None) -> dict[str, Any] | None:
    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return None
    run = repo.get_extraction_run(resolved[1]) or {}
    health = run.get("health") or {}
    flags = set(health.get("flags") or [])
    scanned = any(
        "image_only_page" in (page.get("flags") or []) for page in health.get("pages") or [] if isinstance(page, Mapping)
    )
    if scanned:
        if text_recognition_available(config=config):
            return _line("Some pages look scanned", "quiet", ("text_recognition", "Read them with text recognition"))
        # Say so, no dead end (usability round 1, U7): Settings takes the key.
        return _scan_unreadable("Some pages look scanned — their words can't be read here yet")
    glm_failed = sorted(flag for flag in flags if flag.startswith("glm_ocr_failed_"))
    if glm_failed:
        # GLM-OCR failed at run time (offline, the service busy) and a plainer
        # local reading stands in: one action reads it again.
        action = (
            ("text_recognition", "Read it again")
            if text_recognition_available(config=config)
            else None
        )
        # Plain details, never the health flag (third review F14).
        return _line("Text recognition didn't work this time, so this is a plainer reading", "quiet",
                     action, _GLM_FAILED_DETAILS)
    if "glm_ocr_needs_upload_ok" in flags and text_recognition_available(config=config):
        # Imported where no OK could be asked (the Ingest screen, `learnloop
        # import`), so read locally: reading it again asks the OK here.
        return _line("This is a plainer reading — text recognition can read it better", "quiet",
                     ("text_recognition", "Read it with text recognition"), _GLM_NEEDS_OK_DETAILS)
    if "marker_failed_pypdf_fallback" in flags:
        return _line("Maths may look rough in the text view", "quiet", ("open_settings", "Fix it"),
                     "marker_failed_pypdf_fallback")
    if vault_root is not None and run.get("extractor") == "html":
        # A web page read before its equations were kept, whose saved copy has
        # some its reading left out: offered, never read again on its own.
        from learnloop.content.pipeline import reread

        missing = reread.missing_equations(vault_root, repo, source_id)
        if missing:
            return _line(reread.web_reread_line(missing), "quiet", (reread.WEB_REREAD_ACTION, reread.WEB_REREAD_LABEL),
                         reread.WEB_REREAD_DETAILS)
    return None


def _scope_size(outcome: Mapping[str, Any]) -> int:
    """How many sections a build covers (its units, else its chapters)."""

    return len(outcome.get("unit_ids") or outcome.get("chapter_ids") or outcome.get("chapters") or [])


def build_minutes_phrase(repo, *, section_count: int, sample: int = 5) -> str | None:
    """How long questions for ``section_count`` sections take, from this
    library's own finished automatic builds ("in about 4 min", "in under a
    minute"), or ``None`` when it has none to go on (usability round 2: "in
    about 13 min" was a made-up formula for a build that took seconds)."""

    minutes = build_minutes(repo, section_count=section_count, sample=sample)
    if minutes is None:
        return None
    if minutes < 1:
        return "in under a minute"
    return f"in about {round(minutes)} min"


def build_minutes(repo, *, section_count: int, sample: int = 5) -> float | None:
    """The minutes a build of ``section_count`` sections takes in this library:
    the median, over its last ``sample`` finished automatic builds, of each
    build's time from its start to its end per section in its scope, times
    ``section_count``. ``None`` before the library has finished one.

    The rate is per section in a build's scope, not per chapter: chapters
    differ in size (a paper's ten short sections took 48 s where two
    textbook chapters of ten sections each took about 20 s apiece)."""

    measured = build_minutes_measured(repo, section_count=section_count, sample=sample)
    return measured[0] if measured is not None else None


def build_minutes_measured(repo, *, section_count: int, sample: int = 5) -> tuple[float, int] | None:
    """:func:`build_minutes`, with how many finished builds it rests on."""

    from datetime import datetime

    per_section: list[float] = []
    # Planning jobs, newest first: each names the build it queued and its scope.
    for job in repo.ingest_jobs_by_types((AUTO_STUDY_MAP_JOB,), limit=sample * 4):
        if len(per_section) >= sample:
            break
        if job.get("status") != "completed":
            continue
        outcome = planner_outcome(repo, job) or {}
        build_id = outcome.get("build_batch_id")
        build = repo.get_ingest_batch(str(build_id)) if build_id else None
        if not build or build.get("status") != "completed" or not build.get("started_at") or not build.get("finished_at"):
            continue
        try:
            seconds = (datetime.fromisoformat(str(build["finished_at"]).replace("Z", "+00:00"))
                       - datetime.fromisoformat(str(build["started_at"]).replace("Z", "+00:00"))).total_seconds()
        except ValueError:
            continue
        per_section.append(max(0.0, seconds) / max(1, _scope_size(outcome)))
    if not per_section:
        return None
    ordered = sorted(per_section)
    middle = ordered[len(ordered) // 2]
    return middle * max(1, section_count) / 60.0, len(per_section)


_BUILD_STEP_JOBS = frozenset({"inventory", "bootstrap_synthesis", "append_synthesis"})


def build_progress(jobs: Iterable[Mapping[str, Any]]) -> dict[str, int] | None:
    """How far a build is, in its own steps: each model window of its
    inventory and each pass of its synthesis, ``{"done": d, "total": t}``.

    A step counts as done only once its answer is kept: the inventory reports
    the windows it finished; the synthesis reports the pass it is working on,
    so its last pass is done only when the job is (span checks, structuring and
    the gates follow the last pass). A job not started yet counts one step,
    since its windows or passes are known only once it starts: for a first
    document (one window, one pass) the total is exact from the start; for a
    larger book it can grow when the synthesis starts. ``None`` with no step,
    or once a step stopped (nothing is under way to measure)."""

    done = total = 0
    for job in jobs:
        if job.get("job_type") not in _BUILD_STEP_JOBS:
            continue
        status = str(job.get("status") or "")
        reported = job.get("total_windows")
        steps = int(reported) if isinstance(reported, int) and reported >= 0 else 1
        current = job.get("current_window")
        current = int(current) if isinstance(current, int) else 0
        if status == "completed":
            done += steps
        elif status == "running":
            finished = current if job.get("job_type") == "inventory" else current - 1
            done += max(0, min(steps, finished))
        elif status != "queued":
            return None
        total += steps
    return {"done": done, "total": total} if total > 0 else None


def _settled_chapter_builds(repo, source_id: str) -> dict[str, str]:
    """Each chapter whose automatic build has settled, with that build's end:
    finished, nothing of it waiting for a look, not taken back out. The
    newest such build's end where several covered a chapter."""

    generation = current_generation(repo, source_id)
    settled: dict[str, str] = {}
    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if not outcome or outcome.get("outcome") != "building":
            continue
        state = _build_state(repo, outcome, generation=generation)
        if state["undone"] or state["status"] != "completed" or state["pending"]:
            continue
        ended = str((state["batch"] or {}).get("finished_at") or "")
        for chapter_id in outcome.get("chapter_ids") or []:
            settled[str(chapter_id)] = max(settled.get(str(chapter_id), ""), ended)
    return settled


def section_topics_settled(repo, extraction_id: str, section_id: str) -> tuple[bool, str | None]:
    """Whether the topics a finished section's questions are written from are
    in: the build of the section's chapter has settled (finished, nothing
    waiting for a look, not taken back out). With that build's end, or None
    for a book built another way (the Ingest screen), which keeps no build time.

    A front-matter section is in no build's scope of its own: its topics are
    whatever the book's builds wrote, so it is settled once any build is."""

    source_id = _extraction_source(repo, extraction_id)
    if source_id is None:
        return False, None
    if not auto_jobs(repo, source_id):
        return _study_map_questions(repo, source_id) == "applied", None
    settled = _settled_chapter_builds(repo, source_id)
    chapter = next((chapter for chapter in outline_chapters(_unit_tree(repo, extraction_id))
                    if section_id in chapter.unit_ids), None)
    if chapter is None or _is_front_matter(chapter):
        return bool(settled), max(settled.values()) if settled else None
    ended = settled.get(chapter.unit_id)
    return ended is not None, ended


#: Where a book's questions come from, as every screen that says it words it (the apps' ``QUESTIONS_FROM_READING``):
#: the parts the learner read. "As you finish sections" was true before a part read could give questions, and the
#: walks found the two rules side by side.
READING_RULE = "Questions are written from the parts you read."


def reading_rule_for(phrase: str) -> str:
    """The rule, for the chapters a card names (``Ch. 1–2``, ``this article``)."""

    return f"Questions for {phrase} are written from the parts you read"


def _awaiting_ok(item: Mapping[str, Any]) -> bool:
    """A held question an OK would apply: a new question, not refused by validation (a warning is valid), not
    blocked on a prerequisite that was turned down. Acceptance refuses the others."""

    return (item.get("operation") == "create" and item.get("validation_status") != "invalid"
            and item.get("dependency_status") != "blocked")


def _note_part_read_states(fact: dict[str, Any], states: Iterable[tuple[str, str, Any]]) -> None:
    """What the reading of unfinished sections can say, added to the questions fact: read before the build, a
    qualifying topic not claimed yet, or read some with no topic whose every passage was seen (and, for the first
    such section that can say it, the place reading on must reach)."""

    for state, label, read_to in states:
        if state == part_read_rule.BEFORE_BUILD:
            fact.setdefault("before_build", []).append(label)
        elif state == part_read_rule.OWED:
            fact.setdefault("owed", []).append(label)
        elif state == part_read_rule.READ_FURTHER and label not in fact.get("part_read", []):
            fact.setdefault("read_further", []).append(label)
            if read_to is not None and "read_to" not in fact:
                fact["read_to"] = {"section": label, "heading": read_to.heading, "words": read_to.words,
                                   "section_end": read_to.section_end}


def _count_topics(fact: dict[str, Any], job: Mapping[str, Any], parts: Sequence[Mapping[str, Any]], active: bool) -> None:
    """One writing job's topics into the fact. ``progress`` (while it writes): its topics done of its topics, added up
    over the jobs writing now, so it starts again at 0 with each wave. ``topics``: the book's own count over every one
    of its writing jobs, finished ones included, so it runs on across waves: ``written``, topics whose questions were
    written (held for a look or not; a topic that failed is neither), and ``writing``, those of the jobs writing now
    still to write. A job that records no parts counts its reported progress."""

    total = job.get("total_windows")
    if total is None:
        total = len((job.get("payload") or {}).get("learning_object_ids") or [])
    reported = min(total, max(0, job.get("current_window") or 0))
    if active and total:
        progress = fact.setdefault("progress", {"done": 0, "total": 0})
        progress["total"] += total
        progress["done"] += reported
    written = sum(1 for part in parts if part.get("patch_id") and not part.get("error")) if parts else reported
    failed = sum(1 for part in parts if part.get("error"))
    topics = fact.setdefault("topics", {"written": 0, "writing": 0})
    topics["written"] += written
    if active:
        topics["writing"] += max(0, total - written - failed)


def reading_questions(repo, vault, source_id: str, *, clock: Clock | None = None) -> dict[str, Any] | None:
    """The questions written from what the learner finished reading of this
    book: the only questions an as-you-read book gets. Its build writes topics
    and question plans; a section's questions are written when the learner
    finishes it (``reader.mark_section_progress`` with ``completed``).

    ``count`` and ``item_ids``: the questions applied from those sections and
    still in the vault, not retired; ``sections``: the finished sections they
    came from; ``writing``: finished sections whose questions are being
    written; ``waiting``: finished sections whose questions are written once
    the book's build of their chapter has settled; ``none_needed``: finished
    sections with nothing to write (no topic citing them needed questions),
    so a screen never asks for them to be finished; ``failed``: finished
    sections whose writing stopped, with the batch to resume; ``to_look_at``:
    written questions waiting for a look; ``section_count``: how many sections
    the reading has (one: the whole source); ``later_item_ids``, present only
    when there are some: those of ``item_ids`` that cannot be asked now, an
    answered one not due again yet or one kept for a later check on your own
    (an open cold follow-up's chosen question before its day). ``None`` when
    the book has no reading.

    A section's work is the job its stamp names (a section job), or, stamped
    ``topic_managed``, the jobs its own topic claims name: the same facts, one
    job or several. A section whose every topic was claimed through another is
    ``none_needed`` (that section reports them). Claims made on an earlier
    reading of the book follow the current reading's sections.

    The part read (``reader.part_read``): a section the learner has not
    finished whose topics got their first sets from the passages they saw is
    counted like a finished one (its questions in ``count``, ``sections``,
    ``writing``, ``failed``, ``to_look_at``) and named in ``part_read``. Of the
    unfinished sections with seen passages, present only when there are some:
    ``before_build``, those whose chapter's topics are not in yet;
    ``owed``, those with a topic that qualifies and is not claimed yet (the
    desktop claims it on its next read; the phone leaves it to the desktop);
    ``read_further``, those with no claim of their own whose topics need
    questions and none has every cited passage seen; ``read_to``, for the
    first of those that can say it, where reading on must reach for its
    nearest topic (``reader.part_read.place_to_read``): ``section`` (its
    label), ``heading``, ``words``, ``section_end``.

    ``awaiting_ok``, present only when some: of ``to_look_at``, the questions
    an OK would apply (:func:`_awaiting_ok`). ``topics``, present only while
    some are being written: the book's topics written so far and still being
    written, across every wave of its writing (:func:`_count_topics`)."""

    from learnloop.content.pipeline import wait_detail
    from learnloop.content.pipeline.runner import effective_ingest_job_status
    from learnloop.db.stores.reader import (
        SECTION_DEFERRED_TO_PRIMARY as DEFERRED_TO_PRIMARY,
        SECTION_ENQUEUING as ENQUEUING,
        SECTION_NONE_NEEDED as NONE_NEEDED,
        SECTION_NONE_NEEDED_BEFORE as NONE_NEEDED_BEFORE,
        SECTION_TOPIC_MANAGED as TOPIC_MANAGED,
        SECTION_WAITING_FOR_BUILD as WAITING_FOR_BUILD,
    )
    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return None
    extraction_id = resolved[1]
    with repo.connection() as connection:
        units = connection.execute(
            "SELECT unit_id, label FROM source_document_units WHERE extraction_id = ? ORDER BY ordinal",
            (extraction_id,),
        ).fetchall()
    order = {str(row["unit_id"]): index for index, row in enumerate(units)}
    labels = {str(row["unit_id"]): str(row["label"] or "").strip() for row in units}
    live = getattr(vault, "practice_items", None) or {}
    fact: dict[str, Any] = {"count": 0, "item_ids": [], "sections": [], "writing": [], "waiting": [],
                            "failed": [], "to_look_at": 0, "section_count": len(units), "none_needed": []}
    def add_job(label: str, job: Mapping[str, Any], resume_id: str) -> tuple[int, bool]:
        """One writing job's questions, progress and stops into the fact: (questions it applied, whether active)."""

        parts = (job.get("payload") or {}).get("question_parts") or []
        active = _active(job)
        if active and "writing_detail" not in fact:
            # The first section being written, in recorded facts (its topic, requests and output), for a wait that
            # shows more than one line. Additive: nothing else here reads it.
            fact["writing_detail"] = wait_detail.writing_detail(
                repo, vault, job, measured=wait_detail.topic_minutes(repo), now=(clock or SystemClock()).now())
        elif active and (fact["writing_detail"].get("topic") or {}).get("index") is not None:
            # Another job writes too: its topic's place among this job's topics is not its place among all the
            # topics the screen counts ("0 of 4 topics done" adds the jobs up), so only its name is kept.
            fact["writing_detail"]["topic"] = {**fact["writing_detail"]["topic"], "index": None, "total": None}
        _count_topics(fact, job, parts, active)
        failed_topics = [str(part["topic_id"]) for part in parts if part.get("error")]
        if failed_topics:
            names = [getattr(vault.learning_objects.get(topic), "title", topic) for topic in failed_topics]
            fact["failed"].append({"label": f"{label}: {', '.join(names)}", "resume_id": resume_id})
        elif effective_ingest_job_status(job) in {"failed", "blocked", "cancelled"}:
            fact["failed"].append({"label": label, "resume_id": resume_id})
        result = job.get("result") or {}
        patches = list(dict.fromkeys([part["patch_id"] for part in parts if part.get("patch_id")]
                                    + result.get("patch_ids", []) + ([result["patch_id"]] if result.get("patch_id") else [])))
        written = 0
        for item in (item for patch_id in patches for item in repo.proposal_items(patch_id)):
            if item.get("item_type") != "practice_item":
                continue
            if item.get("decision") == "pending":
                fact["to_look_at"] += 1
                if _awaiting_ok(item):
                    fact["awaiting_ok"] = fact.get("awaiting_ok", 0) + 1
                continue
            if item.get("decision") != "accepted" or not item.get("applied_change_batch_id"):
                continue
            payload = item.get("edited_payload") or item.get("payload") or {}
            item_id = str(payload.get("id") or item.get("target_entity_id") or "")
            entity = live.get(item_id)
            if entity is None or getattr(entity, "status", "active") == "retired" or item_id in fact["item_ids"]:
                continue
            fact["item_ids"].append(item_id)
            written += 1
        return written, active

    def add_section(label: str, jobs: list[tuple[str, Mapping[str, Any]]]) -> None:
        written = active = 0
        for resume_id, job in jobs:
            count, running = add_job(label, job, resume_id)
            written, active = written + count, active or running
        if active:
            fact["writing"].append(label)
        if written:
            fact["sections"].append(label)

    def topic_jobs(rows: list[dict[str, Any]]) -> list[tuple[str, Mapping[str, Any]]]:
        """The writing jobs of a section's own topic work: one per batch its claims name, in claim order."""

        batches = list(dict.fromkeys(str(row["batch_id"]) for row in rows if row.get("batch_id")))
        return [(batch_id, job) for batch_id in batches for job in repo.ingest_jobs_for_batch(batch_id)
                if job.get("job_type") == "practice_expansion"]

    progress_rows = repo.reader_section_progress_for(extraction_id)
    finished = [row for row in progress_rows if row.get("completed_at")]
    claims = repo.topic_question_work_rows(source_id=source_id, owner="topic")

    def own_claims(section_id: str) -> list[dict[str, Any]]:
        return [claim for claim in claims if claim["extraction_id"] == extraction_id and claim["section_id"] == section_id]

    for row in sorted(finished, key=lambda row: order.get(str(row["section_id"]), len(order))):
        label = labels.get(str(row["section_id"])) or ""
        stamp = row.get("generation_batch_id")
        # Topics its part read claimed before it was finished: their work is this section's, whatever its stamp
        # says of the rest (finished on the phone, or before its chapter's topics were all in).
        own = own_claims(str(row["section_id"]))
        if stamp in {NONE_NEEDED, NONE_NEEDED_BEFORE, TOPIC_MANAGED}:
            # Finished with nothing to write (a finished section still, never one to finish); or ``topic_managed``
            # (a stamp, never a batch), whose topics' claims name its work, and with no claim of its own every topic
            # citing it was claimed through another section, which reports them.
            if own:
                add_section(label, topic_jobs(own))
            else:
                fact["none_needed"].append(label)
            continue
        if not stamp:
            continue
        if stamp in {WAITING_FOR_BUILD, ENQUEUING, DEFERRED_TO_PRIMARY}:
            fact["waiting" if stamp == WAITING_FOR_BUILD else "writing"].append(label)
            if own:
                add_section(label, topic_jobs(own))
            continue
        job = next((job for job in repo.ingest_jobs_for_batch(str(stamp))
                    if job.get("job_type") == "practice_expansion"), None)
        if job is None:
            continue
        add_section(label, [(str(stamp), job)])
    # Sections the learner has read part of, unfinished: the first sets of the topics whose every cited passage they
    # saw (``reader.part_read``), and what the rest of their reading can say.
    unfinished = {str(row["section_id"]) for row in progress_rows if not row.get("completed_at")}
    part_read = [section for section in sorted(unfinished, key=lambda section: order.get(section, len(order)))
                 if own_claims(section)]
    for section_id in part_read:
        label = labels.get(section_id) or ""
        add_section(label, topic_jobs(own_claims(section_id)))
        fact.setdefault("part_read", []).append(label)
    _note_part_read_states(fact, _part_read_states(repo, vault, extraction_id, order, labels))
    # Claims made on an earlier reading of this book (a reread carries the stamp, not the claims): reported under
    # the section they were made in, after the current reading's.
    earlier: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for claim in claims:
        if claim["extraction_id"] != extraction_id:
            earlier.setdefault((str(claim["extraction_id"]), str(claim["section_id"])), []).append(claim)
    for (old_extraction, section_id), rows in earlier.items():
        with repo.connection() as connection:
            unit = connection.execute(
                "SELECT label FROM source_document_units WHERE extraction_id = ? AND unit_id = ?",
                (old_extraction, section_id),
            ).fetchone()
        add_section(str((unit["label"] if unit else "") or "").strip(), topic_jobs(rows))
    fact["writing"] = list(dict.fromkeys(fact["writing"]))
    fact["sections"] = list(dict.fromkeys(fact["sections"]))
    fact["count"] = len(fact["item_ids"])
    if not fact.get("topics", {}).get("writing"):
        fact.pop("topics", None)
    later = _not_askable_now(repo, fact["item_ids"], utc_now_iso(clock))
    if later:
        fact["later_item_ids"] = later
    return _note_all_read(fact, [str(row["unit_id"]) for row in units], finished)


def _note_all_read(fact: dict[str, Any], unit_ids: Sequence[str], finished: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """``all_read``, present only when every section of the reading is finished: nothing is left to read in it, so
    a wait for its questions does not say "Keep reading meanwhile". A section read in part is not finished."""

    done = {str(row["section_id"]) for row in finished}
    if unit_ids and all(unit_id in done for unit_id in unit_ids):
        fact["all_read"] = True
    return fact


def _part_read_states(repo, vault, extraction_id: str, order: Mapping[str, int], labels: Mapping[str, str]
                      ) -> list[tuple[str, str, Any]]:
    """``(state, label, read_to)`` of each unfinished section the learner has seen passages of, in reading order
    (``reader.part_read.assess``; remembered until what it reads changes). Nothing when the vault cannot say."""

    if not hasattr(vault, "learning_objects"):
        return []
    try:
        sections = part_read_rule.assess(vault, repo, extraction_id,
                          topics_settled=lambda section_id: section_topics_settled(repo, extraction_id, section_id))
    except Exception:  # noqa: BLE001 - Today's other facts stand without these
        import logging

        logging.getLogger(__name__).warning("could not read what the part read owes", exc_info=True)
        return []
    ordered = sorted(sections.values(), key=lambda section: order.get(section.section_id, len(order)))
    return [(section.state, labels.get(section.section_id) or "", section.read_to) for section in ordered]


def _not_askable_now(repo, item_ids: Sequence[str], now_iso: str) -> list[str]:
    """Of ``item_ids``, in their order, those Today cannot offer now. Today's list keeps both kinds (an answered
    question waits in its "later" part; the routine queue withholds only a cold retry's question, not a certification
    check's), so the count of a book's questions on it is not how many can be asked."""

    if not item_ids:
        return []
    from learnloop.serve_eligibility import COLD_FOLLOWUP_TASK_KINDS

    marks = ", ".join("?" for _ in item_ids)
    kinds = sorted(COLD_FOLLOWUP_TASK_KINDS)
    with repo.connection() as connection:
        waiting = {str(row[0]) for row in connection.execute(
            f"SELECT practice_item_id FROM practice_item_state WHERE practice_item_id IN ({marks})"
            " AND due_at IS NOT NULL AND due_at > ?",
            (*item_ids, now_iso),
        )}
        kept = {str(row[0]) for row in connection.execute(
            f"SELECT selected_item_id FROM followup_tasks WHERE selected_item_id IN ({marks})"
            f" AND kind IN ({', '.join('?' for _ in kinds)}) AND status IN ('pending', 'served') AND not_before > ?",
            (*item_ids, *kinds, now_iso),
        )}
    return [item_id for item_id in item_ids if item_id in waiting or item_id in kept]


def _waiting_turn_line(repo, import_job: Mapping[str, Any]) -> dict[str, Any] | None:
    """An import still queued while another book's work runs: the queue takes
    one job at a time, so it waits its turn (seconds of its own work behind
    minutes of another's), and "Getting this PDF ready" said nothing of why.
    The line names that book and carries its title (``waiting_behind``) for
    Today. ``None`` when the import is not queued, nothing else runs, or the
    running work's book has no title to name."""

    if import_job.get("status") != "queued":
        return None
    for job in repo.active_ingest_jobs():
        if job["status"] != "running" or job["batch_id"] == import_job["batch_id"]:
            continue
        payload = job.get("payload") or {}
        source_id = _job_source_id(job) or (payload.get("auto_build") or {}).get("source_id")
        artifact = repo.get_source_artifact(str(source_id)) if source_id else None
        if artifact is None:
            continue
        revision_id = artifact.get("current_revision_id")
        title = learner_title(artifact, repo.get_source_revision(revision_id) if revision_id else None)
        if not title:
            continue
        line = _line(f"Waiting its turn behind “{title}”", "working")
        line["waiting_behind"] = title
        return line
    return None


def _budget_used_line(details: str | None = None) -> dict[str, Any]:
    # Settings shows the limit but cannot change it, so the action says what it opens.
    return _line("Paused — today's AI budget is used", "quiet", ("open_settings", "See the limit"),
                 details or "It starts again tomorrow.")


def source_status_line(repo, vault, source_id: str | None, *, batch_id: str | None = None) -> dict[str, Any] | None:
    """The one quiet line a book card shows, or ``None`` when there is
    nothing to say. ``batch_id`` names an Add whose link is still being
    fetched (no source yet).

    The line of a built book carries ``questions`` (:func:`reading_questions`):
    what the learner's finished sections gave, so Today can offer them by name
    or say what must happen first; any other line carries it once a finished
    section gave something (questions, or questions being written, stopped or
    waiting for a look), or waits for the book's build. Additive: the line's
    words and action never depend on it."""

    line = _source_status_line(repo, vault, source_id, batch_id=batch_id)
    if line is not None and source_id is not None and "questions" not in line:
        questions = reading_questions(repo, vault, source_id)
        # The part read too: while the book is got ready, Today reads this line, and without it said "Questions come
        # as you finish sections" to a learner who had read half a section.
        if questions is not None and (questions["count"] or questions["writing"] or questions["waiting"]
                                      or questions["failed"] or questions["to_look_at"]
                                      or any(questions.get(key) for key in ("before_build", "owed", "read_further"))):
            line["questions"] = questions
    if line is not None and "without_ai" in line and (line.get("questions") or {}).get("progress") is not None:
        # On "Chapters found", the copied topic count is spoken as build steps.
        line.setdefault("progress", line["questions"]["progress"])
    return line


def _source_status_line(repo, vault, source_id: str | None, *, batch_id: str | None = None) -> dict[str, Any] | None:
    if source_id is None:
        if not batch_id:
            return None
        jobs = repo.ingest_jobs_for_batch(batch_id)
        import_job = next((job for job in jobs if job["job_type"] == "import"), None)
        if import_job is None:
            return None
        category = _category_of((import_job.get("payload") or {}).get("source"))
        if import_job["status"] in {"failed", "blocked", "cancelled"}:
            return _import_failure_line(import_job, category, config=vault.config if vault else None)
        return _waiting_turn_line(repo, import_job) or _line(f"Getting this {kind_noun(category)} ready", "working")

    artifact = repo.get_source_artifact(source_id)
    if artifact is None:
        return None
    category = artifact.get("acquisition_kind")
    noun = source_kind_noun(repo, source_id, category)
    from learnloop.content.pipeline.reread import unread_current_revision

    if unread_current_revision(repo, source_id) is not None:
        # Re-read safety E1: a revision with no reading was made current (an
        # older re-read read a changed file). One tap opens the reading the
        # learner had; nothing was lost.
        return _line(f"This {noun}'s file changed after it was read", "problem",
                     ("restore_reading", "Open the reading you had"), _RESTORE_READING_DETAILS)
    has_text = _completed_extraction(repo, source_id) is not None
    if has_text:
        from learnloop.content.pipeline import reread

        if reread.carry_owed(repo, source_id) is not None:
            # A re-read whose carry-over did not finish (Codex review F7): one
            # tap finishes it; nothing was lost.
            return _line(reread.CARRY_INCOMPLETE_LINE, "problem", ("retry", reread.CARRY_INCOMPLETE_ACTION),
                         reread.CARRY_INCOMPLETE_DETAILS)
        refused = _reread_refused(repo, source_id)
        if refused is not None:
            return refused
        if vault is not None:
            from learnloop.content.pipeline import exam_marking

            if exam_marking.held_back_reading(vault, repo, source_id) is not None:
                # Exam material marked on another reading of this book never
                # carries to this one (protection redesign), and a mark made
                # before marks named their reading places nothing (extraction
                # identity): it is held back, whole, until the owner marks it here.
                return _line(exam_marking.HELD_BACK_LINE, "problem",
                             (exam_marking.MARK_ACTION, exam_marking.MARK_LABEL),
                             exam_marking.held_back_details(vault, repo, source_id))
    if not has_text:
        imports = import_jobs(repo, source_id)
        latest_import = imports[0] if imports else None
        if latest_import is None:
            return None
        if latest_import["status"] in {"failed", "blocked", "cancelled"}:
            return _import_failure_line(latest_import, category, config=vault.config if vault else None)
        return _waiting_turn_line(repo, latest_import) or _line(f"Getting this {noun} ready", "working")

    waiting = _import_waiting_for_upload_ok(repo, source_id)
    if waiting is not None:
        # A reading asked for again (text recognition) waits for the OK its
        # upload needs; the card asks it, or that read never happens.
        return _import_failure_line(waiting, category, config=vault.config if vault else None)

    latest, outcome = latest_planner(repo, source_id)
    if latest is None:
        health = _health_line(repo, source_id, config=vault.config if vault else None,
                              vault_root=vault.root if vault else None)
        if health is not None or vault is None:
            return health
        # A book added another way (the Ingest screen) whose questions were
        # never applied: one line and the one action, never silence
        # (usability round 2: its card had no line at all). Filing it in a
        # collection builds nothing (round-2 review F6).
        if not artifact.get("reader_enabled", 1):
            return None
        built = _study_map_questions(repo, source_id)
        if built == "applied":
            return None
        if built == "pending":
            return _line(f"Questions for this {noun} need a look", "quiet", ("open_changes", "Review"))
        # The first build starts where the learner reads and keeps ahead of
        # them; details offers the whole book at once (finishing pass: "Build
        # them" built one chapter while details said "the whole book").
        return _line(f"No questions for this {noun} yet", "quiet", ("retry", "Build them as you read"))
    if outcome is None and _active(latest):
        # The text is ready; LearnLoop is choosing what to build (§6.3 states).
        return _line("Chapters found", "working")
    if outcome is None:
        # Retry plans again; it is not the learner's "Build them" (no approval).
        # Planning is never tried again on its own.
        line = _line(f"Questions for this {noun} need another try", "problem", ("retry", "Retry"),
                     BUILD_STOPPED_DETAILS)
        line["retried"] = False
        return line
    kind = outcome.get("outcome")
    phrase = chapter_phrase(outcome.get("chapters") or [], whole=bool(outcome.get("whole_source")), noun=noun)
    if kind == "skipped":
        return _health_line(repo, source_id, config=vault.config if vault else None,
                            vault_root=vault.root if vault else None)
    if kind == "waiting":
        reason = outcome.get("reason")
        if reason == "no_ai":
            return _line("Questions need an AI connection", "quiet", ("connect_ai", "Connect"), outcome.get("message"))
        if reason == "needs_consent":
            # The provider is named on the connect sheet, not on the surface
            # (glossary §9: provider names live in Settings and details).
            return _line("Questions wait for your OK", "quiet", ("connect_ai", "Review"),
                         consent_label(str(outcome.get("consent_key") or "")))
        if reason == "kept_local":
            # A plan that waited under the retired "Keep this book on this
            # computer" (owner, 2026-10-13): the learner's one tap plans again.
            return _line(f"No questions for this {noun} yet", "quiet", ("retry", "Build them as you read"))
        return None
    if kind == "paused":
        if outcome.get("cost_reason") == "budget_used":
            return _budget_used_line()
        usd = float(outcome.get("estimate_usd") or 0.0)
        return _line(f"Building questions for {phrase} would cost about ${usd:,.2f}", "quiet",
                     ("build_now", "Build them"))
    if kind != "building":
        return None
    state = _build_state(repo, outcome)
    if state["undone"]:
        return _line(f"Questions for this {noun} were taken back out", "quiet", ("build_now", "Build them again"),
                     _undo_kept_details(repo, vault, source_id))
    if _active(state["batch"]):
        return _building_line(repo, state["batch"], outcome, phrase)
    if state["batch"] is None or state["status"] in {"failed", "blocked", "cancelled"}:
        if state["error_code"] == "spend_paused":
            if state["error_details"].get("reason") == "daily_cap":
                return _budget_used_line(state["error"])
            return _line(f"Questions for {phrase} would cost more than expected", "quiet",
                         ("build_now", "Build them"), state["error"])
        from learnloop.content.synthesis.source_append import APPEND_INPUT_OVER_CEILING

        if state["error_code"] == APPEND_INPUT_OVER_CEILING:
            # Refused before anything was paid, and a retry refuses the same
            # way: no Retry; details name the setting. A larger append is split
            # into passes, so this is a single section too large on its own.
            return _line(f"Questions for {phrase} are too much to write at once", "problem", None, state["error"])
        if state["status"] == "cancelled" and not vault.config.ingest.auto_build:
            # The owner turned automatic building off while it was queued.
            return _health_line(repo, source_id, config=vault.config if vault else None,
                                vault_root=vault.root if vault else None)
        line = _line(f"Questions for {phrase} need another try", "problem", ("retry", "Retry"), BUILD_STOPPED_DETAILS)
        # Whether the build already tried a failed step once more on its own
        # (UX-13), so the screen need not offer a retry as if none was made.
        from learnloop.content.pipeline.runner import retried_on_its_own

        jobs = repo.ingest_jobs_for_batch(str(state["batch"]["id"])) if state["batch"] else []
        line["retried"] = any(retried_on_its_own(job) for job in jobs)
        return line
    if not state["applied"]:
        return _line(f"Questions for {phrase} need a look", "quiet", ("open_changes", "Review"))
    if state["pending"]:
        count = state["pending"]
        return _line(f"{count} change{'s' if count != 1 else ''} need a look", "quiet", ("open_changes", "Review"))
    health = _health_line(repo, source_id, config=vault.config if vault else None,
                          vault_root=vault.root if vault else None)
    if health is not None:
        return health
    if state["no_topics"]:
        # Said, not hidden: "are written as you finish sections" would promise questions nothing can write, and Today would send
        # the learner to finish sections that cannot give any.
        where = phrase if coverage(repo, source_id).built else f"this {noun}"
        line = _line(f"LearnLoop found no topics to practise in {where}", "problem", ("retry", "Try again"),
                     NO_TOPICS_DETAILS)
        line["no_topics"] = True
        questions = reading_questions(repo, vault, source_id)
        if questions is not None:
            line["questions"] = questions
        return line
    # A section's questions are written when the learner finishes it, so the
    # line says when they come; Undo lives in details (usability round 1, U8:
    # "Questions ready · Undo" sent learners looking for questions and
    # wondering what Undo would undo).
    built = _built_phrase(repo, source_id, outcome, noun) or phrase
    questions = reading_questions(repo, vault, source_id)
    written = (questions or {}).get("count") or 0
    line = _line(reading_rule_for(built) + (f" · {written} written so far" if written else ""), "quiet")
    # The shelf shows this instead while no AI can write them (usability round
    # 2: with no AI the card still promised questions as you read).
    line["without_ai"] = _line(f"{reading_rule_for(built)} once an AI is connected", "quiet", ("connect_ai", "Connect"))
    if questions is not None:
        line["questions"] = questions
    return line


def _building_line(repo, batch: Mapping[str, Any], outcome: Mapping[str, Any], phrase: str) -> dict[str, Any]:
    """The line of a book whose build is under way."""

    measured = build_minutes_measured(repo, section_count=_scope_size(outcome))
    minutes = measured[0] if measured is not None else None
    estimate = build_minutes_phrase(repo, section_count=_scope_size(outcome)) if minutes is not None else None
    # The build gets the book's topics ready; it writes no question to
    # practise (a section's are written when it is finished), so the card
    # says what Today says of it.
    line = (_line(f"Getting {phrase} ready for questions", "working") if estimate is None
            else _line(f"Getting {phrase} ready for questions {estimate}", "working"))
    # Facts for a screen that says how far along it is (P11). Additive: the
    # words above are unchanged and an older screen ignores them.
    progress = build_progress(repo.ingest_jobs_for_batch(str(batch["id"])))
    if progress is not None:
        line["progress"] = progress
    if minutes is not None:
        line["minutes"] = round(minutes, 1)
    # What the build is doing now, in recorded facts, for a wait that shows more than one line (additive).
    from learnloop.content.pipeline.wait_detail import build_detail

    line["build_detail"] = build_detail(repo, batch, measured=measured, now=SystemClock().now())
    return line


def _study_map_questions(repo, source_id: str) -> str | None:
    """What study-map builds that read this book left (round-2 review F6):
    ``"applied"`` when a finished build's questions were applied and are still
    in, ``"pending"`` when a finished build's questions still wait for a look,
    else ``None``. The applied proposal items are the receipt; collection
    membership and a build that failed or was turned down count for nothing."""

    extraction_ids = [
        run["id"]
        for revision in repo.source_revisions_for(source_id)
        for run in repo.extraction_runs_for_revision(revision["id"])
    ]
    if not extraction_ids:
        return None
    pending = False
    with repo.connection() as connection:
        for extraction_id in extraction_ids:
            rows = connection.execute(
                "SELECT i.decision AS decision, i.applied_change_batch_id AS applied "
                "FROM synthesis_manifests m "
                "JOIN synthesis_runs r ON r.manifest_id = m.id AND r.status = 'completed' "
                "JOIN proposed_patch_items i ON i.proposed_patch_id = r.proposal_id "
                "WHERE m.extraction_ids_json LIKE ?",
                (f'%"{extraction_id}"%',),
            ).fetchall()
            for row in rows:
                if row["decision"] == "accepted" and row["applied"]:
                    return "applied"
                pending = pending or row["decision"] == "pending"
    return "pending" if pending else None


def _built_phrase(repo, source_id: str, outcome: Mapping[str, Any], noun: str) -> str | None:
    """Every chapter the book's questions cover so far (``Ch. 1–3``), not
    only the newest build's (usability round 1)."""

    if outcome.get("whole_source"):
        return None
    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return None
    built = coverage(repo, source_id).built
    if not built:
        return None
    labels = [chapter.label for chapter in outline_chapters(_unit_tree(repo, resolved[1])) if chapter.unit_id in built]
    return chapter_phrase(labels, noun=noun) if labels else None


def _unit_tree(repo, extraction_id: str) -> Any:
    """Just the extraction's units (id, parent, label), enough for
    ``outline_chapters``' chapter list and labels: the card's line is read on
    every library poll and keeping a chapter ahead on every reading-progress
    report, and the full outline loads the book's text once per unit
    (usability round 2: 6-8 s per read for a 630-page book; review F1)."""

    from types import SimpleNamespace

    with repo.connection() as connection:
        rows = connection.execute(
            "SELECT unit_id, parent_unit_id, label FROM source_document_units WHERE extraction_id = ? ORDER BY ordinal",
            (extraction_id,),
        ).fetchall()
    return SimpleNamespace(units=[
        SimpleNamespace(unit_id=row["unit_id"], parent_unit_id=row["parent_unit_id"], label=row["label"], approx_tokens=0)
        for row in rows
    ])


def _category_of(source: Any) -> str | None:
    try:
        return resolve_source(str(source or "")).category
    except UnsupportedSourceError:
        return None


def pending_adds(repo, *, limit: int = 30) -> list[dict[str, Any]]:
    """Adds whose link is still being fetched (no library card yet): every
    unfinished Add, not a window over the queue (review F10)."""

    entries: list[dict[str, Any]] = []
    for batch in repo.ingest_batches_by_workflow(ADD_SOURCE_WORKFLOW, exclude_statuses=("completed", "cancelled")):
        if batch.get("cancel_requested"):
            continue
        jobs = repo.ingest_jobs_for_batch(batch["id"])
        import_job = next((job for job in jobs if job["job_type"] == "import"), None)
        if import_job is None or _job_source_id(import_job) or import_job["status"] == "cancelled":
            continue
        source = str((import_job.get("payload") or {}).get("source") or "")
        category = _category_of(source)
        entries.append({
            "batch_id": batch["id"],
            "source": source,
            "kind": category,
            "kind_noun": kind_noun(category),
            "title": pending_title(source, category),
            "status_line": source_status_line(repo, None, None, batch_id=batch["id"]),
        })
        if len(entries) >= limit:
            break
    return entries


def pending_title(source: str, category: str | None) -> str:
    """A readable name for a link still being fetched (usability round 1: the
    video's card was titled with its raw URL)."""

    from urllib.parse import urlparse

    if category == "youtube":
        return "YouTube video"
    arxiv = re.search(r"(\d{4}\.\d{4,5})(?:v\d+)?", source) if category == "arxiv" else None
    if arxiv:
        return f"arXiv {arxiv.group(1)}"
    parsed = urlparse(source)
    if parsed.scheme in {"http", "https"} and parsed.netloc:
        host = parsed.netloc.removeprefix("www.")
        return f"{host}{parsed.path}".rstrip("/") or host
    return source


def latest_add_batch(repo, source_id: str) -> str | None:
    imports = import_jobs(repo, source_id)
    return imports[0]["batch_id"] if imports else None


def latest_planner(repo, source_id: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The planning job the card's line speaks for, and its outcome (a planner
    an Undo or a cancel stopped before it ran is skipped, and so is one that
    found every chapter already built or building: the build that covers them
    is what the line is about, and a skip has no line of its own)."""

    for job in auto_jobs(repo, source_id):
        outcome = planner_outcome(repo, job)
        if outcome is None and job["status"] == "cancelled":
            continue
        if outcome is not None and outcome.get("outcome") == "skipped" and outcome.get("reason") == "nothing_to_build":
            continue
        return job, outcome
    return None, None


def whole_book_state(vault, repo, source_id: str) -> str | None:
    """What building the whole book at once would do, by the planner's own
    rule (chapters not exam material, not front matter, not already built or
    building): ``"left"`` (some chapter is still to build), ``"building"``
    (every chapter is built or being built, some of it now), ``"built"`` (every
    chapter is built), ``"no_topics"`` (every build of the book found no topic
    to practise), or None when it cannot be told here (no reading, or the whole
    book is exam material: the planner says so itself)."""

    resolved = _completed_extraction(repo, source_id)
    if resolved is None:
        return None
    revision_id, extraction_id = resolved
    withheld = exam_material_units(vault, repo, source_id, revision_id, extraction_id)
    if withheld is None:
        return None
    chapters = [chapter for chapter in _without_units(outline_chapters(_unit_tree(repo, extraction_id)), withheld)
                if not _is_front_matter(chapter)]
    covered = coverage(repo, source_id)
    left = [chapter for chapter in chapters if chapter.unit_id not in covered.covered]
    if left and not covered.built and not covered.reserved and all(chapter.unit_id in covered.empty for chapter in left):
        # Every build of it found no topic, and nothing else is left: "written when you finish a section" would be
        # untrue, and the card's Try again is the press that looks again. Beside chapters with topics, a chapter whose
        # build found none is left to build, as a failed one is.
        return "no_topics"
    if left:
        return "left"
    return "building" if covered.reserved else "built"


def whole_book_notice(state: str, noun: str) -> str | None:
    """What the whole-book press says when there is nothing left to build."""

    rule = READING_RULE
    if state == "built":
        return f"All of this {noun} is ready for questions. {rule}"
    if state == "building":
        return f"All of this {noun} is already being got ready for questions. {rule}"
    if state == "no_topics":
        return (f"LearnLoop found no topics to practise in this {noun}, so there are no questions to write from it "
                "yet. Try again on its card to look once more.")
    return None


def latest_build_batch(repo, source_id: str) -> str | None:
    for job in auto_jobs(repo, source_id):
        batch_id = (planner_outcome(repo, job) or {}).get("build_batch_id")
        if batch_id:
            return str(batch_id)
    return None


def retry_build(ingest_jobs, source_id: str) -> str:
    """The card's Retry for a failed automatic build (§6.7, review F11): the
    zero-model repair and revalidation of a preserved candidate first; a fresh
    model run only when there is none, or repairing it already failed, and
    then under a new admission (a new attempt of each paid job). Its Try again
    for a build that found no topic plans those chapters again."""

    repo = ingest_jobs.repository
    batch_id = latest_build_batch(repo, source_id)
    if batch_id is None:
        return request_auto_build(ingest_jobs, source_id)
    jobs = repo.ingest_jobs_for_batch(batch_id)
    synthesis = next((job for job in jobs if job["job_type"] in {"bootstrap_synthesis", "append_synthesis"}), None)
    empty = coverage(repo, source_id).empty
    if synthesis is not None and found_no_topics(synthesis) and empty:
        # A finished build that found no topic has nothing to resume: the chapters whose builds found none, which
        # no longer count as built, are planned again, as the card's first build was (never as an approval).
        return request_auto_build(ingest_jobs, source_id, chapter_ids=sorted(empty)) or batch_id
    inventories_done = all(job["status"] == "completed" for job in jobs if job["job_type"] == "inventory")
    if synthesis is not None and inventories_done and synthesis["status"] in {"failed", "blocked", "cancelled"}:
        details = (synthesis.get("error") or {}).get("details") or {}
        payload = synthesis.get("payload") or {}
        repaired_before = bool(payload.get("reuse_candidate") and payload.get("repair_candidate"))
        if details.get("candidate_preserved") and details.get("synthesis_run_id") and not repaired_before:
            try:
                ingest_jobs.retry_synthesis(batch_id, reuse_candidate=True, repair_candidate=True)
                return batch_id
            except ValueError:
                pass  # the candidate is gone: regenerate below
        ingest_jobs.retry_synthesis(batch_id)
        return batch_id
    ingest_jobs.resume_batch(batch_id)
    return batch_id


__all__ = [
    "ADD_SOURCE_PRIORITY",
    "ADD_SOURCE_WORKFLOW",
    "AUTO_BUILD_WORKFLOW",
    "AUTO_STUDY_MAP_JOB",
    "AddSourceOptions",
    "AuthoringRoute",
    "Chapter",
    "CostDecision",
    "Coverage",
    "act_on_reading_request",
    "add_source",
    "books_of_batch",
    "admit_auto_build_job",
    "advance_reading_build",
    "after_auto_build",
    "authoring_route_for",
    "auto_apply_allowed",
    "auto_build_spend_report",
    "built_unit_ids",
    "chapter_phrase",
    "child_batch_id",
    "consent_key",
    "consent_label",
    "cost_pause_reason",
    "coverage",
    "decide_cost",
    "default_authoring_route",
    "ensure_subject",
    "estimate_usd",
    "file_upload_allowed",
    "pending_upload_flow",
    "upload_consent_key",
    "keep_ahead_for_reader",
    "kind_noun",
    "source_kind_noun",
    "build_minutes_phrase",
    "pdf_metadata_title",
    "TEXT_RECOGNITION_HOW_TO",
    "latest_auto_outcome",
    "latest_planner",
    "learner_title",
    "outline_chapters",
    "pending_adds",
    "pending_title",
    "plan_reading_advance",
    "planner_outcome",
    "preview_auto_build",
    "reading_order_scope",
    "reconcile_reading_builds",
    "release_waiting_builds",
    "request_auto_build",
    "retry_build",
    "run_auto_study_map",
    "settle_reading_for_cancelled_batch",
    "source_status_line",
    "spent_today_usd",
    "text_recognition_available",
    "undo_source_questions",
    "what_leaves",
]
