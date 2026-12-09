-- Boundaries that meet a running lesson step, and what became of each cold submission.
--
-- The successor of 283 (the lesson outbox).
--
-- lesson_boundary_debts (WORKFLOW, new): a desktop boundary (session start or end, the vault's opening, the day's first
-- plan) that found a lesson step holding the vault's lesson lock records here that the open lessons' partial receipts
-- are owed, and returns. The debt is repaid (drained_at set) by whichever comes first of the step's own waiter, the next
-- exclusive admission before its step's first write, or the next boundary; the repayment's receipts and its drained
-- mark commit in one transaction, so a debt is repaid once. No rule and no AD reader reads it; a rebuild never clears it
-- and nothing replays it; it is excluded from the dataset JSONL (CAPTURE_EXCLUDED_TABLES) and travels in database
-- backups. Transport state: no algorithm tag, no writer fence.
CREATE TABLE lesson_boundary_debts (
  id TEXT PRIMARY KEY,
  boundary TEXT NOT NULL,
  origin TEXT,
  recorded_at TEXT NOT NULL,
  drained_at TEXT,
  drained_by TEXT,
  CHECK ((drained_at IS NULL) = (drained_by IS NULL))
);
CREATE INDEX lesson_boundary_debts_open ON lesson_boundary_debts(drained_at, recorded_at);

-- cold_submission_admissions (RECEIPT, append-only, new): one row per cold submission a live grading door decided before
-- grading (a submission whose decision names a due cold follow-up task or a ready generated delayed check: its
-- measurement_key), written in its own short transaction once the payload is final: whether the door admitted it or
-- refused it before grading (with the reason and the reveal rows the refusal named), the exposure provenance the
-- decision read, by row identity (seen_reveal_ids_json: for a cold task every reveal row read for the item and its
-- learning object, for a delayed check the rows its exposure rule counted; seen_check_ids_json: another lesson's checks
-- on a delayed check's learning object, its re-teaching), the door's own priming (door_primed, door_auto_primed), whether
-- a delayed check was already exposed then (door_exposed, read in the same transaction) and the verdict watermark the
-- draft carries: what a later decision of the same submission, a resend's included, is compared with. A resend of the
-- same submission with the same words inserts nothing (UNIQUE); changed words are a new row.
-- Ids, hashes and reasons only, never the learner's words: exported in the dataset JSONL as a receipt. Written by live
-- doors only (never replay, a rebuild, a regrade, seeding or the CLI's preflight); nothing replays it; no algorithm tag.
CREATE TABLE cold_submission_admissions (
  id TEXT PRIMARY KEY,
  submission_id TEXT NOT NULL,
  payload_hash TEXT NOT NULL,
  practice_item_id TEXT NOT NULL,
  measurement_key TEXT NOT NULL,
  door TEXT NOT NULL,
  decision TEXT NOT NULL CHECK (decision IN ('admitted', 'refused_before_grading')),
  refusal_reason TEXT,
  refusal_reveal_ids_json TEXT NOT NULL,
  seen_reveal_ids_json TEXT NOT NULL,
  seen_check_ids_json TEXT NOT NULL,
  door_primed INTEGER NOT NULL CHECK (door_primed IN (0, 1)),
  door_auto_primed INTEGER NOT NULL CHECK (door_auto_primed IN (0, 1)),
  door_exposed INTEGER NOT NULL CHECK (door_exposed IN (0, 1)),
  reveal_watermark INTEGER,
  admitted_at TEXT NOT NULL,
  UNIQUE (submission_id, payload_hash, measurement_key),
  CHECK ((decision = 'refused_before_grading') = (refusal_reason IS NOT NULL))
);
CREATE INDEX cold_submission_admissions_at ON cold_submission_admissions(admitted_at);
CREATE TRIGGER cold_submission_admissions_no_update BEFORE UPDATE ON cold_submission_admissions
BEGIN SELECT RAISE(ABORT, 'cold_submission_admissions is append-only'); END;
CREATE TRIGGER cold_submission_admissions_no_delete BEFORE DELETE ON cold_submission_admissions
BEGIN SELECT RAISE(ABORT, 'cold_submission_admissions is append-only'); END;

-- cold_submission_dispositions (RECEIPT, append-only, new): the terminal disposition of one admission (UNIQUE), apart
-- from the overlap facts: the attempt recorded (written in the attempt's own transaction, so it exists exactly when the
-- attempt does), the refusal at application (after the door admitted it: written once that transaction rolled back,
-- from the typed refusal), or the refusal of a resend of an admitted submission at its own door. late_reveal_ids_json and
-- late_check_ids_json: the provenance the deciding read counted that the admission had not seen (exposure committed
-- after admission, by row identity); late_decisive: whether the decision taken on what the admission saw would have
-- differed. An admission without a disposition is unresolved (no sweep writes one). Whether a recorded attempt
-- answered its measurement cold is read from that measurement's own ledger, never stored here. Exported in the JSONL;
-- nothing replays it; no algorithm tag. attempt_id names no foreign key: a regrade or a replay re-applies attempts in
-- place, and this receipt must outlive any such rewrite.
CREATE TABLE cold_submission_dispositions (
  id TEXT PRIMARY KEY,
  admission_id TEXT NOT NULL UNIQUE REFERENCES cold_submission_admissions(id),
  disposition TEXT NOT NULL CHECK (disposition IN ('attempt_recorded', 'refused_at_application', 'refused_on_resend')),
  attempt_id TEXT,
  refusal_reason TEXT,
  late_reveal_ids_json TEXT NOT NULL,
  late_check_ids_json TEXT NOT NULL,
  late_decisive INTEGER NOT NULL CHECK (late_decisive IN (0, 1)),
  decided_at TEXT NOT NULL,
  CHECK ((disposition = 'attempt_recorded') = (attempt_id IS NOT NULL)),
  CHECK ((disposition = 'attempt_recorded') = (refusal_reason IS NULL))
);
CREATE INDEX cold_submission_dispositions_at ON cold_submission_dispositions(decided_at);
CREATE TRIGGER cold_submission_dispositions_no_update BEFORE UPDATE ON cold_submission_dispositions
BEGIN SELECT RAISE(ABORT, 'cold_submission_dispositions is append-only'); END;
CREATE TRIGGER cold_submission_dispositions_no_delete BEFORE DELETE ON cold_submission_dispositions
BEGIN SELECT RAISE(ABORT, 'cold_submission_dispositions is append-only'); END;
