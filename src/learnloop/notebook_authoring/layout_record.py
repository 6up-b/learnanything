"""A layout run's record and the checks that read it (spec §11.5 layer 1: the layout lint).

A layout run is a run (``run_record``) whose frame was a browser page: after each state settled, every cell was
scrolled into view and measured by ``layout_probe.PROBE``. This module joins those measurements with the run record,
by state (``locked#0``, ``released#0``, …) and by cell (the run record's names, in file order, matched with the
page's ``data-cell-name`` containers by position), and holds the checks.

Each check is a pure function over the record in :data:`LAYOUT_CHECKS`, with one deliberate break in the harness
self-test (``tests/test_notebook_layout.py``) and one broken cell in the browser self-test's fixture notebook
(``tests/notebook_layout_helpers.py``); a check without both fails the build. The checks are pass/fail with no
tunable threshold: the only number is :data:`RENDER_TOLERANCE_PX`, a rendering tolerance. Placement (how much
narrower than its cell an output is, how far off-center) waits on two owner-set values in
:data:`PRESENTATION_SETTINGS`; while a value is unset the check reports the measurements and never fails.

A candidate whose element (or a box round it) matches a registered exception in :data:`LAYOUT_EXCEPTIONS` is kept in
the record as excepted and is not a finding. None of this limits what an author may build.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from hashlib import sha256
from typing import Any

from learnloop.notebook_authoring import layout_probe
from learnloop.notebook_authoring.run_record import COMPLETED, Finding, _finding

SCHEMA = 'notebook-layout-record-v1'
#: Which sessions' states are measured: the first (locked, then released). The second locked pass exists so the run
#: check can compare outputs across fresh sessions; its page shows the same outputs, so measuring it again would
#: only repeat every finding.
MEASURED_PASSES = (0,)

# keep (rendering tolerance, not a judgment): a layout's boxes are placed in fractions of a pixel while scrollWidth
# and clientWidth are whole pixels rounded separately, and two inline fragments that touch can share a fraction of a
# pixel; one pixel of difference is rounding. Anything past it is content past its box.
RENDER_TOLERANCE_PX = 1.0

#: keep (owner-set presentation values, spec §11.5; not yet given). Each is a distance in CSS px against the cell's
#: output area at the measured viewport. None means unset: the placement check measures and reports every cell's
#: numbers and fails nothing. No default is invented here.
PRESENTATION_SETTINGS: dict[str, dict[str, Any]] = {
    'narrow_output_px': {'value': None, 'meaning': 'an output this many px or more narrower than its cell is '
                                                   '"much narrower" (the cell width minus the painted extent)'},
    'off_center_px': {'value': None, 'meaning': 'an output whose centre is this many px or more from its cell\'s '
                                                'centre is "off-center" (half the left gap minus the right gap)'},
}

#: Known false positives, one declarative entry per widget behaviour (like ``TOOL_NOTES``): a CSS selector matched
#: against a candidate's element and every box round it, the checks it applies to, and why the layout is meant.
LAYOUT_EXCEPTIONS: dict[str, dict[str, Any]] = {
    'collapsed-details': {
        'selector': 'details:not([open]) > :not(summary)',
        'checks': ['overlap', 'clipped_text', 'overflow', 'svg_text', 'katex_display', 'palette'],
        'why': 'A closed <details> shows only its summary; what it holds is not on screen.'},
    'FormulaAnimation-off-stage-steps': {
        # The widget writes each step's opacity inline: 1 on the current step, less on the others.
        'selector': '.formula-animation__slot:not([style*="opacity: 1"])',
        'checks': ['overlap', 'clipped_text', 'overflow', 'katex_display'],
        'why': "FormulaAnimation keeps every step on its stage and slides the ones not shown off it, dimmed or "
               "transparent; the current step is still checked."},
}


def probe_args() -> dict[str, Any]:
    """What the browser driver passes the probe with every ``op``."""

    return {'tolerance': RENDER_TOLERANCE_PX, 'limit': layout_probe.CANDIDATES_PER_KIND,
            'exceptions': {name: {'selector': entry['selector'], 'checks': list(entry['checks'])}
                           for name, entry in sorted(LAYOUT_EXCEPTIONS.items())}}


def probe_sha256() -> str:
    return sha256(layout_probe.PROBE.encode('utf-8')).hexdigest()


def build_layout(states: Sequence[dict[str, Any]], run_record: dict[str, Any]) -> dict[str, Any]:
    """The layout record: each recorded state's ``observed`` page measurement, keyed by the run record's state labels
    and cell names."""

    names = [cell['name'] for cell in run_record['cells']]
    rows = []
    for state in states:
        if state['pass_index'] not in MEASURED_PASSES:
            continue
        observed = state.get('observed')
        row: dict[str, Any] = {'state': state['state'], 'pass': state['pass_index'], 'outcome': state['outcome'],
                               'measured': isinstance(observed, dict) and 'cells' in observed,
                               'error': observed.get('error') if isinstance(observed, dict) else None}
        if row['measured']:
            # marimo's page marks a cell that defines one reusable function or class with a "*" round its name, and
            # marimo's own lookups compare names with it stripped.
            page_cells = [str(cell.get('cell')).strip('*') for cell in observed['cells']]
            row.update(page=observed.get('page') or {}, settled=bool(observed.get('settled')),
                       refused_origins=list(observed.get('refused_origins') or ()),
                       console_errors=int(observed.get('console_errors') or 0), page_cells=page_cells,
                       cells=[{**cell, 'index': index, 'cell': name}
                              for index, (name, cell) in enumerate(zip(names, observed['cells'], strict=False))])
        rows.append(row)
    return {'schema': SCHEMA, 'activity_sha256': run_record['activity_sha256'],
            'notebook_pins': run_record['notebook_pins'], 'probe_sha256': probe_sha256(),
            'viewport': dict(layout_probe.VIEWPORT), 'tolerance_px': RENDER_TOLERANCE_PX,
            'measured_passes': list(MEASURED_PASSES),
            'presentation': {name: entry['value'] for name, entry in PRESENTATION_SETTINGS.items()},
            'exceptions': {name: {'selector': entry['selector'], 'checks': list(entry['checks'])}
                           for name, entry in sorted(LAYOUT_EXCEPTIONS.items())},
            'cells': names, 'states': rows}


# -- the checks ------------------------------------------------------------------------------------------------------

def _label(state: dict[str, Any]) -> str:
    return f"{state['state']}#{state['pass']}"


def _measured(record: dict[str, Any]) -> list[dict[str, Any]]:
    return [s for s in record['states'] if s['measured']]


def _kept(candidates: Sequence[dict[str, Any]], check: str) -> list[dict[str, Any]]:
    """The candidates no registered exception for ``check`` covers."""

    return [c for c in candidates
            if not any(check in LAYOUT_EXCEPTIONS.get(name, {}).get('checks', ()) for name in c.get('excepted_by', ()))]


def _past(candidate: dict[str, Any]) -> bool:
    return max(candidate.get('x', 0), candidate.get('y', 0)) > RENDER_TOLERANCE_PX


def check_measured(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Every state that completed was measured, cell for cell, on a quiet page: the page showed the revision's
    cells, in its order, found each one, and was settled (no request in flight, fonts loaded, finite animations
    done) before each cell was measured. A measurement taken on a page still rendering may miss what it is for."""

    findings = []
    for s in record['states']:
        if s['outcome'] != COMPLETED:
            continue
        if not s['measured']:
            findings.append(_finding('layout_incomplete', f"The {_label(s)} state was not measured: "
                                     f"{s.get('error') or 'no measurement'}.", state=_label(s)))
            continue
        if s['page_cells'] != record['cells']:
            findings.append(_finding('layout_incomplete', f"The {_label(s)} page showed cells {s['page_cells']}, not "
                                     f"the revision's {record['cells']}.", state=_label(s)))
        missing = [c['cell'] for c in s['cells'] if not c.get('found')]
        if missing:
            findings.append(_finding('layout_incomplete', f"The {_label(s)} page had no box for "
                                     + ', '.join(missing) + '.', cells=missing, state=_label(s)))
        unsettled = [c['cell'] for c in s['cells'] if c.get('found') and not c.get('settled')]
        if unsettled or not s.get('settled'):
            findings.append(_finding('layout_incomplete', f"The {_label(s)} page was not quiet when "
                                     + (', '.join(unsettled) if unsettled else 'it was first measured')
                                     + ' was measured.', cells=unsettled, state=_label(s)))
    return findings


def _per_candidate(kind: str, list_name: str, check: str, message: Callable[[dict[str, Any], dict[str, Any]], str]
                   ) -> Callable[[dict[str, Any], dict[str, Any]], list[Finding]]:
    def run(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
        findings = []
        for s in _measured(record):
            for cell in s['cells']:
                kept = [c for c in _kept(cell.get(list_name) or (), check) if _past(c)]
                if kept:
                    findings.append(_finding(kind, f"Cell {cell['cell']} in the {_label(s)} state: "
                                             + '; '.join(message(cell, c) for c in kept[:3])
                                             + (f' (and {len(kept) - 3} more)' if len(kept) > 3 else '') + '.',
                                             cells=[cell['cell']], index=cell['index'], state=_label(s),
                                             candidates=kept))
        return findings
    return run


check_overlap = _per_candidate(
    'text_overlap', 'overlaps', 'overlap',
    lambda cell, c: f"text in {c['a']} overlaps text in {c['b']} by {c['x']:g} x {c['y']:g} px")
check_overlap.__doc__ = 'No two lines of text from different layout groups in one cell overlap.'

check_clipped_text = _per_candidate(
    'text_clipped', 'clipped_text', 'clipped_text',
    lambda cell, c: f"text in {c['el']} runs {c['x']:g} px across, {c['y']:g} px down past {c['by']}, which clips it")
check_clipped_text.__doc__ = 'No line of text is cut off by a box that clips its overflow, or by the page edge.'

check_overflow = _per_candidate(
    'content_overflow', 'overflow', 'overflow',
    lambda cell, c: f"{c['el']} holds {c['scroll'][0]} x {c['scroll'][1]} px of content in a "
                    f"{c['client'][0]} x {c['client'][1]} px box")
check_overflow.__doc__ = ('No output area shows text or painted boxes past its edges, and no box inside it that '
                          'clips its overflow holds more than it shows (scrollWidth > clientWidth).')

check_svg_text = _per_candidate(
    'svg_text_outside', 'svg_text', 'svg_text',
    lambda cell, c: f"{c['el']} lies {c['x']:g} px across, {c['y']:g} px down past its viewBox")
check_svg_text.__doc__ = 'No SVG text lies past its viewBox.'

check_katex_display = _per_candidate(
    'display_math_cut_off', 'katex', 'katex_display',
    lambda cell, c: f"display math is cut off by {c['by']}: {c['x']:g} px across, {c['y']:g} px down not visible")
check_katex_display.__doc__ = ('All of every KaTeX display is visible at once: inside its own box across, and inside '
                               'every box round it that scrolls or clips (owner rule: clipped math fails).')


def check_palette(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Every opaque background in a cell's output is one of the page's own colours (its root's custom properties and
    its page background), compared as the engine paints them (8-bit sRGB)."""

    findings = []
    for s in _measured(record):
        palette = set((s.get('page') or {}).get('palette') or ())
        for cell in s['cells']:
            off = [c for c in _kept(cell.get('backgrounds') or (), 'palette') if c['colour'] not in palette]
            if off:
                findings.append(_finding('off_palette', f"Cell {cell['cell']} in the {_label(s)} state paints "
                                         + '; '.join(f"rgb({c['colour']}) on {c['elements']} box(es), first "
                                                     f"{c['first']}" for c in off[:3])
                                         + ', not a colour of the page.', cells=[cell['cell']],
                                         index=cell['index'], state=_label(s), candidates=off))
    return findings


def placements(record: dict[str, Any]) -> list[dict[str, Any]]:
    """Every measured non-empty cell's placement numbers, for the record and the owner's choice of the two values."""

    rows = []
    for s in _measured(record):
        for cell in s['cells']:
            p = cell.get('placement') or {}
            if not cell.get('found') or p.get('empty', True):
                continue
            rows.append({'state': _label(s), 'cell': cell['cell'], 'index': cell['index'], 'box_width': p['box'][2],
                         'content_width': p['content'][2], 'narrower_by': p['narrower_by'],
                         'off_center': p['off_center'], 'prose_only': bool(p.get('prose_only'))})
    return rows


def check_placement(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """Outputs are not much narrower than their cell, nor off-center, by the owner's two values; with a value unset
    this checks nothing (the numbers are in the record's advisories)."""

    narrow = (record.get('presentation') or {}).get('narrow_output_px')
    off = (record.get('presentation') or {}).get('off_center_px')
    findings = []
    for row in placements(record):
        if narrow is not None and row['narrower_by'] >= narrow:
            findings.append(_finding('narrow_output', f"Cell {row['cell']} in the {row['state']} state: its output is "
                                     f"{row['narrower_by']:g} px narrower than the cell.", cells=[row['cell']],
                                     index=row['index'], state=row['state']))
        if off is not None and abs(row['off_center']) >= off:
            findings.append(_finding('off_center', f"Cell {row['cell']} in the {row['state']} state: its output sits "
                                     f"{row['off_center']:g} px off the cell's centre.", cells=[row['cell']],
                                     index=row['index'], state=row['state']))
    return findings


def check_bound(record: dict[str, Any], context: dict[str, Any]) -> list[Finding]:
    """The layout record is of this artifact, on these pins, measured by this probe."""

    findings = []
    if record.get('schema') != SCHEMA:
        findings.append(_finding('stale_layout', f"The layout record's schema is {record.get('schema')!r}, not "
                                 f"{SCHEMA}."))
    if record.get('activity_sha256') != context['activity_sha256']:
        findings.append(_finding('stale_layout', 'The layout record is of other notebook bytes than the artifact.'))
    if record.get('notebook_pins') != context['notebook_pins']:
        findings.append(_finding('stale_layout', 'The layout record ran on other notebook pins than the installed '
                                 'ones.'))
    if record.get('probe_sha256') != probe_sha256():
        findings.append(_finding('stale_layout', 'The layout record was measured by another probe than this one.'))
    return findings


#: Every check a layout record passes through: one entry each, one record break and one broken cell each.
LAYOUT_CHECKS: dict[str, Callable[[dict[str, Any], dict[str, Any]], list[Finding]]] = {
    'measured': check_measured,
    'overlap': check_overlap,
    'clipped_text': check_clipped_text,
    'overflow': check_overflow,
    'svg_text': check_svg_text,
    'katex_display': check_katex_display,
    'palette': check_palette,
    'placement': check_placement,
    'bound': check_bound,
}


def layout_findings(record: dict[str, Any], *, artifact: bytes, pins: dict[str, str]) -> list[Finding]:
    context = {'activity_sha256': sha256(artifact).hexdigest(), 'notebook_pins': dict(pins)}
    findings = []
    for name, check in LAYOUT_CHECKS.items():
        findings.extend({**finding, 'check': f'layout.{name}'} for finding in check(record, context))
    return findings


def excepted(record: dict[str, Any]) -> list[dict[str, Any]]:
    """The candidates a registered exception covered, so a reader can see what was not counted and why."""

    lists = {'overlaps': 'overlap', 'clipped_text': 'clipped_text', 'overflow': 'overflow', 'svg_text': 'svg_text',
             'katex': 'katex_display', 'backgrounds': 'palette'}
    rows = []
    for s in _measured(record):
        for cell in s['cells']:
            # Set aside in the page, before its cap (the probe's ``excepted``), or by the checks here.
            rows += [{'state': _label(s), 'cell': cell['cell'], 'check': row['check'], 'exceptions': row['exceptions']}
                     for row in cell.get('excepted') or ()]
            for list_name, check in lists.items():
                for candidate in cell.get(list_name) or ():
                    if candidate not in _kept([candidate], check):
                        rows.append({'state': _label(s), 'cell': cell['cell'], 'check': check,
                                     'exceptions': candidate['excepted_by']})
    return rows
