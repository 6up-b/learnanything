"""Explorable figures.

A figure is a declarative spec, never code: the figure author writes an
:class:`~.spec.InteractiveFigureSpecV1` (JSON), validated against the grammar
of :mod:`.grammar`, verified by :mod:`.verify` before it is shown, and
drawn by the Reader's trusted renderer from the TypeScript twin of the same
grammar (``apps/learnloop-tauri/src/screens/reader/figures/figureGrammar.ts``),
the two kept identical by one golden corpus.

* :mod:`.grammar`: the hand-written parser and evaluator (no ``eval``), the
  fixed adaptive Simpson rule and exact sums;
* :mod:`.spec`: the spec, its caps, and :func:`~.spec.evaluate_figure` (the
  panels' data, the corpus's parity unit);
* :mod:`.verify`: structure, invariants, shaded areas (steps 1-2);
* step 3, the source match: :mod:`.katex_tree` (the page's KaTeX parses the
  book's equation in a sealed engine), :mod:`.book_math` (a closed translator reads
  that tree), :mod:`.source_check` with its sandboxed harness (the exact check,
  no model), :mod:`.elements` (code-owned labels) and :mod:`.display_format`
  (the display twins);
* :mod:`.routes`: ``figure_author`` under the spend cap;
* :mod:`learnloop.figure_admission`: the one switch predicate and the gate
  every figure-derived model request passes;
* :mod:`.request` (what may be asked, and the key a build is admitted under),
  :mod:`.grounding` (what the author is sent from the books), :mod:`.build`
  (reuse, or author, verify and store), :mod:`.view` (how a stored figure is
  presented now), :mod:`.listing` (what a source lists), :mod:`.predictions`
  and :mod:`.protection` (whether a figure may go out).

Content and formative only: nothing here writes an attempt, evidence,
mastery, certification, scheduling, FSRS or adaptive-difficulty state, and
nothing that writes those imports this package (``evidence-never-reads-figures``).
"""
