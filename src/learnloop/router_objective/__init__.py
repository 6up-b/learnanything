"""The router objective: what the numeric policy optimizes (:mod:`~learnloop.router_objective.objective`, valued by
:mod:`~learnloop.router_objective.rollouts`), the two policies' mix (``mix``, ``choose``), its calibration by
randomized arms (``stop_coin``, ``checks``, ``picks``, ``probe_coin``), the learned tail (``learned_tail``,
``tail_data``, ``tail_serve``), each decision's trace and the reports.

Its receipts log what would otherwise be lost:

* :mod:`~learnloop.router_objective.question_state`: the state a question was asked in;
* :mod:`~learnloop.router_objective.ask_availability`: whether Ask was available at a serve, and its later changes;
* :mod:`~learnloop.router_objective.exposure`: who initiated a source exposure;
* :mod:`~learnloop.router_objective.sessions`: availability and how a session ended;
* :mod:`~learnloop.router_objective.decision_state`: what the router believed at a decision;
* :mod:`~learnloop.router_objective.cold_timing`: how a check's delay was chosen and why it was not served;
* :mod:`~learnloop.router_objective.goal_lifecycle`: goals' lifecycle seen at load;
* :mod:`~learnloop.router_objective.trajectory`: decision-to-next-state links.

The receipts are additive at every algorithm version behind ``[router_objective] receipts``. Nothing serving,
scheduling or certification reads them; the one offline reader is the probability arms' card
(:mod:`learnloop.field.probability_states`), which reads ``hints_used_before``.
"""
