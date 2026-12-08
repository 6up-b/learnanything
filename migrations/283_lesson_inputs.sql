-- Lesson steps in the background LS3: durable input (spec_lesson_steps_background_v1 §5, §13.5;
-- docs/reviews/lessons-ls3.md).
--
-- The successor of 282 (teacher v2 TE8a's partial receipts).
--
-- lesson_inputs (WORKFLOW, new): the lesson's outbox. One row per learner input to a lesson step (a reply, a command, an
-- answer, a control action, an opening), keyed by the request id the client mints before it sends and reuses on every
-- resend of the same input. The row is written under the vault's lesson lock before any model request of its action;
-- its terminal state (journaled, done, settled, returned) is written in the transaction of the lesson row it names, so
-- a lost response is answered exactly from the row after any restart or from another instance. The learner's words
-- (payload_json) are released (set NULL) once the journal holds them, on an explicit discard, or when a replacement
-- naming the row in ``replaces`` is journaled; the text-free terminal rows (tombstones) are kept indefinitely. No rule
-- and no AD reader reads it; a rebuild never clears it and nothing replays it; it is excluded from the dataset JSONL
-- (CAPTURE_EXCLUDED_TABLES) and travels in database backups. Transport state: no algorithm tag, no writer fence.
-- ``lesson_id`` names no foreign key: an opening's row carries the id minted at admission before its lesson row exists.
CREATE TABLE lesson_inputs (
  request_id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL,
  action TEXT NOT NULL,
  ref_json TEXT NOT NULL,
  based_on_seq INTEGER,
  replaces TEXT,
  payload_json TEXT,
  input_hash TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('pending', 'journaled', 'done', 'settled', 'returned')),
  disposition TEXT,
  result_turn_id TEXT,
  admitted_by TEXT NOT NULL,
  created_at TEXT NOT NULL,
  resolved_at TEXT,
  CHECK ((state = 'pending') = (resolved_at IS NULL)),
  CHECK (state <> 'returned' OR disposition IS NOT NULL)
);
CREATE INDEX lesson_inputs_lesson ON lesson_inputs(lesson_id, state);
CREATE INDEX lesson_inputs_open ON lesson_inputs(state, created_at);
