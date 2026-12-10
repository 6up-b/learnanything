"""The finite daily plan.

Today serves N remembered minutes, split by the system across repair,
maintain, new and push, chosen block by block through the source/chooser
interface, done when done, with "keep going" (``daily_plan_v1``), behind
``plan.enabled``. It changes
what is served, never what is evidence: estimates, splits and plan rows never
write evidence, mastery, certification, coldness or FSRS state, and replay
never reads them.

This package is a leaf consumer: nothing in the domain below imports it.
"""
