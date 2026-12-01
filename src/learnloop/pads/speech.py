"""1-tap ``spoken`` Explain-Back blocks & transcription service (WB3 WC3, spec §4.3).

Local-first transcription pipeline with a pluggable transcriber protocol and a deterministic test double:
- Passive default: persists the transcript as a ``kind='spoken'``, ``provenance='spoken_transcription'`` block
  in ``pad_block_versions``, which emits into Tier-2 ``learner_text_gaps`` (marked ``transcribed=True`` like ``ink``)
  when ``wb3_on(config)`` is active—never graded.
- Explicit exit: ``submit_spoken_as_teach_back`` hands the frozen spoken block version to ``pads/submission.py``
  (``submitted_as='teach_back'``) to enter Tier-1 teach-back evaluation identically to typed teach-back.
"""
from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from learnloop.clock import utc_now_iso
from learnloop.db.stores import pad_reads as reads
from learnloop.db.stores import pads as store
from learnloop.desks.protocol import OpRefused
from learnloop.ids import new_ulid
from learnloop.pads import submission as submission_core
from learnloop.pads.blocks import key_between


@dataclass(frozen=True)
class TranscriptionResult:
    text: str
    engine: str
    duration_seconds: float | None = None
    confidence: float | None = None


class TranscriptionError(RuntimeError):
    """Raised when local audio transcription fails or no transcriber is available."""


class Transcriber(Protocol):
    def transcribe(
        self,
        *,
        audio_bytes: bytes | None = None,
        audio_path: str | None = None,
        transcript_hint: str | None = None,
        language: str | None = None,
        duration_seconds: float | None = None,
    ) -> TranscriptionResult: ...


class DeterministicTranscriber:
    """Deterministic zero-LLM test double for offline tests and replayable dry-runs."""

    def __init__(self, *, fixed_text: str | None = None, engine: str = "deterministic_test") -> None:
        self.fixed_text = fixed_text
        self.engine = engine
        self.calls: list[dict[str, Any]] = []

    def transcribe(
        self,
        *,
        audio_bytes: bytes | None = None,
        audio_path: str | None = None,
        transcript_hint: str | None = None,
        language: str | None = None,
        duration_seconds: float | None = None,
    ) -> TranscriptionResult:
        self.calls.append({
            "audio_bytes_len": len(audio_bytes) if audio_bytes is not None else None,
            "audio_path": audio_path,
            "transcript_hint": transcript_hint,
            "language": language,
            "duration_seconds": duration_seconds,
        })
        if self.fixed_text is not None:
            text = self.fixed_text
        elif transcript_hint is not None and transcript_hint.strip():
            text = transcript_hint.strip()
        elif audio_bytes:
            try:
                decoded = audio_bytes.decode("utf-8").strip()
            except UnicodeDecodeError:
                decoded = ""
            text = decoded or "Spoken explanation captured."
        else:
            raise TranscriptionError("No audio or transcript input provided.")
        return TranscriptionResult(
            text=text,
            engine=self.engine,
            duration_seconds=duration_seconds,
            confidence=1.0,
        )


class LocalWhisperTranscriber:
    """Local-first transcriber using ``whisper-cli`` / ``whisper.cpp`` when installed.

    Falls back to ``transcript_hint`` when provided (for desktop/mobile client-side Web Speech / local engine
    passthrough) and raises ``TranscriptionError`` cleanly if neither a local binary nor a transcript is available.
    """

    def __init__(self, *, binary: str | None = None, model_path: str | None = None) -> None:
        self.binary = binary or shutil.which("whisper-cli") or shutil.which("whisper")
        self.model_path = model_path

    def transcribe(
        self,
        *,
        audio_bytes: bytes | None = None,
        audio_path: str | None = None,
        transcript_hint: str | None = None,
        language: str | None = None,
        duration_seconds: float | None = None,
    ) -> TranscriptionResult:
        if transcript_hint is not None and transcript_hint.strip():
            return TranscriptionResult(
                text=transcript_hint.strip(),
                engine="client_transcript",
                duration_seconds=duration_seconds,
                confidence=None,
            )
        if audio_path and self.binary:
            cmd = [self.binary, "-f", audio_path, "--no-timestamps"]
            if self.model_path:
                cmd.extend(["-m", self.model_path])
            if language:
                cmd.extend(["-l", language])
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)
            except (OSError, subprocess.SubprocessError) as exc:
                raise TranscriptionError(f"Local whisper invocation failed: {exc}") from exc
            if proc.returncode != 0:
                raise TranscriptionError(f"Local whisper exited {proc.returncode}: {proc.stderr.strip()[:200]}")
            text = " ".join(proc.stdout.split())
            if not text:
                raise TranscriptionError("Local whisper returned an empty transcript.")
            return TranscriptionResult(text=text, engine="whisper_local", duration_seconds=duration_seconds)
        raise TranscriptionError(
            "Local speech transcription is not configured (install whisper-cli or pass a local transcript)."
        )


_DEFAULT_TRANSCRIBER: Transcriber | None = None


def set_transcriber(transcriber: Transcriber | None) -> None:
    global _DEFAULT_TRANSCRIBER
    _DEFAULT_TRANSCRIBER = transcriber


def get_transcriber() -> Transcriber:
    return _DEFAULT_TRANSCRIBER if _DEFAULT_TRANSCRIBER is not None else LocalWhisperTranscriber()


def _next_position_key(connection: Any, pad_id: str) -> str:
    standing = [str(h["position_key"]) for h in reads.heads(connection, pad_id) if not h["tombstone"]]
    return key_between(max(standing) if standing else None, None)


def transcribe_to_spoken_block(
    repository: Any,
    *,
    pad_id: str,
    block_id: str | None = None,
    version_id: str | None = None,
    position_key: str | None = None,
    audio_bytes: bytes | None = None,
    audio_path: str | None = None,
    transcript_hint: str | None = None,
    audio_ref: str | None = None,
    language: str | None = None,
    duration_seconds: float | None = None,
    anchor: Mapping[str, Any] | None = None,
    transcriber: Transcriber | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Transcribe audio (or accept local transcript) and persist a ``spoken`` block version."""

    runner = transcriber or get_transcriber()
    result = runner.transcribe(
        audio_bytes=audio_bytes,
        audio_path=audio_path,
        transcript_hint=transcript_hint,
        language=language,
        duration_seconds=duration_seconds,
    )
    text = str(result.text or "").strip()
    if not text:
        raise TranscriptionError("Transcription produced no text.")

    now = utc_now_iso(clock)
    bid = block_id or new_ulid()
    vid = version_id or new_ulid()
    payload: dict[str, Any] = {
        "engine": result.engine,
        "duration_seconds": result.duration_seconds if result.duration_seconds is not None else duration_seconds,
        "confidence": result.confidence,
    }
    if audio_ref:
        payload["audio_ref"] = audio_ref

    with repository.atomic():
        connection = repository.connection()
        pad = reads.pad(connection, pad_id)
        if pad is None:
            raise OpRefused("pad_not_found", "Couldn’t find this pad.")
        if pad["archived_at"] is not None:
            raise OpRefused("pad_archived", "This pad is archived.")
        existing = reads.head(connection, bid)
        if existing is not None:
            if existing["pad_id"] != pad_id:
                raise OpRefused("block_not_in_pad", "That spoken block belongs to another pad.")
            if existing["tombstone"]:
                raise OpRefused("block_removed", "That spoken block was removed.")
            merged_payload = {**(existing.get("payload") or {}), **payload}
            store.insert_version(connection, {
                "version_id": vid,
                "block_id": bid,
                "supersedes_id": existing["version_id"],
                "pad_id": pad_id,
                "position_key": existing["position_key"],
                "day": existing["day"],
                "kind": "spoken",
                "body_md": text,
                "payload": merged_payload,
                "provenance": "spoken_transcription",
                "tombstone": False,
                "client_id": client_id,
                "created_at": now,
            })
            payload = merged_payload
        else:
            pos = position_key or _next_position_key(connection, pad_id)
            store.insert_version(connection, {
                "version_id": vid,
                "block_id": bid,
                "supersedes_id": None,
                "pad_id": pad_id,
                "position_key": pos,
                "day": now[:10] if pad["kind"] == "running" else None,
                "kind": "spoken",
                "body_md": text,
                "payload": payload,
                "provenance": "spoken_transcription",
                "tombstone": False,
                "client_id": client_id,
                "created_at": now,
            })
        if anchor and anchor.get("extraction_id") and anchor.get("span_id"):
            store.insert_anchor_event(
                connection,
                event_id=new_ulid(),
                block_id=bid,
                extraction_id=str(anchor["extraction_id"]),
                span_id=str(anchor["span_id"]),
                anchor=dict(anchor.get("anchor") or {}),
                annotation_id=anchor.get("annotation_id"),
                action="link",
                now=now,
            )
        store.touch_pad(connection, pad_id, now)

    return {
        "pad_id": pad_id,
        "block_id": bid,
        "version_id": vid,
        "kind": "spoken",
        "body_md": text,
        "provenance": "spoken_transcription",
        "payload": payload,
        "engine": result.engine,
        "duration_seconds": payload.get("duration_seconds"),
    }


def submit_spoken_as_teach_back(
    repository: Any,
    *,
    submission_id: str,
    block_id: str,
    version_id: str,
    practice_item_id: str,
    session_id: str,
    hand_off: Callable[[submission_core.Prepared, str], Any] | None = None,
    clock: Any = None,
) -> dict[str, Any]:
    """Explicit exit from a ``spoken`` block into Tier-1 teach-back via ``pads/submission.py``."""

    with repository.connection() as connection:
        head = reads.head(connection, block_id)
        if head is None or head["tombstone"]:
            raise submission_core.SubmissionRefused("block_removed", "This spoken block was removed.")
        if head["kind"] != "spoken":
            raise submission_core.SubmissionRefused("not_spoken_block", "Choose a spoken explain-back block.")

    prepared = submission_core.prepare(
        repository,
        submission_id=submission_id,
        block_id=block_id,
        version_id=version_id,
        submitted_as=submission_core.TEACH_BACK,
        practice_item_id=practice_item_id,
        session_id=session_id,
    )
    if prepared.existing is not None:
        return {
            "submission": prepared.existing,
            "teach_back_id": prepared.existing.get("teach_back_id"),
            "duplicate": True,
            "text": prepared.text,
            "entry": None,
        }

    teach_back_id = new_ulid()
    row = submission_core.record(repository, prepared, attempt_id=None, teach_back_id=teach_back_id, clock=clock)
    teach_back_id = str(row["teach_back_id"])
    entry = hand_off(prepared, teach_back_id) if hand_off is not None else None
    return {
        "submission": row,
        "teach_back_id": teach_back_id,
        "duplicate": False,
        "text": prepared.text,
        "entry": entry,
    }


__all__ = [
    "DeterministicTranscriber",
    "LocalWhisperTranscriber",
    "Transcriber",
    "TranscriptionError",
    "TranscriptionResult",
    "get_transcriber",
    "set_transcriber",
    "submit_spoken_as_teach_back",
    "transcribe_to_spoken_block",
]
