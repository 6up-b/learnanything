"""History-aware diagnosis, split from the learner-blind grader.

The grader measures one answer blind; the diagnoser explains it across time
from blind grades, typed prior hypotheses, the prerequisite neighbourhood and
the misconception registry. Modules:

* :mod:`.settings` - history modes and their defaults;
* :mod:`.history` - typed, blind-grade-equivalent history records and stores;
* :mod:`.context` - the deterministic ``DiagnosisContext`` assembler;
* :mod:`.contract` - ``DiagnosisProposal`` and its prompt;
* :mod:`.validation` - the deterministic validators and anti-anchoring check;
* :mod:`.snapshot` - the as-of export for the read-only workspace mode;
* :mod:`.retrieval` - hybrid exact + kNN retrieval;
* :mod:`.legacy_view` - the stored joint diagnosis in the new shape;
* :mod:`.diagnoser` - assemble, call, validate, receipt.

Nothing here writes evidence: every output is a level-4 hypothesis.
"""
