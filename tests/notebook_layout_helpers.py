"""The layout check's broken fixture: one cell per check that the check must catch, clean cells it must pass, and
the cells a registered exception covers. The same cell HTML builds a static page shaped like marimo's app view
(``data-cell-name`` containers holding an ``output-area``), so the probe is tested in a browser without a sandbox,
and the notebook runs end to end through the sandbox where one exists. Project-authored; no learner data."""
from __future__ import annotations

import json

#: A long display formula: wider than the workbench frame at any KaTeX size.
LONG_FORMULA = ' + '.join(f'a_{{{i}}} x_{{{i}}}' for i in range(40))
#: Wider than 200 px and narrower than 600 px in KaTeX at the theme's size.
MEDIUM_FORMULA = ' + '.join(f'a_{{{i}}} x_{{{i}}}' for i in range(8))

#: Cells whose output is HTML the static page can hold too: name -> HTML.
HTML_CELLS: dict[str, str] = {
    'overlap_break': '<div style="position:relative;height:48px">'
                     '<span style="position:absolute;left:0;top:0">first label</span>'
                     '<span style="position:absolute;left:24px;top:4px">second label</span></div>',
    'clipped_text_break': '<div style="width:120px;overflow:hidden;white-space:nowrap">'
                          'this line of text is far too long for its narrow box</div>',
    'overflow_break': '<div style="width:120px;height:40px;overflow:hidden">'
                      '<div style="width:400px;height:20px"></div></div>',
    'wide_table_break': '<table><tr>' + '<td>column</td>' * 40 + '</tr></table>',
    'svg_text_break': '<svg viewBox="0 0 100 40" width="200" height="80">'
                      '<text x="60" y="24">a label far past the edge</text></svg>',
    # A square viewBox in a wide SVG is letterboxed: this label is inside the SVG's box but past its viewBox, which
    # only the viewBox's mapping to the screen can tell.
    'svg_letterbox_break': '<svg viewBox="0 0 100 100" width="200" height="80">'
                           '<text x="104" y="50" font-size="10">past</text></svg>',
    'palette_break': '<div style="background:rgb(255, 0, 255);padding:8px">a box the page has no colour for</div>',
    'narrow_box': '<div style="width:80px;height:20px;border:1px solid var(--border)"></div>',
    'offstage_step_excepted': '<div style="position:relative;height:60px">'
                              '<div class="formula-animation__slot" style="opacity: 0.35; position:absolute; top:0; '
                              'left:0">previous step</div>'
                              '<div class="formula-animation__slot" style="opacity: 1; position:absolute; top:6px; '
                              'left:10px">current step</div></div>',
    'clean_html': '<p>Two short lines of plain text,<br>set in the page\'s own colours.</p>',
    # Wide content in a box of its own that scrolls: the presentation default, not an overflow.
    'scrolling_code': '<pre style="overflow-x:auto;margin:0">' + 'a_long_identifier = 1; ' * 30 + '</pre>',
}

#: Each page-measured check -> the cell that breaks it. ``measured`` and ``bound`` are about the record, not a cell;
#: their breaks are record breaks in ``tests/test_notebook_layout.py``. ``placement`` fails only once the owner sets
#: its values, so its break is the narrow box under values the test sets.
BREAKS: dict[str, list[str]] = {
    'overlap': ['overlap_break'],
    'clipped_text': ['clipped_text_break'],
    'overflow': ['overflow_break', 'wide_table_break'],
    'svg_text': ['svg_text_break', 'svg_letterbox_break'],
    'katex_display': ['katex_display_break', 'katex_ancestor_break'],
    'palette': ['palette_break'],
    'placement': ['narrow_box'],
}
#: Cells that must pass every check (the narrow box is clean until placement has values).
CLEAN = ['imports', 'prose', 'math_fits', 'centered', 'clean_html', 'scrolling_code', 'offstage_step_excepted',
         'narrow_box', 'reveal']
#: Cells whose candidates a registered exception covers: cell -> (check, exception).
EXCEPTED = {'offstage_step_excepted': ('overlap', 'FormulaAnimation-off-stage-steps')}


def _cell(name: str, body: str, *, held: bool = False, args: str = 'mo') -> str:
    lines = '\n'.join('    ' + line for line in body.splitlines())
    return f"\n\n@app.cell{'(disabled=True)' if held else ''}\ndef {name}({args}):\n{lines}\n    return\n"


def broken_layout_notebook() -> str:
    cells = ['\n\n@app.cell\ndef imports():\n    import marimo as mo\n    return (mo,)\n',
             _cell('prose', 'mo.md("A clean paragraph of prose, short enough to wrap once or twice in the frame and '
                            'set in the theme\'s own face and colours.")'),
             _cell('math_fits', 'mo.md(r"$$a^2 + b^2 = c^2$$")'),
             _cell('centered', 'mo.center(mo.md("**a centred line**"))')]
    for name, html in HTML_CELLS.items():
        cells.append(_cell(name, f'mo.Html({json.dumps(html)})'))
    cells.append(_cell('katex_display_break', f'mo.md(r"$${LONG_FORMULA}$$")'))
    # Display math that fits its own (wide) box but not the scrolling box round it: only the ancestor check sees it.
    cells.append(_cell('katex_ancestor_break',
                       'mo.Html(\'<div style="width:200px;overflow-x:auto"><div style="width:600px">\' + '
                       f'mo.md(r"$${MEDIUM_FORMULA}$$").text + \'</div></div>\')'))
    cells.append(_cell('reveal', 'mo.md("revealed once the gate opens")', held=True))
    return ('import marimo\n\napp = marimo.App()\n' + ''.join(cells)
            + '\n\nif __name__ == "__main__":\n    app.run()\n')


def static_page(cells: dict[str, str] | list[tuple[str, str]]) -> str:
    """A page shaped like marimo's app view for the probe alone: each cell a ``data-cell-name`` container holding an
    ``output-area`` (its theme variables are the page's palette). Pairs allow repeated names, as marimo's do."""

    pairs = cells.items() if isinstance(cells, dict) else cells
    body = ''.join(f'<div class="marimo-cell" data-cell-name="{name}"><div class="output-area">{html}</div></div>'
                   for name, html in pairs)
    return ('<!doctype html><html><head><meta charset="utf-8"><style>'
            ':root { --background: #f7f5f0; --foreground: #1f1e1c; --border: #e3e0d8; }'
            'html, body { margin: 0; background: var(--background); color: var(--foreground); '
            'font: 14px/20px sans-serif; }'
            '.marimo-cell { width: 480px; margin: 12px auto; } .output-area { display: block; }'
            '</style></head><body>' + body + '</body></html>')


#: Static stand-ins for what only marimo renders (KaTeX's display structure, a closed <details>).
STATIC_ONLY: dict[str, str] = {
    'katex_display_break': '<div class="katex-display"><span class="katex"><span class="katex-html" '
                           'style="display:block;white-space:nowrap;text-align:center">'
                           + 'a + ' * 120 + 'b</span></span></div>',
    'katex_ancestor_break': '<div style="width:200px;overflow-x:auto"><div class="katex-display" '
                            'style="width:600px"><span class="katex"><span class="katex-html" '
                            'style="display:block;white-space:nowrap;text-align:center">'
                            + 'a + ' * 12 + 'b</span></span></div></div>',
    'math_fits': '<div class="katex-display"><span class="katex"><span class="katex-html" '
                 'style="display:block;white-space:nowrap;text-align:center">a + b = c</span></span></div>',
    'details_excepted': '<details><summary>more</summary><div style="position:absolute;top:0;left:0">'
                        'hidden text over the summary</div></details>',
}
