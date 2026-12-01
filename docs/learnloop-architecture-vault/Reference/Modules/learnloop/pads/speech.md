---
title: "learnloop.pads.speech"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop/pads/speech.py"
source_paths:
  - "src/learnloop/pads/speech.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop.pads"
layer: "domain"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
aliases:
  - "learnloop.pads.speech module"
  - "src/learnloop/pads/speech.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/domain"
  - "package/learnloop-pads"
---

# `learnloop.pads.speech`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop.pads.speech` exists within [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] to own the behavior summarized by its module contract: 1-tap ``spoken`` Explain-Back blocks & transcription service (WB3 WC3, spec §4.3).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop/pads/speech.py](../../../../../../src/learnloop/pads/speech.py) |
| Source lines | 338 |
| Owning package | [[Reference/Modules/learnloop/pads/_package|learnloop.pads]] |
| Architecture layer | `domain` |
| Refactor status | `ACTIVE` |

## Public API

- `class TranscriptionResult` ([source](../../../../../../src/learnloop/pads/speech.py), line 28)
- `class TranscriptionError(RuntimeError)` ([source](../../../../../../src/learnloop/pads/speech.py), line 35) — Raised when local audio transcription fails or no transcriber is available.
- `class Transcriber(Protocol)` ([source](../../../../../../src/learnloop/pads/speech.py), line 39)
  - `transcribe(self, *, audio_bytes: bytes | None=None, audio_path: str | None=None, transcript_hint: str | None=None, language: str | None=None, duration_seconds: float | None=None) -> TranscriptionResult` (line 40; public)
- `class DeterministicTranscriber` ([source](../../../../../../src/learnloop/pads/speech.py), line 51) — Deterministic zero-LLM test double for offline tests and replayable dry-runs.
  - `__init__(self, *, fixed_text: str | None=None, engine: str='deterministic_test') -> None` (line 54; internal)
  - `transcribe(self, *, audio_bytes: bytes | None=None, audio_path: str | None=None, transcript_hint: str | None=None, language: str | None=None, duration_seconds: float | None=None) -> TranscriptionResult` (line 59; public)
- `class LocalWhisperTranscriber` ([source](../../../../../../src/learnloop/pads/speech.py), line 95) — Local-first transcriber using ``whisper-cli`` / ``whisper.cpp`` when installed.
  - `__init__(self, *, binary: str | None=None, model_path: str | None=None) -> None` (line 102; internal)
  - `transcribe(self, *, audio_bytes: bytes | None=None, audio_path: str | None=None, transcript_hint: str | None=None, language: str | None=None, duration_seconds: float | None=None) -> TranscriptionResult` (line 106; public)
- `set_transcriber(transcriber: Transcriber | None) -> None` ([source](../../../../../../src/learnloop/pads/speech.py), line 146)
- `get_transcriber() -> Transcriber` ([source](../../../../../../src/learnloop/pads/speech.py), line 151)
- `transcribe_to_spoken_block(repository: Any, *, pad_id: str, block_id: str | None=None, version_id: str | None=None, position_key: str | None=None, audio_bytes: bytes | None=None, audio_path: str | None=None, transcript_hint: str | None=None, audio_ref: str | None=None, language: str | None=None, duration_seconds: float | None=None, anchor: Mapping[str, Any] | None=None, transcriber: Transcriber | None=None, client_id: str='workbench', clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/speech.py), line 160) — Transcribe audio (or accept local transcript) and persist a ``spoken`` block version.
- `submit_spoken_as_teach_back(repository: Any, *, submission_id: str, block_id: str, version_id: str, practice_item_id: str, session_id: str, hand_off: Callable[[submission_core.Prepared, str], Any] | None=None, clock: Any=None) -> dict[str, Any]` ([source](../../../../../../src/learnloop/pads/speech.py), line 277) — Explicit exit from a ``spoken`` block into Tier-1 teach-back via ``pads/submission.py``.

### Module constants

- `_DEFAULT_TRANSCRIBER` ([src/learnloop/pads/speech.py](../../../../../../src/learnloop/pads/speech.py), line 143)

### Explicit exports

`__all__` declares:

- `DeterministicTranscriber`
- `LocalWhisperTranscriber`
- `Transcriber`
- `TranscriptionError`
- `TranscriptionResult`
- `get_transcriber`
- `set_transcriber`
- `submit_spoken_as_teach_back`
- `transcribe_to_spoken_block`

## Internal implementation anchors

- `_next_position_key(connection: Any, pad_id: str) -> str` ([source](../../../../../../src/learnloop/pads/speech.py), line 155)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]] — imports `module`; statically calls `transcribe_to_spoken_block`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/clock|learnloop.clock]] — imports `utc_now_iso`; calls `utc_now_iso`
- [[Reference/Modules/learnloop/db/stores/pad_reads|learnloop.db.stores.pad_reads]] — imports `module`; calls `head`, `heads`, `pad`
- [[Reference/Modules/learnloop/db/stores/pads|learnloop.db.stores.pads]] — imports `module`; calls `insert_anchor_event`, `insert_version`, `touch_pad`
- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `OpRefused`; calls `OpRefused`
- [[Reference/Modules/learnloop/ids|learnloop.ids]] — imports `new_ulid`; calls `new_ulid`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `key_between`; calls `key_between`
- [[Reference/Modules/learnloop/pads/submission|learnloop.pads.submission]] — imports `module`; calls `SubmissionRefused`, `prepare`, `record`

### Platform and third-party dependencies

- Standard library: `__future__`, `collections`, `dataclasses`, `shutil`, `subprocess`, `typing`
- Third party: none imported directly

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/pads_v3|learnloop_sidecar.handlers.pads_v3]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_spoken_transcription_emission_and_teach_back_submission`

## Modification guidance

- Make changes here when the responsibility remains speech within learnloop.pads; otherwise move the behavior to its owning boundary.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop/pads/speech.py](../../../../../../src/learnloop/pads/speech.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
