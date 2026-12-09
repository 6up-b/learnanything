"""The action router's leaf: decision rows, outcomes, the learner-state card and the model mixture.

It logs the decisions of the serving paths (the Today offer, the daily plan's
blocks, mid-block follow-ups, lesson suggestions) and derives their outcomes; it
builds the learner-state card, the models' requests and the logged mixture draw,
and the learner-facing "why". The choosing itself happens in its callers (the
daily plan's choosers). It is a leaf: it imports small shared modules (the
clock, ids, the outcome contract, plan refs, the AI question types) and the
database layer, never the scheduler, substrate, learner model or attempts
(``router-log-is-a-leaf`` in the import contracts), so the rebuild
orchestrator can own its replayer without a package cycle.
Callers hand it what they decided (the scheduler's ``OfferTrace``, the staged
policy's ``DecisionResult``) as plain data.
"""
