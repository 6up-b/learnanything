---
title: "learnloop_sidecar.handlers.pads_v3"
type: "module-reference"
status: "current"
refactor_status: "ACTIVE"
version: "1.0.0"
source_path: "src/learnloop_sidecar/handlers/pads_v3.py"
source_paths:
  - "src/learnloop_sidecar/handlers/pads_v3.py"
generated: true
generated_at: "2026-11-02"
package: "learnloop_sidecar.handlers"
layer: "adapter"
concepts:
  - "Architecture Overview"
workflows:
  - "Initialize a Vault"
  - "Start a Learning Cycle"
  - "Import Canonical Sources"
  - "Process Model Output"
  - "Inspect Persistent State"
aliases:
  - "learnloop_sidecar.handlers.pads_v3 module"
  - "src/learnloop_sidecar/handlers/pads_v3.py"
tags:
  - "docs/module"
  - "architecture/reference"
  - "refactor/active"
  - "layer/adapter"
  - "package/learnloop-sidecar-handlers"
---

# `learnloop_sidecar.handlers.pads_v3`

> [!info] Generated source reference
> Facts in this note are generated from the Python AST and repository tests, at the commit in [[Reference/_generated|Generated Reference Provenance]]. Purpose and change guidance are conservative inferences from those facts. Regenerate with `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_generate.py`; do not hand-edit generated sections.

Up: [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] · Root: [[Module Catalog]] · Jump to [[#Public API|API]], [[#Who imports or calls it|callers]], [[#Tests that define behavior|tests]], or [[#Modification guidance|change guidance]].

## Why this module exists

`learnloop_sidecar.handlers.pads_v3` exists within [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] to own the behavior summarized by its module contract: Reader Workbench v3 scratchpad & craft RPCs (WB3 WC1–WC6, spec §4, §9).

The authoritative system-level explanation remains in [[Architecture Overview]]; this note records where this source module participates rather than restating those concepts.

^module-purpose

## Source facts

| Fact | Value |
|---|---|
| Source | [src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py) |
| Source lines | 694 |
| Owning package | [[Reference/Modules/learnloop_sidecar/handlers/_package|learnloop_sidecar.handlers]] |
| Architecture layer | `adapter` |
| Refactor status | `ACTIVE` |

## Public API

- `class CompareTableCreateInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 85)
- `class CompareTableAddSourceInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 96)
- `class CompareTableAddRowInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 108)
- `class CompareTableRefreshCellInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 120)
- `pad_compare_table_create_handler(ctx: SidecarContext, params: CompareTableCreateInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 131)
- `pad_compare_table_add_source_handler(ctx: SidecarContext, params: CompareTableAddSourceInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 152)
- `pad_compare_table_add_row_handler(ctx: SidecarContext, params: CompareTableAddRowInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 174)
- `pad_compare_table_refresh_cell_handler(ctx: SidecarContext, params: CompareTableRefreshCellInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 195)
- `class SpokenTranscribeInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 224)
- `pad_spoken_transcribe_handler(ctx: SidecarContext, params: SpokenTranscribeInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 240)
- `class PadExportInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 276)
- `pad_export_markdown_handler(ctx: SidecarContext, params: PadExportInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 282)
- `class PadSyncCreateInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 296)
- `class PadSyncUnlinkInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 306)
- `pad_sync_create_handler(ctx: SidecarContext, params: PadSyncCreateInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 314)
- `pad_sync_unlink_handler(ctx: SidecarContext, params: PadSyncUnlinkInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 333)
- `class PadLensListInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 351)
- `class PadLensStageInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 355)
- `class PadLensSaveInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 362)
- `class PadLensDetectInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 370)
- `pad_lens_list_handler(ctx: SidecarContext, params: PadLensListInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 376)
- `pad_lens_save_handler(ctx: SidecarContext, params: PadLensSaveInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 383)
- `pad_lens_detect_patterns_handler(ctx: SidecarContext, params: PadLensDetectInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 400)
- `class SalienceDropInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 413)
- `class SalienceListInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 425)
- `class SaliencePromoteInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 432)
- `pad_salience_drop_handler(ctx: SidecarContext, params: SalienceDropInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 444)
- `pad_salience_list_handler(ctx: SidecarContext, params: SalienceListInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 462)
- `pad_salience_promote_handler(ctx: SidecarContext, params: SaliencePromoteInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 475)
- `eval_sandbox_code(code: str, *, timeout_seconds: float=3.0) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 622) — Safely evaluate bounded local Python / NumPy / SymPy code in an isolated subprocess.
- `class SandboxEvalInput(ParamsModel)` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 675)
- `notebook_sandbox_eval_handler(ctx: SidecarContext, params: SandboxEvalInput) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 681) — Transient bounded local Python/NumPy/SymPy evaluation for the ``alt+shift+x`` ephemeral sandbox.

### Module constants

- `LOG` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 40)
- `PADS_V3_RPCS` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 42)
- `PADS_V3_PHONE_RPCS` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 60)
- `_ALLOWED_IMPORTS` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 505)
- `_FORBIDDEN_NAMES` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 509)
- `_MAX_CODE_CHARS` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 513)
- `_MAX_STDOUT_CHARS` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 514)
- `_SANDBOX_RUNNER` ([src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 540)

### Explicit exports

`__all__` declares:

- `PADS_V3_PHONE_RPCS`
- `PADS_V3_RPCS`
- `eval_sandbox_code`

## Internal implementation anchors

- `_settle_if_open(ctx: SidecarContext, vault: Any, repository: Any, block_ids: list[str]) -> None` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 63)
- `_table_reply(repository: Any, out: dict[str, Any]) -> dict[str, Any]` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 75)
- `_validate_sandbox_ast(code: str) -> None` ([source](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py), line 517)

## Who imports or calls it

> [!note] Static evidence boundary
> “Calls” below means a direct call through a statically imported name that the AST can resolve. Registry, entry-point, reflection, and string-based dispatch can add runtime consumers.

- [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]] — imports `module`

## Dependencies

### LearnLoop dependencies

- [[Reference/Modules/learnloop/desks/protocol|learnloop.desks.protocol]] — imports `ProtocolError`
- [[Reference/Modules/learnloop/pads/blocks|learnloop.pads.blocks]] — imports `PadNotFound`
- [[Reference/Modules/learnloop/pads/compare_table|learnloop.pads.compare_table]] — imports `module`; calls `add_row`, `add_source`, `create_from_compare`, `refresh_cell`, `veiled_for_open_check`
- [[Reference/Modules/learnloop/pads/emission|learnloop.pads.emission]] — imports `module`; calls `settle_blocks`
- [[Reference/Modules/learnloop/pads/export|learnloop.pads.export]] — imports `module`; calls `export_distilled_pad`
- [[Reference/Modules/learnloop/pads/lenses|learnloop.pads.lenses]] — imports `module`; calls `detect_repeated_patterns`, `list_lenses`, `save_lens`
- [[Reference/Modules/learnloop/pads/salience|learnloop.pads.salience]] — imports `module`; calls `dismiss_salience_mark`, `drop_salience_mark`, `list_session_salience_marks`, `promote_salience_to_carried`, `promote_salience_to_pad`
- [[Reference/Modules/learnloop/pads/speech|learnloop.pads.speech]] — imports `module`; calls `transcribe_to_spoken_block`
- [[Reference/Modules/learnloop/pads/sync|learnloop.pads.sync]] — imports `module`; calls `create_synced_ref`, `unlink_sync`
- [[Reference/Modules/learnloop_sidecar/check_hold|learnloop_sidecar.check_hold]] — imports `open_check`; calls `open_check`
- [[Reference/Modules/learnloop_sidecar/context|learnloop_sidecar.context]] — imports `SidecarContext`
- [[Reference/Modules/learnloop_sidecar/dto|learnloop_sidecar.dto]] — imports `ParamsModel`, `Verbatim`, `versioned`; calls `Verbatim`, `versioned`
- [[Reference/Modules/learnloop_sidecar/errors|learnloop_sidecar.errors]] — imports `SidecarError`; calls `SidecarError`
- [[Reference/Modules/learnloop_sidecar/handlers/desks|learnloop_sidecar.handlers.desks]] — imports `protocol_error`; calls `protocol_error`
- [[Reference/Modules/learnloop_sidecar/registry|learnloop_sidecar.registry]] — imports `method`; calls `method`

### Platform and third-party dependencies

- Standard library: `__future__`, `ast`, `base64`, `json`, `logging`, `subprocess`, `sys`, `time`, `typing`
- Third party: `pydantic`

## Larger workflow participation

Use this module in context through:

- [[Initialize a Vault]]
- [[Start a Learning Cycle]]
- [[Import Canonical Sources]]
- [[Process Model Output]]
- [[Inspect Persistent State]]

Static participation evidence comes from [[Reference/Modules/learnloop_sidecar/handlers/__init__|learnloop_sidecar.handlers]].

The workflow notes own end-to-end sequencing; this reference owns only the module-level source map, contracts, and change surface.

## Tests that define behavior

- [tests/test_wb3_pads_craft.py](../../../../../../tests/test_wb3_pads_craft.py) — direct import
  - `test_sandbox_eval_and_rpc_exports`

## Modification guidance

- Change request/response adaptation or presentation here. Put reusable learning policy in its domain package, not in the adapter.
- Run the directly importing tests below, then the architecture/import-linter checks when imports or public ownership change.
- Treat `__all__` as an intentional compatibility surface and update consumers and documentation when it changes.

### Regeneration and review checklist

1. Modify [src/learnloop_sidecar/handlers/pads_v3.py](../../../../../../src/learnloop_sidecar/handlers/pads_v3.py) and its owning tests.
2. Regenerate [[Module Catalog]] so imports, symbols, source provenance, and test anchors remain current.
3. Run `.venv/bin/python docs/learnloop-architecture-vault/_scripts/module_validate.py`.
4. If ownership or workflow behavior changed, update the linked canonical concept or workflow note—not a duplicate explanation here.
