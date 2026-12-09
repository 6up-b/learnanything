"""Run one notebook revision in the sandbox and report what ran: ``learnloop notebook check PATH --scope run``.

The harness never starts a server itself: the caller hands it ``run``, which runs the bytes headlessly in the
notebook runtime's sandbox and returns its states as mappings (the CLI adapter passes the runtime's headless runner;
tests pass recorded states). So this package keeps no import of the runtime, and verification reads artifacts only.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from hashlib import sha256
from pathlib import Path
from typing import Any

from learnloop.notebook_authoring.check import _output_directory, write_reports
from learnloop.notebook_authoring.contract_check import _read
from learnloop.notebook_authoring.dependencies import notebook_pins
from learnloop.notebook_authoring.marimo_adapter import generate, inspect_cells
from learnloop.notebook_authoring.run_record import (LOCKED_PASSES, build_record, run_findings,
                                                     volatile_patterns)
from learnloop.notebook_authoring.scratch import directory_fd
from learnloop.notebook_authoring.tool_notes import TOOL_NOTES

#: ``run(source, held=[names], locked_passes=n, state_seconds=s)`` -> the recorded states, as mappings.
Runner = Callable[..., Sequence[dict[str, Any]]]
REPORT_FILES = ('run.json', 'run.txt')


def record_run(source: bytes, *, run: Runner, limits: dict[str, Any], state_seconds: float) -> dict[str, Any]:
    """The record and findings of one revision: parsed with the pinned parser (never imported), run through
    ``run``, checked by every entry of ``RUN_CHECKS``."""

    return run_and_record(source, run=run, limits=limits, state_seconds=state_seconds)[0]


def run_and_record(source: bytes, *, run: Runner, limits: dict[str, Any],
                   state_seconds: float) -> tuple[dict[str, Any], Sequence[dict[str, Any]]]:
    """:func:`record_run`'s result and the states ``run`` returned (a layout run reads their page measurements)."""

    structure = inspect_cells(source.decode('utf-8'))
    cells = structure['cells']
    held = [cell['name'] for cell in cells if cell.get('options', {}).get('disabled')]
    states = run(source, held=held, locked_passes=LOCKED_PASSES, state_seconds=state_seconds)
    pins = notebook_pins()
    record = build_record(states, artifact=source, structure=cells, pins=pins, limits=limits,
                          state_seconds=state_seconds, volatile=volatile_patterns(TOOL_NOTES))
    return ({'record': record, 'findings': run_findings(record, artifact=source, pins=pins),
             'structure_findings': structure['findings']}, states)


def summarize(result: dict[str, Any]) -> str:
    record, findings = result['record'], result['findings']
    lines = [f"Run {'failed' if findings else 'passed'}; {len(record['cells'])} cells; {len(findings)} findings."]
    for state in record['states']:
        ran = sum(1 for receipt in state['receipts'] if receipt['ran'])
        lines.append(f"  {state['state']}#{state['pass']}: {state['outcome']} in {state['seconds']} s; "
                     f"{ran} cells ran; restarts {state['session'].get('restarts')}")
        lines += [f"    marimo: {notice['title']}: {notice['description']}" for notice in state['notices']]
    lines += [f"  - [{finding['kind']}] {finding['message']}" for finding in findings]
    lines.append('Review incomplete: execution only, no layout, visual or teaching review; not acceptance.')
    return '\n'.join(lines) + '\n'


def check_run(path: Path, out: Path, *, run: Runner, limits: dict[str, Any],
              state_seconds: float) -> tuple[dict[str, Any], str]:
    if path.suffix != '.py':
        raise ValueError('The run check takes a marimo .py notebook.')
    with directory_fd(path.parent) as directory:
        source = _read(directory, path.name)
    assert source is not None
    # A refused output is said before the sandbox starts, not after a run of a minute or more.
    with _output_directory(out, REPORT_FILES):
        pass
    result = record_run(source, run=run, limits=limits, state_seconds=state_seconds)
    report = {'scope': 'run', **result, 'run_status': 'failed' if result['findings'] else 'passed',
              'execution_performed': True, 'review_layers_performed': [], 'review_status': 'incomplete',
              'accepted': False}
    summary = summarize(result)
    write_reports(out, 'run', report, summary)
    return report, summary


def example_source(row: dict[str, Any]) -> str:
    """An example slice (an :mod:`examples` candidate: the focal cell and its ancestors) as a notebook of its own. Cell names are
    by position, since a demo's cells are mostly anonymous."""

    return generate([(f"slice_{cell['id']}", cell['code']) for cell in row['ancestors']])


def execute_example(row: dict[str, Any], *, run: Runner, limits: dict[str, Any],
                    state_seconds: float) -> dict[str, Any]:
    """Run one example slice in the sandbox: its candidate row with ``execution`` set from the run (``passed``
    only when the run has no finding) and the record's digest; ``render`` stays pending until a layout run."""

    try:
        source = example_source(row).encode('utf-8')
    except ValueError as exc:
        return {**row, 'execution': 'failed', 'execution_receipt': {'reason': f'not a notebook: {exc}'}}
    result = record_run(source, run=run, limits=limits, state_seconds=state_seconds)
    receipt = {'activity_sha256': sha256(source).hexdigest(), 'notebook_pins': result['record']['notebook_pins'],
               'findings': [{key: finding[key] for key in ('check', 'kind', 'cells', 'message')}
                            for finding in result['findings']]}
    return {**row, 'execution': 'failed' if result['findings'] else 'passed', 'execution_receipt': receipt}
