"""Adaptive hints.

The telemetry (:mod:`learnloop.hints.telemetry`) and its descriptive
report (:mod:`learnloop.hints.report`). Approach maps
(:mod:`learnloop.hints.maps`, :mod:`learnloop.hints.map_seeds`,
:mod:`learnloop.hints.map_builder`, :mod:`learnloop.hints.map_report`).
The hint service (:mod:`learnloop.hints.service`, ``request_hint``) with its
kinds and labels (:mod:`learnloop.hints.kinds`), state
(:mod:`learnloop.hints.state`), options (:mod:`learnloop.hints.options`),
chooser (:mod:`learnloop.hints.chooser`), writer
(:mod:`learnloop.hints.writer`), contracts (:mod:`learnloop.hints.contracts`)
and discriminating questions (:mod:`learnloop.hints.discriminating`), and its
Reader workbench surface (:mod:`learnloop.hints.workbench`).

Hints are help, never evidence: this package imports no evidence writer
(import-linter contract ``hints-never-write-evidence``); a shown hint reaches
the attempt only through the sidecar's submit fold (``hints_used``,
``primed``) and its delivery's reveal, with their existing meaning.
"""
