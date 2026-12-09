"""Data capture: what later evaluation needs, recorded now.

The owner's long-horizon target is delayed cold performance and time to goal, with a dataset
that can test policy offline and optimize online by the goal's end. Data not logged cannot be
recovered, so this package records it. It builds no planner, valuator or new policy:

* :mod:`~learnloop.data_capture.gates`: its two switches;
* :mod:`~learnloop.data_capture.prefilter`: what was decided before the router saw candidates,
  linked into each committed decision;
* :mod:`~learnloop.data_capture.reading_exposures`: the one read of Reader exposures and the sweep
  that freezes them.

This package is a leaf (the stores, the version gates and the two read helpers below every package,
:mod:`learnloop.reading_sources` and :mod:`learnloop.section_map`): every serving package may read it. The rest lives where its reads do: the shared delayed-completion definition
(:mod:`learnloop.delayed_completion`), the frozen objective and its measurement
(:mod:`learnloop.daily_plan.measurement`), the first-delayed-success proxy
(:mod:`learnloop.router.first_delayed_success`) and the read-only report
(:mod:`learnloop.ops.capture_report`).
"""
