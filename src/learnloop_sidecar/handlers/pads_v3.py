"""Reader Workbench v3 scratchpad & craft RPCs (WB3 WC1–WC6, spec §4, §9).

Registers:
- ``pad.compare_table.{create_from_compare,add_source,add_row,refresh_cell}``
- ``pad.spoken.transcribe`` (phone-allowed in ``PADS_V3_PHONE_RPCS``)
- ``pad.export_markdown``
- ``pad.sync.{create,unlink}``
- ``pad.lens.{list,save,detect_patterns}``
- ``pad.salience.{drop,list,promote}``
- ``notebook.sandbox.eval`` (safe bounded local python/sympy/numpy eval for ephemeral sandbox)
"""
from __future__ import annotations

import ast
import base64
import json
import logging
import subprocess
import sys
import time
from typing import Any, Literal

from pydantic import Field

from learnloop.desks.protocol import ProtocolError
from learnloop.pads import compare_table as ct_core
from learnloop.pads import emission
from learnloop.pads import export as export_core
from learnloop.pads import lenses as lens_core
from learnloop.pads import salience as salience_core
from learnloop.pads import speech as speech_core
from learnloop.pads import sync as sync_core
from learnloop.pads.blocks import PadNotFound
from learnloop_sidecar.context import SidecarContext
from learnloop_sidecar.dto import ParamsModel, Verbatim, versioned
from learnloop_sidecar.errors import SidecarError
from learnloop_sidecar.handlers.desks import protocol_error
from learnloop_sidecar.registry import method

LOG = logging.getLogger(__name__)

PADS_V3_RPCS: tuple[str, ...] = (
    "pad.compare_table.create_from_compare",
    "pad.compare_table.add_source",
    "pad.compare_table.add_row",
    "pad.compare_table.refresh_cell",
    "pad.spoken.transcribe",
    "pad.export_markdown",
    "pad.sync.create",
    "pad.sync.unlink",
    "pad.lens.list",
    "pad.lens.save",
    "pad.lens.detect_patterns",
    "pad.salience.drop",
    "pad.salience.list",
    "pad.salience.promote",
    "notebook.sandbox.eval",
)

PADS_V3_PHONE_RPCS: tuple[str, ...] = ("pad.spoken.transcribe",)


def _settle_if_open(ctx: SidecarContext, vault: Any, repository: Any, block_ids: list[str]) -> None:
    if not block_ids:
        return
    from learnloop_sidecar.check_hold import open_check

    try:
        if open_check(repository) is None and emission.settle_blocks(vault, repository, block_ids).queued:
            ctx.post_attempt_worker.notify()
    except Exception:  # noqa: BLE001 - committed write never fails on emission
        LOG.warning("could not settle wb3 pad block emission", exc_info=True)


def _table_reply(repository: Any, out: dict[str, Any]) -> dict[str, Any]:
    # A table written during an open check comes back as pad.get shows it: veiled by the check's rule.
    with repository.connection() as connection:
        out["payload"] = Verbatim(ct_core.veiled_for_open_check(connection, out["payload"]))
    return versioned(out)


# -- compare_table -------------------------------------------------------------------------------------------


class CompareTableCreateInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    columns: list[dict[str, Any]] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    block_id: str | None = None
    version_id: str | None = None
    position_key: str | None = None
    title: str = ""
    client_id: str = "workbench"


class CompareTableAddSourceInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    expected_head: str | None = None
    extraction_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    col_id: str | None = None
    source_id: str | None = None
    cells_by_row: dict[str, dict[str, Any]] | None = None
    client_id: str = "workbench"


class CompareTableAddRowInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    expected_head: str | None = None
    prompt: str = Field(min_length=1, max_length=1000)
    # The client says who wrote the point; left out, nobody claims it was the learner (only `learner` is emitted).
    prompt_provenance: Literal["learner", "model", "source", "unknown"] = "unknown"
    row_id: str | None = None
    cells: dict[str, dict[str, Any]] | None = None
    client_id: str = "workbench"


class CompareTableRefreshCellInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    block_id: str = Field(min_length=1)
    expected_head: str | None = None
    row_id: str = Field(min_length=1)
    col_id: str = Field(min_length=1)
    cell_data: dict[str, Any] | None = None
    client_id: str = "workbench"


@method("pad.compare_table.create_from_compare", CompareTableCreateInput)
def pad_compare_table_create_handler(ctx: SidecarContext, params: CompareTableCreateInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    try:
        out = ct_core.create_from_compare(
            repository,
            pad_id=params.pad_id,
            columns=params.columns,
            rows=params.rows,
            block_id=params.block_id,
            version_id=params.version_id,
            position_key=params.position_key,
            title=params.title,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    _settle_if_open(ctx, vault, repository, [out["block_id"]])
    return _table_reply(repository, out)


@method("pad.compare_table.add_source", CompareTableAddSourceInput)
def pad_compare_table_add_source_handler(ctx: SidecarContext, params: CompareTableAddSourceInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    try:
        out = ct_core.add_source(
            repository,
            pad_id=params.pad_id,
            block_id=params.block_id,
            expected_head=params.expected_head,
            extraction_id=params.extraction_id,
            title=params.title,
            col_id=params.col_id,
            source_id=params.source_id,
            cells_by_row=params.cells_by_row,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    _settle_if_open(ctx, vault, repository, [out["block_id"]])
    return _table_reply(repository, out)


@method("pad.compare_table.add_row", CompareTableAddRowInput)
def pad_compare_table_add_row_handler(ctx: SidecarContext, params: CompareTableAddRowInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    try:
        out = ct_core.add_row(
            repository,
            pad_id=params.pad_id,
            block_id=params.block_id,
            expected_head=params.expected_head,
            prompt=params.prompt,
            prompt_provenance=params.prompt_provenance,
            row_id=params.row_id,
            cells=params.cells,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    _settle_if_open(ctx, vault, repository, [out["block_id"]])
    return _table_reply(repository, out)


@method("pad.compare_table.refresh_cell", CompareTableRefreshCellInput)
def pad_compare_table_refresh_cell_handler(ctx: SidecarContext, params: CompareTableRefreshCellInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    try:
        out = ct_core.refresh_cell(
            repository,
            pad_id=params.pad_id,
            block_id=params.block_id,
            expected_head=params.expected_head,
            row_id=params.row_id,
            col_id=params.col_id,
            cell_data=params.cell_data,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    _settle_if_open(ctx, vault, repository, [out["block_id"]])
    reply = _table_reply(repository, out)
    # The refreshed cell is the payload's own (veiled with it when a check covers it).
    reply["cell"] = Verbatim(next(
        (row.get("cells", {}).get(params.col_id) for row in reply["payload"].get("rows") or []
         if row.get("row_id") == params.row_id),
        out["cell"],
    ))
    return reply


# -- spoken explain-back -------------------------------------------------------------------------------------


class SpokenTranscribeInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    block_id: str | None = None
    version_id: str | None = None
    position_key: str | None = None
    audio_b64: str | None = None
    audio_path: str | None = None
    transcript_hint: str | None = Field(default=None, max_length=20_000)
    audio_ref: str | None = None
    language: str | None = None
    duration_seconds: float | None = Field(default=None, ge=0)
    anchor: dict[str, Any] | None = None
    client_id: str = "workbench"


@method("pad.spoken.transcribe", SpokenTranscribeInput)
def pad_spoken_transcribe_handler(ctx: SidecarContext, params: SpokenTranscribeInput) -> dict[str, Any]:
    vault, repository = ctx.require_vault()
    audio_bytes: bytes | None = None
    if params.audio_b64:
        try:
            audio_bytes = base64.b64decode(params.audio_b64, validate=True)
        except Exception as exc:  # noqa: BLE001
            raise SidecarError("invalid_audio", "Audio payload was not valid base64.") from exc
    try:
        out = speech_core.transcribe_to_spoken_block(
            repository,
            pad_id=params.pad_id,
            block_id=params.block_id,
            version_id=params.version_id,
            position_key=params.position_key,
            audio_bytes=audio_bytes,
            audio_path=params.audio_path,
            transcript_hint=params.transcript_hint,
            audio_ref=params.audio_ref,
            language=params.language,
            duration_seconds=params.duration_seconds,
            anchor=params.anchor,
            client_id=params.client_id,
        )
    except speech_core.TranscriptionError as exc:
        raise SidecarError("transcription_failed", str(exc)) from exc
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    _settle_if_open(ctx, vault, repository, [out["block_id"]])
    out["payload"] = Verbatim(out["payload"])
    return versioned(out)


# -- distilled export ----------------------------------------------------------------------------------------


class PadExportInput(ParamsModel):
    pad_id: str = Field(min_length=1)
    format: Literal["markdown", "org"] = "markdown"


@method("pad.export_markdown", PadExportInput)
def pad_export_markdown_handler(ctx: SidecarContext, params: PadExportInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        out = export_core.export_distilled_pad(repository, params.pad_id, format=params.format)
    except PadNotFound as exc:
        raise SidecarError("pad_not_found", "Couldn’t find this pad.") from exc
    except ValueError as exc:
        raise SidecarError("validation_error", str(exc)) from exc
    return versioned(out)


# -- cross-desk block sync -----------------------------------------------------------------------------------


class PadSyncCreateInput(ParamsModel):
    canonical_block_id: str = Field(min_length=1)
    target_pad_id: str = Field(min_length=1)
    ref_block_id: str | None = None
    target_desk_id: str | None = None
    position_key: str | None = None
    sync_id: str | None = None
    client_id: str = "workbench"


class PadSyncUnlinkInput(ParamsModel):
    sync_id: str | None = None
    ref_block_id: str | None = None
    preserve_local_copy: bool = True
    client_id: str = "workbench"


@method("pad.sync.create", PadSyncCreateInput)
def pad_sync_create_handler(ctx: SidecarContext, params: PadSyncCreateInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        out = sync_core.create_synced_ref(
            repository,
            canonical_block_id=params.canonical_block_id,
            target_pad_id=params.target_pad_id,
            ref_block_id=params.ref_block_id,
            target_desk_id=params.target_desk_id,
            position_key=params.position_key,
            sync_id=params.sync_id,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    return versioned(out)


@method("pad.sync.unlink", PadSyncUnlinkInput)
def pad_sync_unlink_handler(ctx: SidecarContext, params: PadSyncUnlinkInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        out = sync_core.unlink_sync(
            repository,
            sync_id=params.sync_id,
            ref_block_id=params.ref_block_id,
            preserve_local_copy=params.preserve_local_copy,
            client_id=params.client_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    return versioned(out)


# -- lenses & ThinkFlow pattern extraction -------------------------------------------------------------------


class PadLensListInput(ParamsModel):
    include_archived: bool = False


class PadLensStageInput(ParamsModel):
    stage_id: str | None = None
    label: str = Field(min_length=1, max_length=120)
    kind: str = "text"
    prompt: str = ""


class PadLensSaveInput(ParamsModel):
    slug: str = Field(min_length=1, max_length=80)
    title: str = Field(min_length=1, max_length=120)
    stages: list[PadLensStageInput] = Field(min_length=1, max_length=20)
    origin: Literal["builtin", "extracted", "learner"] = "learner"
    lens_id: str | None = None


class PadLensDetectInput(ParamsModel):
    min_pads: int = Field(default=3, ge=2, le=50)
    min_length: int = Field(default=3, ge=2, le=12)


@method("pad.lens.list", PadLensListInput)
def pad_lens_list_handler(ctx: SidecarContext, params: PadLensListInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    lenses = lens_core.list_lenses(repository, include_archived=params.include_archived)
    return versioned({"lenses": lenses})


@method("pad.lens.save", PadLensSaveInput)
def pad_lens_save_handler(ctx: SidecarContext, params: PadLensSaveInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        saved = lens_core.save_lens(
            repository,
            slug=params.slug,
            title=params.title,
            stages=[s.model_dump() for s in params.stages],
            origin=params.origin,
            lens_id=params.lens_id,
        )
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    return versioned({"lens": saved})


@method("pad.lens.detect_patterns", PadLensDetectInput)
def pad_lens_detect_patterns_handler(ctx: SidecarContext, params: PadLensDetectInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    patterns = lens_core.detect_repeated_patterns(
        repository,
        min_pads=params.min_pads,
        min_length=params.min_length,
    )
    return versioned({"patterns": patterns})


# -- salience clicker pre-funnel -----------------------------------------------------------------------------


class SalienceDropInput(ParamsModel):
    source_id: str = Field(min_length=1)
    extraction_id: str = Field(min_length=1)
    span_id: str = Field(min_length=1)
    revision_id: str = ""
    quote: str = ""
    desk_id: str | None = None
    session_id: str | None = None
    video_timestamp: float | None = Field(default=None, ge=0)
    client_idempotency_key: str | None = None


class SalienceListInput(ParamsModel):
    desk_id: str | None = None
    session_id: str | None = None
    since: str | None = None
    include_resolved: bool = False


class SaliencePromoteInput(ParamsModel):
    annotation_id: str = Field(min_length=1)
    action: Literal["carry", "pad", "leave"]
    text: str | None = None
    carried_id: str | None = None
    desk_id: str | None = None
    pad_id: str | None = None
    block_id: str | None = None
    client_id: str = "workbench"


@method("pad.salience.drop", SalienceDropInput)
def pad_salience_drop_handler(ctx: SidecarContext, params: SalienceDropInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    out = salience_core.drop_salience_mark(
        repository,
        source_id=params.source_id,
        extraction_id=params.extraction_id,
        span_id=params.span_id,
        revision_id=params.revision_id,
        quote=params.quote,
        desk_id=params.desk_id,
        session_id=params.session_id,
        video_timestamp=params.video_timestamp,
        client_idempotency_key=params.client_idempotency_key,
    )
    return versioned(out)


@method("pad.salience.list", SalienceListInput)
def pad_salience_list_handler(ctx: SidecarContext, params: SalienceListInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    marks = salience_core.list_session_salience_marks(
        repository,
        desk_id=params.desk_id,
        session_id=params.session_id,
        since=params.since,
        include_resolved=params.include_resolved,
    )
    return versioned({"marks": marks})


@method("pad.salience.promote", SaliencePromoteInput)
def pad_salience_promote_handler(ctx: SidecarContext, params: SaliencePromoteInput) -> dict[str, Any]:
    _vault, repository = ctx.require_vault()
    try:
        if params.action == "carry":
            out = salience_core.promote_salience_to_carried(
                repository,
                annotation_id=params.annotation_id,
                text=params.text,
                carried_id=params.carried_id,
                desk_id=params.desk_id,
            )
        elif params.action == "pad":
            if not params.pad_id:
                raise SidecarError("validation_error", "Promoting a salience mark to a pad requires pad_id.")
            out = salience_core.promote_salience_to_pad(
                repository,
                annotation_id=params.annotation_id,
                pad_id=params.pad_id,
                block_id=params.block_id,
                client_id=params.client_id,
            )
        else:
            out = salience_core.dismiss_salience_mark(repository, annotation_id=params.annotation_id)
    except ProtocolError as exc:
        raise protocol_error(exc) from exc
    return versioned(out)


# -- ephemeral sandbox eval (alt+shift+x) --------------------------------------------------------------------

_ALLOWED_IMPORTS = frozenset({
    "math", "cmath", "statistics", "fractions", "decimal", "itertools", "functools", "operator",
    "numpy", "sympy",
})
_FORBIDDEN_NAMES = frozenset({
    "__import__", "eval", "exec", "compile", "open", "input", "breakpoint", "globals", "locals", "vars",
    "getattr", "setattr", "delattr", "dir", "type", "object", "super", "memoryview",
})
_MAX_CODE_CHARS = 12_000
_MAX_STDOUT_CHARS = 8_000


def _validate_sandbox_ast(code: str) -> None:
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        raise SidecarError("sandbox_syntax_error", f"SyntaxError: {exc.msg} (line {exc.lineno})") from exc
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".", 1)[0]
                if root not in _ALLOWED_IMPORTS:
                    raise SidecarError("sandbox_forbidden", f"Import of {alias.name!r} is not allowed in the sandbox.")
        elif isinstance(node, ast.ImportFrom):
            root = (node.module or "").split(".", 1)[0]
            if node.level != 0 or root not in _ALLOWED_IMPORTS:
                raise SidecarError("sandbox_forbidden", f"Import from {node.module!r} is not allowed in the sandbox.")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__") and node.attr.endswith("__"):
                raise SidecarError("sandbox_forbidden", f"Access to {node.attr!r} is not allowed in the sandbox.")
        elif isinstance(node, ast.Name):
            if node.id in _FORBIDDEN_NAMES or (node.id.startswith("__") and node.id.endswith("__")):
                raise SidecarError("sandbox_forbidden", f"Name {node.id!r} is not allowed in the sandbox.")


_SANDBOX_RUNNER = r"""
import ast, contextlib, io, json, math, sys

ALLOWED = {"math", "cmath", "statistics", "fractions", "decimal", "itertools", "functools", "operator", "numpy", "sympy"}

def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    root = str(name).split(".", 1)[0]
    if level != 0 or root not in ALLOWED:
        raise ImportError(f"Module {name!r} is not permitted in the ephemeral sandbox.")
    return __import__(name, globals, locals, fromlist, level)

SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bin": bin, "bool": bool, "complex": complex,
    "dict": dict, "divmod": divmod, "enumerate": enumerate, "filter": filter, "float": float,
    "format": format, "frozenset": frozenset, "hex": hex, "int": int, "isinstance": isinstance,
    "len": len, "list": list, "map": map, "max": max, "min": min, "oct": oct, "pow": pow,
    "print": print, "range": range, "repr": repr, "reversed": reversed, "round": round,
    "set": set, "slice": slice, "sorted": sorted, "str": str, "sum": sum, "tuple": tuple, "zip": zip,
    "__import__": _safe_import,
}

payload = json.loads(sys.stdin.read())
code = payload["code"]
env = {"__builtins__": SAFE_BUILTINS, "math": math}
try:
    import numpy as np
    env["np"] = np
    env["numpy"] = np
except Exception:
    pass
try:
    import sympy as sp
    env["sp"] = sp
    env["sympy"] = sp
except Exception:
    pass

stdout_buf = io.StringIO()
stderr_buf = io.StringIO()
result_repr = None
ok = True
error = None

try:
    tree = ast.parse(code, mode="exec")
    last_expr = None
    if tree.body and isinstance(tree.body[-1], ast.Expr):
        last_expr = ast.Expression(tree.body.pop().value)
    with contextlib.redirect_stdout(stdout_buf), contextlib.redirect_stderr(stderr_buf):
        if tree.body:
            exec(compile(tree, "<sandbox>", "exec"), env, env)
        if last_expr is not None:
            val = eval(compile(last_expr, "<sandbox>", "eval"), env, env)
            if val is not None:
                result_repr = repr(val)[:4000]
except Exception as exc:
    ok = False
    error = f"{type(exc).__name__}: {exc}"

variables = {}
skip = {"__builtins__", "math", "np", "numpy", "sp", "sympy"}
for k, v in env.items():
    if k in skip or k.startswith("_") or callable(v):
        continue
    if type(v).__name__ == "module":
        continue
    try:
        variables[k] = repr(v)[:200]
    except Exception:
        pass

print(json.dumps({
    "ok": ok,
    "stdout": stdout_buf.getvalue()[:8000],
    "stderr": stderr_buf.getvalue()[:4000],
    "result_repr": result_repr,
    "variables": variables,
    "error": error,
}))
"""


def eval_sandbox_code(code: str, *, timeout_seconds: float = 3.0) -> dict[str, Any]:
    """Safely evaluate bounded local Python / NumPy / SymPy code in an isolated subprocess."""

    if len(code) > _MAX_CODE_CHARS:
        raise SidecarError("sandbox_too_large", f"Sandbox code exceeds {_MAX_CODE_CHARS} characters.")
    _validate_sandbox_ast(code)
    started = time.monotonic()
    try:
        proc = subprocess.run(
            [sys.executable, "-c", _SANDBOX_RUNNER],
            input=json.dumps({"code": code}),
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "stdout": "",
            "stderr": "",
            "result_repr": None,
            "variables": {},
            "error": f"Execution timed out after {timeout_seconds:.1f}s.",
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
    elapsed_ms = int((time.monotonic() - started) * 1000)
    if proc.returncode != 0 or not proc.stdout.strip():
        return {
            "ok": False,
            "stdout": "",
            "stderr": proc.stderr[:2000],
            "result_repr": None,
            "variables": {},
            "error": proc.stderr.strip()[:500] or f"Sandbox exited with code {proc.returncode}.",
            "elapsed_ms": elapsed_ms,
        }
    try:
        parsed = json.loads(proc.stdout.splitlines()[-1])
    except json.JSONDecodeError:
        return {
            "ok": False,
            "stdout": proc.stdout[:_MAX_STDOUT_CHARS],
            "stderr": proc.stderr[:2000],
            "result_repr": None,
            "variables": {},
            "error": "Could not decode sandbox output.",
            "elapsed_ms": elapsed_ms,
        }
    parsed["elapsed_ms"] = elapsed_ms
    return parsed


class SandboxEvalInput(ParamsModel):
    code: str = Field(min_length=1, max_length=_MAX_CODE_CHARS)
    timeout_seconds: float = Field(default=3.0, ge=0.2, le=5.0)


@method("notebook.sandbox.eval", SandboxEvalInput)
def notebook_sandbox_eval_handler(ctx: SidecarContext, params: SandboxEvalInput) -> dict[str, Any]:
    """Transient bounded local Python/NumPy/SymPy evaluation for the ``alt+shift+x`` ephemeral sandbox."""

    del ctx  # Ephemeral sandbox writes nothing to the vault
    out = eval_sandbox_code(params.code, timeout_seconds=params.timeout_seconds)
    out["variables"] = Verbatim(out.get("variables") or {})
    return versioned(out)


__all__ = [
    "PADS_V3_PHONE_RPCS",
    "PADS_V3_RPCS",
    "eval_sandbox_code",
]
