# Structured contracts, step 9: misconception identity

Status: stopped before adoption. No production or test change for this family.

`diagnosis/misconceptions.py::_match_misconception` still trusts `same` with an unknown
candidate ID and returns it; a missing ID returns None. `_decided_match` can log that
missing ID as the new-belief option. Rejection would instead enter the existing
exception/text-match fallback, potentially changing which durable belief receives
later evidence. This is the design's evidence-changing predicate, not just missing
display prose. Ledger SC-5 records it.

The design's steps 9 and section 7 require a persisted-meaning decision before this
adoption. The current task expressly forbids an algorithm tag, migration or config
switch. The call also has no second-request admission at this boundary. No prompt
identity was changed to circumvent either constraint.

Options for the owner/orchestrator:

1. Leave this family unchanged in the identity-preserving series and proceed with
   the later display/content families that have admission.
2. Commission the separate identity-admissibility change, choose its terminal
   fallback and second-request envelope, and decide whether/how to version it under
   `docs/algorithm-change-playbook.md`. Establish downstream registry/evidence
   baselines before implementation.

Only source inspection was performed for step 9. No claim of runtime verification
or completed adoption is made. Steps 10–22 were not started in this work session.
