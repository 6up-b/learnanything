# Structured contracts, step 10: diagnostic evidence

Status: stopped before production adoption. Branch tip at the start of this work:
`6df2832ab715db3acd75c7069ca11bde4cf31191`. No commit or index mutation.

`diagnosis/diagnostic_gate.py::request_diagnostic_trials` sends directly without a
caller-owned recovery admission. `run_discrimination_gate` adds whatever planted
and clean rows were returned to its Beta counts, then sets `llm_trials_ran=True`.
Empty lists therefore report model trials without adding model evidence. An exception
instead records `llm_trials_unavailable`, retaining the deterministic trials.

`diagnosis/probe_instance_generation.py::request_probe_family_trials` likewise has
no recovery admission. `run_llm_family_gate` filters outcomes outside the supplied
alphabet, returns None when none remain, and otherwise persists synthetic family
calibration. A count of generated surfaces or trials is not a second-request budget.

Proposed predicates, **not installed**: requested planted and clean trial coverage;
requested hypothesis/control coverage after the existing alphabet filter. A trial
whose `fires` is false is valid evidence, not a contract failure. The exact coverage
policy needs deciding before any changed evidence is persisted. Requiring requested
counts rather than accepting partial counts changes admission to the existing
posteriors and calibration, beyond repairing display prose.

The design's step 10 and section 7 explicitly require the admissibility/version
decision. This task forbids an algorithm tag and supplies no new spend envelope.
Ledger SC-7 records both blockers. Options:

1. Keep this family unchanged in the identity-preserving series; proceed to admitted
   output-completeness calls (the path calls in step 11).
2. Commission diagnostic-evidence admission separately: define partial/empty trial
   semantics, preserve honest non-firing outcomes and unavailable fallback, authorize
   a recovery envelope, and decide persisted-meaning/version treatment under
   `docs/algorithm-change-playbook.md` before implementation.

Existing `tests/test_diagnostic_gate.py` and `tests/test_probe_llm_instances.py` are
included in the final guard run recorded in step 11. They exercise Beta accounting,
non-firing evidence, unavailable handling and synthetic family calibration. They
are unchanged regression controls, not a new fail-first adoption test or proof of
live-route behavior. The alphabet filtering audit here is source inspection.

Files for this stopped step: this record; SC-7 in `refactor-bug-ledger.md`; step 10's
row in `refactor-status.md`. No source or test file changed for step 10.
