"""What the layout check measures in a rendered notebook page (spec §11.5 layer 1), as the script the page runs.

The harness owns the measurement; the browser driver (``learnloop.cli.notebook_browser``) only loads the page,
scrolls and runs :data:`PROBE` with an ``op``:

* ``cells``: the names of the page's cells, in page order (marimo's app view marks each cell's container with
  ``data-cell-name``, checked on the pinned marimo by ``tests/test_notebook_layout_browser.py``);
* ``scroll``: scroll one cell (``index``, ``name``) into view (marimo renders lazily inside its own scroll container, so a cell is measured
  only once it has been on screen);
* ``measure``: one cell's facts, below;
* ``page``: the page's own facts (viewport, the palette).

Per cell it reports candidates past ``tolerance`` px only, with their boxes, never their text (a record keeps no
output text): text line fragments of different layout groups that intersect (``overlaps``); text fragments past a
box that clips them (``clipped_text``); the output area showing text or painted boxes past its edges, and every box
inside it that clips its overflow and holds more than it shows, ``scrollWidth > clientWidth`` (``overflow``); SVG text past its ``viewBox`` (``svg_text``); KaTeX display
math not wholly visible in its own box and every scrolling or clipping box round it (``katex``); opaque backgrounds
whose colour is not one of the page's (``backgrounds``, compared by the check); and the output's placement in its
cell (``placement``: gaps and widths in px, advisory). Each candidate names the registered exceptions whose selector
matches it or a box round it (``excepted_by``); the check decides.

How text is compared: a fragment is one line of one text node (``Range.getClientRects``), trimmed to its line box
when the line height is smaller than the font's box (CSS puts the half-leading outside the line box, so two lines of
a tightly set heading touch by their font boxes without overlapping), and fragments that the same block's inline
layout placed (one layout group) are not compared with each other. A group is the nearest box that is not inline, or
that is positioned or transformed: absolutely placed labels, SVG ``text`` elements and each KaTeX formula are groups
of their own. Text nobody sees is skipped: hidden by ``checkVisibility`` (display, visibility, opacity,
content-visibility), or inside a clipping box with no area (the visually-hidden idiom KaTeX's MathML uses, a
collapsed panel).
"""
from __future__ import annotations

#: The size the page is measured at: the workbench's notebook frame (the mockup's Teacher lesson state at 1440 x 900
#: draws it 516 x 518 CSS px; ``scripts/desk_harness/notebook.py`` FRAME_BOX), at one device pixel per CSS pixel.
#: Where notebooks render, not a judgment; the phone width is a later state of the interaction script (§11.5).
VIEWPORT = {'width': 516, 'height': 518}

#: What the probe keys on in marimo's page, as the pinned marimo's frontend writes it: each cell's container
#: attribute, its outputs' wrapper class, and KaTeX's display class (marimo's Markdown renders math with KaTeX).
CELL_ATTRIBUTE = 'data-cell-name'
OUTPUT_CLASS = 'output-area'
KATEX_DISPLAY_CLASS = 'katex-display'


def marimo_page_problems() -> list[str]:
    """Every page fact above that the installed marimo's frontend no longer has; empty when all hold. (The sandbox
    tests also find each cell by its container in a rendered page.)"""

    from importlib import metadata

    dist = metadata.distribution('marimo')
    scripts, styles = [], []
    for rel in dist.files or ():
        if rel.parts[:3] == ('marimo', '_static', 'assets'):
            (scripts if rel.suffix == '.js' else styles if rel.suffix == '.css' else []).append(rel)
    js, css = (''.join(dist.locate_file(rel).read_text(encoding='utf-8', errors='replace') for rel in rels)
               for rels in (scripts, styles))
    problems = []
    if f'"{CELL_ATTRIBUTE}":' not in js:
        problems.append(f'cells are no longer marked {CELL_ATTRIBUTE}')
    if f'outputArea:`{OUTPUT_CLASS}`' not in js:
        problems.append(f'outputs are no longer wrapped in .{OUTPUT_CLASS}')
    if f'.{KATEX_DISPLAY_CLASS}' not in css:
        problems.append(f'display math is no longer styled as .{KATEX_DISPLAY_CLASS}')
    return problems


#: How many candidates of one kind one cell reports (the count is always whole). A bound on the record's size: a
#: table with a thousand clipped cells is one finding about the table either way.
CANDIDATES_PER_KIND = 20

PROBE = r"""
(args) => {
  const op = args.op;
  const TOL = args.tolerance || 0;
  const cellsOf = () => [...document.querySelectorAll('[data-cell-name]')];
  // By position: names repeat (every anonymous cell is "_"); the name only confirms the page did not change.
  const cellAt = (index, name) => {
    const cell = cellsOf()[index];
    return cell && cell.getAttribute('data-cell-name') === name ? cell : null;
  };

  if (op === 'cells') return cellsOf().map(c => c.getAttribute('data-cell-name'));
  if (op === 'scroll') {
    const cell = cellAt(args.index, args.name);
    if (cell) cell.scrollIntoView({block: 'start', inline: 'nearest'});
    return !!cell;
  }

  // -- colours, as the engine paints them: any CSS colour to 8-bit sRGBA ----------------------------------------------
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  const rgba = (css) => {
    ctx.clearRect(0, 0, 1, 1);
    ctx.fillStyle = '#000000';
    ctx.fillStyle = css;
    ctx.fillRect(0, 0, 1, 1);
    const d = ctx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3]];
  };
  const isColour = (value) => {
    const probe = document.createElement('i');
    probe.style.color = '';
    probe.style.color = value;
    return probe.style.color !== '';
  };

  const pagePalette = () => {
    const root = getComputedStyle(document.documentElement);
    const palette = new Set();
    for (let i = 0; i < root.length; i++) {
      const name = root[i];
      if (!name.startsWith('--')) continue;
      const value = root.getPropertyValue(name).trim();
      if (!value || !isColour(value)) continue;
      const c = rgba(value);
      if (c[3] === 255) palette.add(c.slice(0, 3).join(','));
    }
    for (const el of [document.documentElement, document.body]) {
      const c = rgba(getComputedStyle(el).backgroundColor);
      if (c[3] === 255) palette.add(c.slice(0, 3).join(','));
    }
    return palette;
  };
  if (op === 'page') {
    return {viewport: {width: innerWidth, height: innerHeight, dpr: devicePixelRatio},
            palette: [...pagePalette()].sort(), cells: cellsOf().length};
  }

  if (op !== 'measure') throw new Error('unknown probe op ' + op);

  // -- the flat tree: open shadow roots and slots included --------------------------------------------------------
  const up = (node) => {
    if (node.assignedSlot) return node.assignedSlot;
    if (node.parentElement) return node.parentElement;
    const root = node.getRootNode();
    return root instanceof ShadowRoot ? root.host : null;
  };
  const elements = function* (root) {
    const stack = [root];
    while (stack.length) {
      const el = stack.pop();
      yield el;
      const kids = [...(el.shadowRoot ? el.shadowRoot.children : []), ...el.children];
      for (let i = kids.length - 1; i >= 0; i--) stack.push(kids[i]);
    }
  };
  const textNodes = function* (el) {
    for (const parent of [el.shadowRoot, el]) {
      if (!parent) continue;
      for (const node of parent.childNodes) {
        if (node.nodeType === Node.TEXT_NODE && node.data.trim()) yield node;
      }
    }
  };
  const box = (r) => [round(r.left), round(r.top), round(r.width), round(r.height)];
  const round = (v) => Math.round(v * 100) / 100;
  const style = (el) => getComputedStyle(el);
  const describe = (el, cell) => {
    const parts = [];
    for (let e = el; e && e !== cell && parts.length < 4; e = up(e)) {
      const cls = typeof e.className === 'string' ? e.className.trim().split(/\s+/).filter(Boolean).slice(0, 2) : [];
      parts.unshift(e.tagName.toLowerCase() + cls.map(c => '.' + c).join(''));
    }
    return parts.join(' > ');
  };
  const exceptions = Object.entries(args.exceptions || {});
  const exceptedBy = (el) => {
    const names = [];
    for (const [name, entry] of exceptions) {
      const selector = entry.selector;
      for (let e = el; e; e = up(e)) {
        if (e.matches && e.matches(selector)) { names.push(name); break; }
      }
    }
    return names;
  };

  // -- what clips what ----------------------------------------------------------------------------------------------
  const establishesFixedBlock = (s) => s.transform !== 'none' || s.filter !== 'none' || s.perspective !== 'none'
    || /paint|layout|strict|content/.test(s.contain) || /transform|perspective|filter/.test(s.willChange);
  const establishesAbsBlock = (s) => s.position !== 'static' || establishesFixedBlock(s);
  // The boxes whose overflow cuts ``el`` off, nearest first: {el, x, y} with each axis 'clip' (hidden, clip),
  // 'scroll' (auto, scroll) or null. A positioned element escapes the boxes between it and its containing block.
  // With ``own``, ``el``'s own overflow first (it clips its text, not itself).
  const mode = (v) => (v === 'hidden' || v === 'clip') ? 'clip' : (v === 'auto' || v === 'scroll') ? 'scroll' : null;
  const clippers = (el, own) => {
    const out = [];
    const s = style(el);
    if (own && (mode(s.overflowX) || mode(s.overflowY))) out.push({el, x: mode(s.overflowX), y: mode(s.overflowY)});
    let escaping = s.position === 'absolute' ? 'absolute' : s.position === 'fixed' ? 'fixed' : null;
    for (let a = up(el); a && a !== document.documentElement && a !== document.body; a = up(a)) {
      const as = style(a);
      if (escaping === 'absolute' && !establishesAbsBlock(as)) continue;
      if (escaping === 'fixed' && !establishesFixedBlock(as)) continue;
      escaping = as.position === 'absolute' ? 'absolute' : as.position === 'fixed' ? 'fixed' : null;
      const x = mode(as.overflowX), y = mode(as.overflowY);
      if (x || y) out.push({el: a, x, y});
    }
    return out;
  };
  const region = (a) => {
    const r = a.getBoundingClientRect();
    const left = r.left + a.clientLeft, top = r.top + a.clientTop;
    return {left, top, right: left + a.clientWidth, bottom: top + a.clientHeight};
  };
  const vanishing = (a) => a.clientWidth <= 1 || a.clientHeight <= 1;
  const seen = (el) => {
    if (!el.checkVisibility({opacityProperty: true, visibilityProperty: true, contentVisibilityAuto: true})) return false;
    return !clippers(el, true).some(c => vanishing(c.el));
  };
  // How far ``r`` lies past ``g`` on each axis (0 when inside).
  const past = (r, g) => ({x: Math.max(0, g.left - r.left, r.right - g.right),
                           y: Math.max(0, g.top - r.top, r.bottom - g.bottom)});

  const cell = cellAt(args.index, args.name);
  if (!cell) return {cell: args.name, found: false};
  const output = cell.querySelector('.output-area') || cell;
  const limit = args.limit || 20;
  const lists = {overlaps: [], clipped_text: [], overflow: [], svg_text: [], katex: [], backgrounds: []};
  const counts = Object.fromEntries(Object.keys(lists).map(k => [k, 0]));
  // A candidate a registered exception covers for this kind's check is set aside before the cap, so a cell with many
  // covered candidates cannot crowd out the one that is not.
  const CHECK = {overlaps: 'overlap', clipped_text: 'clipped_text', overflow: 'overflow', svg_text: 'svg_text',
                 katex: 'katex_display', backgrounds: 'palette'};
  const coveredBy = (kind, item) => (item.excepted_by || []).filter(
    name => ((args.exceptions || {})[name] || {checks: []}).checks.includes(CHECK[kind]));
  const covered = [];
  const coveredCounts = Object.fromEntries(Object.keys(lists).map(k => [k, 0]));
  const add = (kind, item) => {
    const by = coveredBy(kind, item);
    if (by.length) {
      coveredCounts[kind] += 1;
      if (covered.length < limit) covered.push({kind, check: CHECK[kind], exceptions: by});
      return;
    }
    counts[kind] += 1;
    if (lists[kind].length < limit) lists[kind].push(item);
  };

  // -- text units: line fragments with their layout group ------------------------------------------------------------
  const groupOf = (el) => {
    for (let e = el; e; e = up(e)) {
      if (e === cell) return e;
      if (e instanceof SVGElement && e.tagName.toLowerCase() === 'text') return e;
      if (e.classList && e.classList.contains('katex')) return e;
      const s = style(e);
      if ((s.display !== 'inline' && s.display !== 'contents') || s.position !== 'static' || s.transform !== 'none') {
        return e;
      }
    }
    return cell;
  };
  const insideKatex = (el) => { for (let e = el; e && e !== cell; e = up(e)) {
    if (e.classList && e.classList.contains('katex')) return true; } return false; };
  const lineBox = (r, el) => {
    const lh = parseFloat(style(el).lineHeight);
    if (!(lh > 0) || lh >= r.height) return {left: r.left, right: r.right, top: r.top, bottom: r.bottom};
    const inset = (r.height - lh) / 2;
    return {left: r.left, right: r.right, top: r.top + inset, bottom: r.bottom - inset};
  };
  const units = [];
  const placed = [];
  const range = document.createRange();
  for (const el of elements(cell)) {
    if (el.classList && el.classList.contains('katex') && !insideKatex(up(el)) && seen(el)) {
      const html = el.querySelector('.katex-html') || el;
      for (const r of html.getClientRects()) {
        if (r.width > 0 && r.height > 0) units.push({el, group: el, r: {left: r.left, right: r.right, top: r.top, bottom: r.bottom}});
      }
      continue;
    }
    if (insideKatex(el)) continue;
    let shown = null;
    for (const node of textNodes(el)) {
      if (shown === null) shown = seen(el);
      if (!shown) break;
      range.selectNodeContents(node);
      const group = groupOf(el);
      for (const r of range.getClientRects()) {
        if (r.width > 0 && r.height > 0) units.push({el, group, r: lineBox(r, el)});
      }
    }
  }

  // Overlap: fragments of different groups whose rectangles intersect past the tolerance on both axes.
  const sorted = units.slice().sort((a, b) => a.r.top - b.r.top);
  for (let i = 0; i < sorted.length; i++) {
    const a = sorted[i];
    for (let j = i + 1; j < sorted.length && sorted[j].r.top < a.r.bottom; j++) {
      const b = sorted[j];
      if (a.group === b.group || a.el === b.el) continue;
      const ox = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left);
      const oy = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (ox > TOL && oy > TOL) {
        add('overlaps', {a: describe(a.el, cell), b: describe(b.el, cell), x: round(ox), y: round(oy),
                         rects: [[round(a.r.left), round(a.r.top), round(a.r.right - a.r.left), round(a.r.bottom - a.r.top)],
                                 [round(b.r.left), round(b.r.top), round(b.r.right - b.r.left), round(b.r.bottom - b.r.top)]],
                         excepted_by: [...new Set([...exceptedBy(a.el), ...exceptedBy(b.el)])]});
      }
    }
  }

  // Clipped text: a fragment past a box that clips (not scrolls) its overflow, or past the page's top or left edge.
  const clipCache = new Map();
  for (const u of units) {
    let chain = clipCache.get(u.el);
    if (!chain) { chain = clippers(u.el, true); clipCache.set(u.el, chain); }
    let worst = {x: Math.max(0, -u.r.left), y: Math.max(0, -u.r.top)}, by = worst.x > TOL || worst.y > TOL ? 'page' : null;
    for (const c of chain) {
      const p = past(u.r, region(c.el));
      const x = c.x === 'clip' ? p.x : 0, y = c.y === 'clip' ? p.y : 0;
      if (x > worst.x || y > worst.y) { worst = {x: Math.max(x, worst.x), y: Math.max(y, worst.y)}; by = describe(c.el, cell); }
    }
    if (worst.x > TOL || worst.y > TOL) {
      add('clipped_text', {el: describe(u.el, cell), by, x: round(worst.x), y: round(worst.y),
                           rect: [round(u.r.left), round(u.r.top), round(u.r.right - u.r.left), round(u.r.bottom - u.r.top)],
                           excepted_by: exceptedBy(u.el)});
    }
  }

  // Overflow inside the output: every box that clips its overflow and holds more than it shows. (The output area
  // itself is judged by what it shows, below: the cell's own container also holds marimo's hidden cell actions.)
  for (const el of elements(output)) {
    if (el === output) continue;
    const s = style(el);
    const clipsX = s.overflowX === 'hidden' || s.overflowX === 'clip';
    const clipsY = s.overflowY === 'hidden' || s.overflowY === 'clip';
    if (!clipsX && !clipsY) continue;
    if (vanishing(el) || !seen(el)) continue;
    const x = clipsX ? el.scrollWidth - el.clientWidth : 0, y = clipsY ? el.scrollHeight - el.clientHeight : 0;
    if (x > TOL || y > TOL) {
      add('overflow', {el: describe(el, cell), x, y, box: box(el.getBoundingClientRect()),
                       scroll: [el.scrollWidth, el.scrollHeight], client: [el.clientWidth, el.clientHeight],
                       excepted_by: exceptedBy(el)});
    }
  }

  // SVG text past its viewBox (and past the svg's own box, which clips it).
  for (const el of elements(cell)) {
    if (!(el instanceof SVGTextElement) || !seen(el)) continue;
    const svg = el.ownerSVGElement;
    if (!svg) continue;
    const own = svg.getBoundingClientRect();
    let g = {left: own.left, top: own.top, right: own.right, bottom: own.bottom};
    const vb = svg.viewBox && svg.viewBox.baseVal;
    const ctm = svg.getScreenCTM();
    if (vb && vb.width > 0 && vb.height > 0 && ctm) {
      const p = new DOMPoint(vb.x, vb.y).matrixTransform(ctm);
      const q = new DOMPoint(vb.x + vb.width, vb.y + vb.height).matrixTransform(ctm);
      g = {left: Math.max(g.left, Math.min(p.x, q.x)), right: Math.min(g.right, Math.max(p.x, q.x)),
           top: Math.max(g.top, Math.min(p.y, q.y)), bottom: Math.min(g.bottom, Math.max(p.y, q.y))};
    }
    const r = el.getBoundingClientRect();
    const p = past(r, g);
    if (p.x > TOL || p.y > TOL) {
      add('svg_text', {el: describe(el, cell), x: round(p.x), y: round(p.y), rect: box(r),
                       viewbox: [round(g.left), round(g.top), round(g.right - g.left), round(g.bottom - g.top)],
                       excepted_by: exceptedBy(el)});
    }
  }

  // KaTeX display math: every part visible at once, inside its own box across and inside every box round it that
  // scrolls or clips (math a reader has to scroll to finish is cut off).
  for (const el of elements(cell)) {
    if (!(el.classList && el.classList.contains('katex-display')) || !seen(el)) continue;
    // What the math paints: its glyphs (text), its SVG pieces (roots, stretchy arrows) and its rules (fraction
    // lines are borders). KaTeX's struts and vlists are empty spans sized for alignment; they paint nothing.
    let u = null;
    const ink = (r) => {
      if (r.width <= 0 || r.height <= 0) return;
      u = u ? {left: Math.min(u.left, r.left), top: Math.min(u.top, r.top), right: Math.max(u.right, r.right),
               bottom: Math.max(u.bottom, r.bottom)} : {left: r.left, top: r.top, right: r.right, bottom: r.bottom};
    };
    for (const part of elements(el)) {
      let mathml = false;  // the MathML copy for screen readers, visually hidden
      for (let e = part; e && e !== el; e = up(e)) mathml = mathml || !!(e.classList && e.classList.contains('katex-mathml'));
      if (mathml) continue;
      if (part instanceof SVGSVGElement) { ink(part.getBoundingClientRect()); continue; }
      const s = style(part);
      if (['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(s['border' + side + 'Width']) > 0
                                                  && s['border' + side + 'Style'] !== 'none')) {
        ink(part.getBoundingClientRect());
      }
      for (const node of textNodes(part)) {
        range.selectNodeContents(node);
        for (const r of range.getClientRects()) ink(r);
      }
    }
    if (!u) continue;
    const own = el.getBoundingClientRect();
    let worst = {x: Math.max(0, own.left - u.left, u.right - own.right, -u.left), y: Math.max(0, -u.top)};
    let by = worst.x > TOL || worst.y > TOL ? 'its own box' : null;
    const s = style(el);
    const chain = (s.overflowX !== 'visible' || s.overflowY !== 'visible') ? [{el, x: 'own', y: 'own'}, ...clippers(el, false)]
                                                                           : clippers(el, false);
    for (const c of chain) {
      const p = past(u, region(c.el));
      const x = c.x ? p.x : 0, y = c.y ? p.y : 0;
      if (x > worst.x || y > worst.y) { worst = {x: Math.max(x, worst.x), y: Math.max(y, worst.y)}; by = describe(c.el, cell) || 'its own box'; }
    }
    if (worst.x > TOL || worst.y > TOL) {
      add('katex', {el: describe(el, cell), by, x: round(worst.x), y: round(worst.y), math: box(u), box: box(own),
                    excepted_by: exceptedBy(el)});
    }
  }

  // Opaque backgrounds (the check compares them with the page's palette) and the output's painted extent.
  const outputBox = output.getBoundingClientRect();
  let extent = null;
  const grow = (r) => {
    if (r.right - r.left <= 0 || r.bottom - r.top <= 0) return;
    extent = extent ? {left: Math.min(extent.left, r.left), top: Math.min(extent.top, r.top),
                       right: Math.max(extent.right, r.right), bottom: Math.max(extent.bottom, r.bottom)}
                    : {left: r.left, top: r.top, right: r.right, bottom: r.bottom};
  };
  // What of ``r`` the boxes between ``el`` and the output let through: wide content in a box of its own that scrolls
  // or clips does not reach past the output, however wide the content.
  const inside = (a) => { for (let e = a; e; e = up(e)) { if (e === output) return a !== output; } return false; };
  const through = (r, el, own) => {
    let v = {left: r.left, top: r.top, right: r.right, bottom: r.bottom};
    for (const c of clippers(el, own)) {
      if (!inside(c.el)) break;
      const g = region(c.el);
      if (c.x) v = {...v, left: Math.max(v.left, g.left), right: Math.min(v.right, g.right)};
      if (c.y) v = {...v, top: Math.max(v.top, g.top), bottom: Math.min(v.bottom, g.bottom)};
    }
    return v;
  };
  for (const u of units) grow(through(u.r, u.el, true));
  const REPLACED = new Set(['img', 'svg', 'canvas', 'video', 'iframe', 'input', 'select', 'textarea', 'button',
                            'progress', 'meter', 'object', 'embed']);
  const colours = new Map();
  for (const el of elements(output)) {
    if (el === output || el === cell) continue;
    if (el instanceof SVGElement && el.tagName.toLowerCase() !== 'svg') continue;
    const s = style(el);
    const bg = rgba(s.backgroundColor);
    const bordered = ['Top', 'Right', 'Bottom', 'Left'].some(side => parseFloat(s['border' + side + 'Width']) > 0
                                                             && s['border' + side + 'Style'] !== 'none');
    const replaced = REPLACED.has(el.tagName.toLowerCase());
    if (!replaced && bg[3] === 0 && !bordered) continue;
    if (!seen(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width <= 0 || r.height <= 0) continue;
    grow(through(r, el, false));
    if (bg[3] === 255) {
      const key = bg.slice(0, 3).join(',');
      const entry = colours.get(key) || {colour: key, elements: 0, area: 0, first: describe(el, cell), excepted_by: exceptedBy(el)};
      entry.elements += 1;
      entry.area = round(entry.area + r.width * r.height);
      colours.set(key, entry);
    }
  }
  // Only colours off the page's palette are candidates, so in-palette colours cannot crowd them out either.
  const palette = pagePalette();
  for (const entry of colours.values()) if (!palette.has(entry.colour)) add('backgrounds', entry);

  // The output area against what it shows: text and painted boxes past its edges (wider than the cell, or held in
  // a scrolling output that is shorter than its content).
  if (extent) {
    const p = past(extent, {left: outputBox.left, top: outputBox.top, right: outputBox.right, bottom: outputBox.bottom});
    if (p.x > TOL || p.y > TOL) {
      add('overflow', {el: 'output-area', x: round(p.x), y: round(p.y), box: box(outputBox),
                       scroll: [round(extent.right - extent.left), round(extent.bottom - extent.top)],
                       client: [round(outputBox.width), round(outputBox.height)], excepted_by: []});
    }
  }

  const cellBox = cell.getBoundingClientRect();
  const placement = extent === null ? {empty: true, box: box(outputBox)} : {
    empty: false, box: box(outputBox), content: box({left: extent.left, top: extent.top,
      width: extent.right - extent.left, height: extent.bottom - extent.top}),
    left_gap: round(extent.left - outputBox.left), right_gap: round(outputBox.right - extent.right),
    narrower_by: round(outputBox.width - (extent.right - extent.left)),
    off_center: round(((extent.left - outputBox.left) - (outputBox.right - extent.right)) / 2),
    prose_only: units.length > 0 && units.every(u => {
      for (let e = u.el; e && e !== cell; e = up(e)) {
        if (e.classList && (e.classList.contains('markdown') || e.classList.contains('prose'))) return true;
      }
      return false;
    }) && ![...elements(output)].some(e => REPLACED.has(e.tagName.toLowerCase())),
  };
  return {cell: args.name, found: true, box: box(cellBox), texts: units.length, counts, ...lists,
          excepted: covered, excepted_counts: coveredCounts, placement};
}
"""
