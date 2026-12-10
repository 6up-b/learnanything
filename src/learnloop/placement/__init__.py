"""Placement: starting new material without ceremony.

Placement consumes the active learner predictor only through the
``LearnerPredictor`` contract and writes only its own receipts: never
grading evidence, mastery, facet state, certification, coldness or FSRS state.
It is live at algorithm version ``mvp-0.11`` (and later) behind ``placement.enabled``.
"""
