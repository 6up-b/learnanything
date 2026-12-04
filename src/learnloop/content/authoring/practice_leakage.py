"""ING M8 — cross-source practice generation leakage controls (spec §8.5, §14).

Two deterministic instruments here are CODE, not prompt instructions:

* ``build_held_out_inventory`` — the normalized word-shingle + numeric-literal
  fingerprint of every held-out span text vault-wide (§4.2 use modes; the
  held-out partition of the one exam predicate, ``content.sources.exam_material``).
  Held-out questions/answers/numbers must never surface in generated practice.
* ``screen_practice_payload`` / ``check_leakage`` — a deterministic gate that
  flags any generated surface reproducing a held-out contiguous word-shingle or a
  distinctive numeric literal. A gate, not a prompt hope: the generation flow
  blocks (never auto-applies) any item the gate flags.

Plus the cross-source practice CONTEXT builder (``build_cross_source_spans``):
bounded ``entity_source_links`` spans for a learning object's facets, semantic
authority first and alternates for variety, capped PER ITEM so the per-item
context never grows with source count (knowledge-model §12.9).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Mapping
import re
from dataclasses import dataclass, field
from typing import Any

from learnloop.content.sources import exam_material
from learnloop.content.sources.exam_material import HeldOutSpan
from learnloop.db.repositories import Repository
from learnloop.vault.models import LoadedVault
from learnloop.vault.required_method import presented_prompt

# Default contiguous word-shingle order for the wording-overlap gate. Six words
# is long enough that innocuous shared phrasing ("the derivative of the") does not
# trip it, but any reproduced held-out sentence fragment does.
DEFAULT_SHINGLE_N = 6

# Semantic-authority relation priority (§9.1). ``exercise`` / ``assessment_alignment``
# are assessment lanes and are NEVER placed in a teaching/generation context.
_SEMANTIC_RELATION_PRIORITY = {"primary": 0, "support": 1, "alternate": 2}

# A cited span's text is truncated in the generation context; the gate uses the
# held-out inventory, not these snippets, to catch leakage.
_SPAN_TEXT_CAP = 600


@dataclass(frozen=True)
class HeldOutInventory:
    """Deterministic fingerprint of held-out exam text (§8.5)."""

    shingles: frozenset[str] = frozenset()
    numerics: frozenset[str] = frozenset()
    shingle_n: int = DEFAULT_SHINGLE_N
    span_count: int = 0

    @property
    def empty(self) -> bool:
        return not self.shingles and not self.numerics


@dataclass(frozen=True)
class CrossSourceSpan:
    extraction_id: str
    span_id: str
    relation: str
    semantic_authority: bool
    source_id: str | None
    label: str
    text: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "extraction_id": self.extraction_id,
            "span_id": self.span_id,
            "relation": self.relation,
            "semantic_authority": self.semantic_authority,
            "source_id": self.source_id,
            "label": self.label,
            "text": self.text,
        }


# --- normalization ----------------------------------------------------------


def _normalize_tokens(text: str) -> list[str]:
    return re.sub(r"[^a-z0-9 ]+", " ", text.lower()).split()


def _shingles(tokens: list[str], n: int) -> set[str]:
    if n <= 0 or len(tokens) < n:
        # Short texts contribute their whole normalized form so a reproduced
        # short held-out phrase is still caught.
        return {" ".join(tokens)} if tokens else set()
    return {" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)}


def _numeric_literals(text: str) -> set[str]:
    """Distinctive numeric literals: multi-digit integers, decimals, fractions,
    or percentages. Ubiquitous small integers (< 3 significant chars, no decimal)
    are excluded so the numeric gate does not false-positive on ``2`` or ``10``."""

    out: set[str] = set()
    for token in re.findall(r"\d[\d.,/%]*", text):
        stripped = token.rstrip(".,")
        digits = re.sub(r"[^0-9]", "", stripped)
        if not digits:
            continue
        distinctive = len(digits) >= 3 or any(ch in stripped for ch in "./%")
        if distinctive:
            out.add(stripped)
    return out


# --- held-out inventory -----------------------------------------------------


def held_out_spans(
    vault: LoadedVault, repository: Repository, *, subject_ids: set[str] | None = None
) -> list[HeldOutSpan]:
    """Every held-out span vault-wide, with its identity and text (§4.2, §8.5).

    The held-out partition of the one exam predicate
    (``content.sources.exam_material.held_out_partition``): every unit marked
    ``held_out_evaluation`` whatever its member's role, in every extraction
    of its source (an unresolvable mark withholds its whole extraction, every
    block of which is then fingerprinted), plus the held-out assessment
    signals of exam units. ``subject_ids`` narrows only the exam units'
    signals; held-out units count wherever they sit.
    """

    return exam_material.held_out_spans(vault, repository, subject_ids=subject_ids)


def _held_out_span_texts(
    vault: LoadedVault, repository: Repository, *, subject_ids: set[str] | None
) -> list[str]:
    """The text of every held-out exam span vault-wide (§4.2 use modes)."""

    return [span.text for span in held_out_spans(vault, repository, subject_ids=subject_ids)]


def build_held_out_inventory(
    vault: LoadedVault,
    repository: Repository,
    *,
    subject_ids: list[str] | None = None,
    shingle_n: int = DEFAULT_SHINGLE_N,
) -> HeldOutInventory:
    """Fingerprint every held-out exam span text vault-wide (§8.5)."""

    subjects = set(subject_ids) if subject_ids else None
    texts = _held_out_span_texts(vault, repository, subject_ids=subjects)
    return inventory_for_texts(texts, shingle_n=shingle_n)


def inventory_for_texts(texts: list[str], *, shingle_n: int = DEFAULT_SHINGLE_N) -> HeldOutInventory:
    """The deterministic fingerprint of the given held-out texts (§8.5).

    ``build_held_out_inventory`` fingerprints every held-out span vault-wide;
    a per-span inventory lets a caller attribute a finding to its span."""

    shingles: set[str] = set()
    numerics: set[str] = set()
    for text in texts:
        shingles |= _shingles(_normalize_tokens(text), shingle_n)
        numerics |= _numeric_literals(text)
    return HeldOutInventory(
        shingles=frozenset(shingles),
        numerics=frozenset(numerics),
        shingle_n=shingle_n,
        span_count=len(texts),
    )


# --- the gate ---------------------------------------------------------------


def check_leakage(text: str, inventory: HeldOutInventory) -> list[dict[str, str]]:
    """Deterministic overlap findings between ``text`` and held-out material.

    A finding is a reproduced held-out word-shingle or a distinctive numeric
    literal. Returns [] when nothing overlaps (or the inventory is empty)."""

    if inventory.empty or not text:
        return []
    findings: list[dict[str, str]] = []
    tokens = _normalize_tokens(text)
    for shingle in sorted(_shingles(tokens, inventory.shingle_n) & inventory.shingles):
        findings.append({"kind": "wording", "value": shingle})
    for numeric in sorted(_numeric_literals(text) & inventory.numerics):
        findings.append({"kind": "numeric", "value": numeric})
    return findings


def _payload_surfaces(payload: dict[str, Any]) -> str:
    """Concatenate the learner-visible surfaces of a practice-item payload.

    Prompt + expected answer + rubric criterion descriptions — the surfaces the
    §8.5 rule protects (wording, numbers, answer structure). The prompt is the
    question as presented: a required method's instruction, rendered from the
    field after the statement (method-explicit items), is screened with it."""

    parts: list[str] = []
    prompt = payload.get("prompt")
    if isinstance(prompt, str):
        parts.append(presented_prompt(prompt, payload.get("required_method")))
    expected = payload.get("expected_answer")
    if isinstance(expected, str):
        parts.append(expected)
    elif isinstance(expected, dict):
        parts.append(" ".join(str(v) for v in expected.values() if isinstance(v, (str, int, float))))
    rubric = payload.get("grading_rubric") or {}
    for criterion in (rubric.get("criteria") or []) if isinstance(rubric, dict) else []:
        if isinstance(criterion, dict):
            for key in ("description", "expected_evidence"):
                value = criterion.get(key)
                if isinstance(value, str):
                    parts.append(value)
    return "\n".join(parts)


def screen_practice_payload(payload: dict[str, Any], inventory: HeldOutInventory) -> list[dict[str, str]]:
    """Leakage findings for one generated practice-item payload (§14)."""

    return check_leakage(_payload_surfaces(payload), inventory)


# --- questions still reserved (FG1, the owner's ruling of Nov 4, 2026) ------


def text_digest(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class SealedDigests:
    """The sealed delayed checks' questions (teacher TE6, ``db.stores.lesson_delayed_sealed``) as hashes of what the
    gate compares: their word shingles, distinctive numbers and whole stems. The gate hashes a text's own shingles,
    numbers and stem-length windows and looks them up, so a sealed question's words never leave its store."""

    shingles: frozenset[str] = frozenset()
    numerics: frozenset[str] = frozenset()
    #: (token count, hash) of each whole stem.
    stems: frozenset[tuple[int, str]] = frozenset()
    shingle_n: int = DEFAULT_SHINGLE_N

    @property
    def empty(self) -> bool:
        return not (self.shingles or self.numerics or self.stems)


def sealed_digests_of(payload: dict[str, Any]) -> dict[str, Any]:
    """What the sealed store keeps of a question for the gate: hashes of everything a learner would see of it (stem,
    key, rubric, hints), never the words. Written once, when the question is sealed."""

    text = learner_visible_text(payload)
    stem = _normalize_tokens(str(payload.get("prompt") or ""))
    return {
        "shingle_n": DEFAULT_SHINGLE_N,
        "shingles": sorted({text_digest(shingle) for shingle in _shingles(_normalize_tokens(text), DEFAULT_SHINGLE_N)}),
        "numerics": sorted({text_digest(numeric) for numeric in _numeric_literals(text)}),
        "stem": {"tokens": len(stem), "digest": text_digest(" ".join(stem))} if stem else None,
        "prompt": text_digest(str(payload.get("prompt") or "").strip()),
        "authoring": _authoring_digests(payload),
    }


def _sealed(repository: Repository, ordinary: HeldOutInventory) -> SealedDigests:
    """The questions sealed for delayed checks still waiting, less what an ordinary item already shows (as for the
    reserved items' own inventory)."""

    from learnloop.db.stores.lesson_delayed_sealed import reserved_digests

    with repository.connection() as connection:
        rows = reserved_digests(connection)
    if not rows:
        return SealedDigests()
    shown_shingles = {text_digest(shingle) for shingle in ordinary.shingles}
    shown_numerics = {text_digest(numeric) for numeric in ordinary.numerics}
    return SealedDigests(
        shingles=frozenset(h for row in rows for h in row.get("shingles") or ()) - shown_shingles,
        numerics=frozenset(h for row in rows for h in row.get("numerics") or ()) - shown_numerics,
        stems=frozenset((int(row["stem"]["tokens"]), str(row["stem"]["digest"])) for row in rows if row.get("stem")))


def _sealed_findings(text: str, sealed: SealedDigests, shows: Callable[[str], bool]) -> list[dict[str, str]]:
    """What ``text`` reproduces of a sealed question, in ``text``'s own words (the hashes matched)."""

    if sealed.empty or not text:
        return []
    tokens = _normalize_tokens(text)
    findings = [{"kind": "wording", "value": shingle} for shingle in sorted(_shingles(tokens, sealed.shingle_n))
                if text_digest(shingle) in sealed.shingles and not shows(shingle)]
    findings.extend({"kind": "numeric", "value": numeric} for numeric in sorted(_numeric_literals(text))
                    if text_digest(numeric) in sealed.numerics)
    for count, digest in sorted(sealed.stems):
        windows = {" ".join(tokens[start:start + count]) for start in range(len(tokens) - count + 1)}
        findings.extend({"kind": "stem", "value": window} for window in sorted(windows) if text_digest(window) == digest)
    return findings


@dataclass(frozen=True)
class ReservedQuestions:
    """What a generated probe's words may not reproduce, as this module's gate reads it."""

    inventory: HeldOutInventory
    #: Each reserved stem, whole: one shorter than the shingle order has no shingle to match.
    stems: frozenset[str]
    #: Whether source text outside held-out spans already shows this phrase (R10).
    source_shows: Callable[[str], bool] = field(default=lambda _phrase: False, compare=False, repr=False)
    #: Each reserved stem's words that no other item's prompt, answer or rubric shows (document frequency 1 over the
    #: vault's items); :func:`distinctive_words` also asks the readable passages.
    item_rare_words: Mapping[str, frozenset[str]] = field(default_factory=dict, compare=False, repr=False)
    #: The sealed delayed checks' questions, as hashes (teacher TE6): no reserved item holds them until served.
    sealed: SealedDigests = field(default_factory=SealedDigests)


def reserved_questions(vault: LoadedVault, repository: Repository, withheld: Any, *,
                       held_out_text: bool = True) -> ReservedQuestions:
    """Every question ``withheld`` (the one authority, ``learner_protection.withheld_items``) still
    holds for an exam or an assessment, and every held-out span: stem, solution and rubric.
    A check waiting or a diagnostic probe holds its item from the learner and isn't reserved.
    ``held_out_text`` False leaves the held-out spans out (the questions only)."""

    from learnloop.learner_protection import WITHHELD_EXAM, WITHHELD_RESERVED

    texts: list[str] = []
    shown: list[str] = []
    stems: set[str] = set()
    # One document per item (its stem when reserved, its words): the vault's own text decides which words are rare.
    documents: list[tuple[str | None, frozenset[str]]] = []
    for item in vault.practice_items.values():
        payload = item.model_dump(mode="json")
        surfaces = _payload_surfaces(payload)
        if withheld.reason(str(item.id)) in {WITHHELD_EXAM, WITHHELD_RESERVED}:
            texts.append(surfaces)
            stem = " ".join(_normalize_tokens(str(payload.get("prompt") or "")))
            stems.add(stem)
            documents.append((stem, frozenset(_normalize_tokens(surfaces))))
        else:
            shown.append(surfaces)
            documents.append((None, frozenset(_normalize_tokens(surfaces))))
    if held_out_text:
        texts.extend(span.text for span in held_out_spans(vault, repository))
    # Structural, so no threshold: what an ordinary item already shows the learner can't leak, and
    # on a real vault that is mostly formulas and the subject's own phrases. A whole stem still counts.
    held, ordinary = inventory_for_texts(texts), inventory_for_texts(shown)
    frequency = Counter(word for _stem, words in documents for word in words)
    rare: dict[str, set[str]] = {}
    for stem, _words in documents:
        if stem:
            rare.setdefault(stem, set()).update(word for word in stem.split() if frequency[word] == 1)
    return ReservedQuestions(
        inventory=HeldOutInventory(shingles=held.shingles - ordinary.shingles, numerics=held.numerics - ordinary.numerics,
                                   shingle_n=held.shingle_n, span_count=held.span_count),
        stems=frozenset(stems - {""}),
        source_shows=_source_shows(repository, withheld),
        item_rare_words={stem: frozenset(words) for stem, words in rare.items() if words},
        sealed=_sealed(repository, ordinary),
    )


def distinctive_words(stem: str, reserved: ReservedQuestions) -> list[str]:
    """A reserved stem's words distinctive in this vault, by its own text (the teacher exam-question guard's landing
    ruling R1): no other item's prompt, answer or rubric shows them, and no passage the learner can read does
    (``source_shows``: source text outside held-out and exam spans; a held-out passage is protected text, so it
    doesn't make a word common). Asked only of a stem a text matched, one index query per rare word."""

    return [word for word in sorted(reserved.item_rare_words.get(stem, ())) if not reserved.source_shows(word)]


def _source_shows(repository: Repository, withheld: Any) -> Callable[[str], bool]:
    """R10: a phrase the learner can read in source text outside held-out spans can't leak. Asked
    only of a phrase that matched, one index query each, so an ordinary check costs nothing here."""

    from learnloop.db.stores.source_block_fts import phrase_shown_outside

    exam = withheld.exam
    if exam is None:
        return lambda _phrase: False
    seen: dict[str, bool] = {}

    def shows(phrase: str) -> bool:
        if phrase not in seen:
            with repository.connection() as connection:
                seen[phrase] = phrase_shown_outside(connection, phrase, exam.covers)
        return seen[phrase]

    return shows


def reserved_findings(text: str, reserved: ReservedQuestions) -> list[dict[str, str]]:
    """What this text reproduces of a reserved question: ``check_leakage``'s contiguous wording
    and distinctive numbers, and a whole stem. Comparison only; the text goes nowhere."""

    findings = [
        finding for finding in check_leakage(text, reserved.inventory)
        if finding["kind"] != "wording" or not reserved.source_shows(finding["value"])
    ]
    shown = f" {' '.join(_normalize_tokens(text))} "
    findings.extend({"kind": "stem", "value": stem} for stem in sorted(reserved.stems) if f" {stem} " in shown)
    findings.extend(finding for finding in _sealed_findings(text, reserved.sealed, reserved.source_shows)
                    if finding not in findings)
    return findings


def reserved_payload_findings(payload: dict[str, Any], reserved: ReservedQuestions) -> list[dict[str, str]]:
    """The same, over everything a learner sees of a generated item: stem, key, rubric, hints."""

    return reserved_findings(learner_visible_text(payload), reserved)


class HeldQuestionsUnreadable(RuntimeError):
    """Which questions are held could not be read: nothing generated may be kept (fail closed)."""


def held_question_screen(vault: LoadedVault, repository: Repository) -> Callable[[dict[str, Any]], list[dict[str, str]]]:
    """What a newly generated practice payload reproduces of a question still held from the learner: an item an
    assessment holds (an exam item, a published delayed check), other exam material, and the sealed checks.

    Operator-aware wording and whole stems screen generic authoring; numeric matches require a matching stem.
    Authors are not shown a held item but can still return one
    under a new id. Read once per batch; source text is not compared here (the routes that show source text screen
    it with their own held-out gate). Raises :class:`HeldQuestionsUnreadable` when protection cannot be read."""

    from learnloop.learner_protection import withheld_items

    withheld = withheld_items(vault, repository)
    if not withheld.available:
        raise HeldQuestionsUnreadable("protection_unavailable")
    from learnloop.db.stores.lesson_delayed_sealed import reserved_digests
    from learnloop.learner_protection import WITHHELD_EXAM, WITHHELD_RESERVED

    held, shown = [], []
    for item in vault.practice_items.values():
        destination = held if withheld.reason(str(item.id)) in {WITHHELD_EXAM, WITHHELD_RESERVED} else shown
        destination.append(_authoring_digests(item.model_dump(mode="json")))
    with repository.connection() as connection:
        sealed = reserved_digests(connection)
    held.extend(row["authoring"] for row in sealed if row.get("authoring"))
    legacy_prompts = {row["prompt"] for row in sealed if not row.get("authoring") and row.get("prompt")}
    shown_wording = {word for row in shown for word in row["wording"]}
    wording = {word for row in held for word in row["wording"]} - shown_wording
    stems = {row["stem"] for row in held}
    source_shows = _source_shows(repository, withheld)

    def screen(payload):
        prompt = str(payload.get("prompt") or "")
        stem_match = text_digest(" ".join(_authoring_tokens(prompt))) in stems or text_digest(prompt.strip()) in legacy_prompts
        text = learner_visible_text(payload)
        findings = [{"kind": "stem", "value": prompt}] if stem_match else []
        findings.extend({"kind": "wording", "value": phrase}
                        for phrase in sorted(_shingles(_authoring_tokens(text), DEFAULT_SHINGLE_N))
                        if text_digest(phrase) in wording and not source_shows(phrase))
        # A number in a held key alone says nothing about which question was reproduced.
        if stem_match:
            findings.extend({"kind": "numeric", "value": number} for number in sorted(_numeric_literals(text))
                            if any(text_digest(number) in row["numerics"] for row in held))
        return findings

    return screen


def _authoring_tokens(text: str) -> list[str]:
    """Keep operators and relations: erasing them turns different mathematical questions into one stem."""

    return re.findall(r"\d+(?:\.\d+)?|[\w]+|[^\w\s.,;:!?\"']", text.lower())


def _authoring_digests(payload: dict[str, Any]) -> dict[str, Any]:
    """Operator-aware hashes for generic authoring, beside the unchanged follow-up fingerprints."""

    return {
        "stem": text_digest(" ".join(_authoring_tokens(str(payload.get("prompt") or "")))),
        "wording": sorted(text_digest(phrase) for phrase in
                          _shingles(_authoring_tokens(learner_visible_text(payload)), DEFAULT_SHINGLE_N)),
        "numerics": sorted(text_digest(number) for number in _numeric_literals(learner_visible_text(payload))),
    }


def learner_visible_text(payload: dict[str, Any]) -> str:
    return "\n".join([_payload_surfaces(payload), *(str(value) for value in payload.get("hints") or [])])


def matching_phrases(text: str, findings: list[dict[str, str]]) -> list[str]:
    """The stretches of ``text`` the findings fall in, in order: its own words only, so telling
    its author about them shows nothing of a reserved question it hadn't already written."""

    tokens = _normalize_tokens(text)
    wording = {finding["value"] for finding in findings if finding["kind"] in {"wording", "stem"}}
    covered = [False] * len(tokens)
    for value in wording:
        size = len(value.split())
        for start in range(len(tokens) - size + 1):
            if " ".join(tokens[start:start + size]) == value:
                covered[start:start + size] = [True] * size
    phrases: list[str] = []
    run: list[str] = []
    for token, marked in zip([*tokens, ""], [*covered, False], strict=True):
        if marked:
            run.append(token)
        elif run:
            phrases.append(" ".join(run))
            run = []
    numbers = sorted({finding["value"] for finding in findings if finding["kind"] == "numeric"})
    return list(dict.fromkeys([*phrases, *numbers]))


# --- cross-source context ---------------------------------------------------


def _lo_facet_ids(vault: LoadedVault, learning_object) -> list[str]:
    """Canonical facet ids a learning object teaches: blueprint recipe components
    plus its practice items' evidence facets."""

    facets: set[str] = set()
    for blueprint in learning_object.blueprints or []:
        for recipe in blueprint.recipes or []:
            for comp in [*(recipe.all_of or []), *(recipe.any_of or [])]:
                facets.add(vault.canonical_facet_id(comp.facet))
            if recipe.integration is not None:
                facets.add(vault.canonical_facet_id(recipe.integration.facet))
    for item in vault.practice_items.values():
        if item.learning_object_id == learning_object.id:
            facets.update(vault.canonical_facet_id(f) for f in item.evidence_facets)
    return sorted(facets)


def _span_text(repository: Repository, extraction_id: str, span_id: str) -> str | None:
    ir = repository.load_document_ir(extraction_id)
    if ir is None:
        return None
    block = ir.block_by_span(span_id)
    if block is None or not block.text:
        return None
    text = block.text.strip()
    return text[:_SPAN_TEXT_CAP]


def _span_id_from_locator(locator: str | None) -> str | None:
    if not locator:
        return None
    from learnloop.ingest.locators import parse_block_span

    parsed = parse_block_span(locator)
    if parsed is not None:
        return parsed[1]
    # Permanent compatibility with the malformed early-v2 `span:<span>` form.
    return locator[len("span:"):] if locator.startswith("span:") else locator


def build_cross_source_spans(
    vault: LoadedVault,
    repository: Repository,
    learning_object_id: str,
    *,
    max_spans_per_item: int = 4,
    exam: exam_material.ExamMaterial | None = None,
) -> list[CrossSourceSpan]:
    """Bounded multi-source grounding spans for one learning object (§8.5).

    Draws semantic-authority ``entity_source_links`` spans (primary first, then
    support, then alternate for variety) across the LO's facets and the LO entity
    itself. Assessment/exercise (held-out-adjacent) relations are excluded — this
    is a TEACHING context — and so is exam and held-out material whatever
    relation a link gives it (the one exam predicate,
    ``content.sources.exam_material``: a legacy ``support`` link into an exam
    or a held-out unit never grounds the tutor, generation or PF). Capped at
    ``max_spans_per_item`` so the per-item context does not grow with source
    count (KM §12.9). ``exam``: the predicate already built (a caller looping
    over learning objects); None builds it."""

    learning_object = vault.learning_objects.get(learning_object_id)
    if learning_object is None:
        return []
    if exam is None:
        exam = exam_material.exam_material(vault, repository)

    candidates: list[tuple[int, str, dict[str, Any]]] = []
    seen: set[tuple[str, str]] = set()

    def _consider(links: list[dict[str, Any]]) -> None:
        for link in links:
            relation = link.get("relation")
            if relation not in _SEMANTIC_RELATION_PRIORITY:
                continue
            if link.get("status") not in (None, "current"):
                continue
            extraction_id = link.get("extraction_id")
            span_id = _span_id_from_locator(link.get("locator"))
            if not extraction_id or not span_id:
                continue
            key = (str(extraction_id), str(span_id))
            if key in seen:
                continue
            seen.add(key)
            candidates.append((_SEMANTIC_RELATION_PRIORITY[relation], relation, link))

    for facet_id in _lo_facet_ids(vault, learning_object):
        _consider(repository.entity_source_links("facet", facet_id))
    _consider(repository.entity_source_links("learning_object", learning_object_id))

    candidates.sort(key=lambda entry: (entry[0], str(entry[2].get("source_id") or ""), entry[2].get("id") or ""))

    spans: list[CrossSourceSpan] = []
    for _priority, relation, link in candidates:
        if len(spans) >= max_spans_per_item:
            break
        extraction_id = str(link["extraction_id"])
        span_id = str(_span_id_from_locator(link.get("locator")))
        if exam.covers(extraction_id, span_id):
            continue
        text = _span_text(repository, extraction_id, span_id)
        if text is None:
            continue
        source_id = link.get("source_id")
        spans.append(
            CrossSourceSpan(
                extraction_id=extraction_id,
                span_id=span_id,
                relation=relation,
                semantic_authority=(relation == "primary"),
                source_id=source_id,
                label=f"{relation}:{source_id}" if source_id else relation,
                text=text,
            )
        )
    return spans
