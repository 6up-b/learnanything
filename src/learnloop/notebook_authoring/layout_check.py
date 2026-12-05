"""Run one notebook revision with a browser page as its frame and lint the rendered layout:
``learnloop notebook check PATH --scope layout`` (spec §11.5 layer 1).

Like the run check, the harness never starts a server or a browser: the caller hands it ``run``, which runs the
bytes in the sandbox with a browser page as the session's frame and returns the states with each one's page
measurement (``observed``). The report holds the run record and its findings too, since a layout is only as good as
the run it shows.
"""
from __future__ import annotations

from pathlib import Path
from statistics import median
from typing import Any

from learnloop.notebook_authoring.check import _output_directory, write_reports
from learnloop.notebook_authoring.contract_check import _read
from learnloop.notebook_authoring.dependencies import notebook_pins
from learnloop.notebook_authoring.layout_record import (PRESENTATION_SETTINGS, build_layout, excepted,
                                                        layout_findings, placements)
from learnloop.notebook_authoring.run_check import Runner, run_and_record
from learnloop.notebook_authoring.scratch import directory_fd

REPORT_FILES = ('layout.json', 'layout.txt')


def record_layout(source: bytes, *, run: Runner, limits: dict[str, Any], state_seconds: float) -> dict[str, Any]:
    result, states = run_and_record(source, run=run, limits=limits, state_seconds=state_seconds)
    layout = build_layout(states, result['record'])
    findings = layout_findings(layout, artifact=source, pins=notebook_pins())
    rows = placements(layout)
    return {**result, 'layout': layout, 'layout_findings': findings, 'excepted': excepted(layout),
            'placements': rows, 'placement_summary': placement_summary(rows)}


def placement_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The distributions the owner's two values would cut, split by prose-only cells and the rest."""

    def spread(values: list[float]) -> dict[str, Any] | None:
        return ({'n': len(values), 'min': min(values), 'median': median(values), 'max': max(values)}
                if values else None)

    return {kind: {'narrower_by': spread([r['narrower_by'] for r in rows if r['prose_only'] == prose]),
                   'off_center_abs': spread([abs(r['off_center']) for r in rows if r['prose_only'] == prose])}
            for kind, prose in (('prose_only', True), ('other', False))}


def summarize(result: dict[str, Any]) -> str:
    layout, run_findings, findings = result['layout'], result['findings'], result['layout_findings']
    measured = [s for s in layout['states'] if s['measured']]
    lines = [f"Layout {'failed' if run_findings or findings else 'passed'}; {len(layout['cells'])} cells; "
             f"{len(measured)} of {len(layout['states'])} states measured at {layout['viewport']['width']} x "
             f"{layout['viewport']['height']} px; {len(findings)} layout findings, {len(run_findings)} run findings."]
    for state in layout['states']:
        if state['measured'] and state['refused_origins']:
            lines.append(f"  {state['state']}#{state['pass']}: requests refused to "
                         + ', '.join(state['refused_origins']))
    lines += [f"  - [{finding['kind']}] {finding['message']}" for finding in run_findings + findings]
    if result['excepted']:
        lines.append(f"  {len(result['excepted'])} candidates covered by registered exceptions (see layout.json).")
    unset = [name for name, entry in PRESENTATION_SETTINGS.items() if entry['value'] is None]
    if unset:
        lines.append('  Placement is measured, not judged: ' + ', '.join(unset) + ' not set by the owner.')
        for kind, spreads in result['placement_summary'].items():
            for measure, spread in spreads.items():
                if spread:
                    lines.append(f"    {kind} {measure}: n={spread['n']}, min {spread['min']:g}, median "
                                 f"{spread['median']:g}, max {spread['max']:g} px")
    lines.append('Review incomplete: execution and layout lint only, no visual or teaching review; not acceptance.')
    return '\n'.join(lines) + '\n'


def check_layout(path: Path, out: Path, *, run: Runner, limits: dict[str, Any],
                 state_seconds: float) -> tuple[dict[str, Any], str]:
    if path.suffix != '.py':
        raise ValueError('The layout check takes a marimo .py notebook.')
    with directory_fd(path.parent) as directory:
        source = _read(directory, path.name)
    assert source is not None
    # A refused output is said before the sandbox or the browser starts.
    with _output_directory(out, REPORT_FILES):
        pass
    result = record_layout(source, run=run, limits=limits, state_seconds=state_seconds)
    failed = bool(result['findings'] or result['layout_findings'])
    report = {'scope': 'layout', **result, 'findings': result['findings'] + result['layout_findings'],
              'run_findings': result['findings'], 'layout_status': 'failed' if failed else 'passed',
              'execution_performed': True, 'review_layers_performed': ['layout'], 'review_status': 'incomplete',
              'accepted': False}
    summary = summarize(result)
    write_reports(out, 'layout', report, summary)
    return report, summary
