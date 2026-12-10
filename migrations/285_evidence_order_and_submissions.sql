-- One evidence order for exposure rows, and the record of what each submission was when it became final at the server.
--
-- The successor of 284 (boundary debts and the cold-submission receipts).
--
-- evidence_seq (reveal_events, reveal_judgment_inputs, lesson_checks, source_exposure_events): a row's place in the one
-- order a submission's exposure cutoff is compared with. It is one more than the largest place used so far, counting
-- every recorded cutoff and application position as used, and it is assigned inside the inserting statement, which
-- holds SQLite's write lock before it reads, so places follow commit order across connections and processes. A
-- deleted row can never free a place at or below one a record has seen, because recorded cutoffs and positions stay in
-- the maximum. NULL: written before the order existed (or by a binary from before this migration), read by its stamp.
-- The partial unique index makes each place unique and lets the allocator's MAX be an index endpoint read.
ALTER TABLE reveal_events ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_reveal_events_evidence_seq ON reveal_events(evidence_seq) WHERE evidence_seq IS NOT NULL;
ALTER TABLE reveal_judgment_inputs ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_reveal_judgment_inputs_evidence_seq ON reveal_judgment_inputs(evidence_seq)
  WHERE evidence_seq IS NOT NULL;
ALTER TABLE lesson_checks ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_lesson_checks_evidence_seq ON lesson_checks(evidence_seq) WHERE evidence_seq IS NOT NULL;
ALTER TABLE source_exposure_events ADD COLUMN evidence_seq INTEGER;
CREATE UNIQUE INDEX idx_source_exposure_events_evidence_seq ON source_exposure_events(evidence_seq)
  WHERE evidence_seq IS NOT NULL;
-- The place is a second unique identity on each of these tables: an INSERT OR REPLACE naming a taken place would
-- delete the row that holds it (past the append-only triggers, which REPLACE does not fire) and give its place, one a
-- record may already have seen, to another row. So a place is given once.
CREATE TRIGGER reveal_events_place_given_once BEFORE INSERT ON reveal_events
WHEN NEW.evidence_seq IS NOT NULL AND EXISTS (SELECT 1 FROM reveal_events WHERE evidence_seq = NEW.evidence_seq)
BEGIN SELECT RAISE(ABORT, 'reveal_events evidence_seq is given once'); END;
CREATE TRIGGER reveal_judgment_inputs_place_given_once BEFORE INSERT ON reveal_judgment_inputs
WHEN NEW.evidence_seq IS NOT NULL AND EXISTS (SELECT 1 FROM reveal_judgment_inputs WHERE evidence_seq = NEW.evidence_seq)
BEGIN SELECT RAISE(ABORT, 'reveal_judgment_inputs evidence_seq is given once'); END;
CREATE TRIGGER lesson_checks_place_given_once BEFORE INSERT ON lesson_checks
WHEN NEW.evidence_seq IS NOT NULL AND EXISTS (SELECT 1 FROM lesson_checks WHERE evidence_seq = NEW.evidence_seq)
BEGIN SELECT RAISE(ABORT, 'lesson_checks evidence_seq is given once'); END;
CREATE TRIGGER source_exposure_events_place_given_once BEFORE INSERT ON source_exposure_events
WHEN NEW.evidence_seq IS NOT NULL AND EXISTS (SELECT 1 FROM source_exposure_events WHERE evidence_seq = NEW.evidence_seq)
BEGIN SELECT RAISE(ABORT, 'source_exposure_events evidence_seq is given once'); END;

-- evidence_submissions (RAW_LEDGER, append-only, new): what a submission was when its evidence became final at the
-- server, kept whole so that a later decision about it can read the same answer, assessment, help and knowledge. One
-- row per (source, key, revision): revision_hash covers the payload and the assessment it is bound to, so changed
-- words, or unchanged words under an edited item or rubric, are a new row; a resend of the same revision finds the
-- row and adds nothing. keyed = 0: an unkeyed live invocation's shadow-only identity, never shared with another
-- invocation. interpretation is how decisions read the submission, fixed at capture by the tag the capturing process
-- writes under (legacy: today's rules; historical: a bounded window at the writer's own instant; submit_order: as of
-- this record), which is why the writer fence guards its insert. exposure_cutoff is the evidence order's maximum and
-- verdict_watermark the largest reveal verdict seq, both read under the capture's write lock; the anchors are read in
-- the same transaction from the item's attempts and their applications, each id paired with its time; anchors_json
-- says, per anchor, whether it was read or left unevaluated (NULL then means unknown, not "nothing to anchor to").
-- help_row_count closes the help membership at capture: each help row takes an ordinal below it.
-- Learner text is in payload_json; exported in the dataset JSONL with the other ledgers.
CREATE TABLE evidence_submissions (
  id TEXT PRIMARY KEY NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('practice_door', 'self_grade_freeze', 'exam_answer', 'teach_back_close',
    'lesson_check_answer', 'lesson_probe_answer', 'eliciting_response', 'historical')),
  submission_key TEXT NOT NULL,
  keyed INTEGER NOT NULL CHECK (keyed IN (0, 1)),
  practice_item_id TEXT,
  learning_object_id TEXT,
  session_id TEXT,
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  payload_version TEXT NOT NULL,
  payload_json TEXT NOT NULL CHECK (json_valid(payload_json) AND json_type(payload_json) = 'object'),
  binding_json TEXT NOT NULL CHECK (json_valid(binding_json) AND json_type(binding_json) = 'object'),
  revision_hash TEXT NOT NULL,
  help_json TEXT NOT NULL CHECK (json_valid(help_json) AND json_type(help_json) = 'object'),
  help_row_count INTEGER NOT NULL CHECK (help_row_count >= 0),
  measurement_key TEXT,
  measurement_json TEXT NOT NULL CHECK (json_valid(measurement_json) AND json_type(measurement_json) = 'object'),
  capture_version TEXT NOT NULL,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  algorithm_version TEXT NOT NULL,
  exposure_cutoff INTEGER NOT NULL CHECK (exposure_cutoff >= 0),
  verdict_watermark INTEGER NOT NULL CHECK (verdict_watermark >= 0),
  frontier_cutoff INTEGER CHECK (frontier_cutoff IS NULL OR frontier_cutoff >= 0),
  legacy_position_anchor INTEGER CHECK (legacy_position_anchor IS NULL OR legacy_position_anchor >= 0),
  time_anchor_attempt_id TEXT,
  time_anchor_at TEXT,
  last_attempt_id TEXT,
  last_attempt_at TEXT,
  anchors_json TEXT NOT NULL CHECK (json_valid(anchors_json) AND json_type(anchors_json) = 'object'),
  finalized_at TEXT NOT NULL,
  UNIQUE (source, submission_key, revision_hash),
  CHECK ((time_anchor_attempt_id IS NULL) = (time_anchor_at IS NULL)),
  CHECK ((last_attempt_id IS NULL) = (last_attempt_at IS NULL))
);
CREATE INDEX idx_evidence_submissions_cutoff ON evidence_submissions(exposure_cutoff);
CREATE INDEX idx_evidence_submissions_item ON evidence_submissions(practice_item_id, exposure_cutoff);
CREATE INDEX idx_evidence_submissions_measurement ON evidence_submissions(measurement_key)
  WHERE measurement_key IS NOT NULL;
CREATE TRIGGER evidence_submissions_no_update BEFORE UPDATE ON evidence_submissions
BEGIN SELECT RAISE(ABORT, 'evidence_submissions is append-only'); END;
CREATE TRIGGER evidence_submissions_no_delete BEFORE DELETE ON evidence_submissions
BEGIN SELECT RAISE(ABORT, 'evidence_submissions is append-only'); END;
-- REPLACE can bypass delete triggers when recursive_triggers is off: every unique identity is guarded.
CREATE TRIGGER evidence_submissions_no_replace BEFORE INSERT ON evidence_submissions
WHEN EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.id OR
 (source = NEW.source AND submission_key = NEW.submission_key AND revision_hash = NEW.revision_hash))
BEGIN SELECT RAISE(ABORT, 'evidence_submissions identity is immutable'); END;
CREATE TRIGGER writer_fence_evidence_submissions_insert BEFORE INSERT ON evidence_submissions
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;

-- evidence_submission_help (RAW_LEDGER, append-only, new): the help a submission had taken when it became final, by
-- row id, so an application can attach exactly these rows and a later answer can count what came after. Written with
-- its record in one capture and never later: each row takes a distinct ordinal below its record's help_row_count, so
-- once the declared rows exist no row can be added, and checking it costs one lookup of the record per row.
CREATE TABLE evidence_submission_help (
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
  help_kind TEXT NOT NULL CHECK (help_kind IN ('help_assist', 'question_event')),
  help_id TEXT NOT NULL,
  counted_as TEXT NOT NULL CHECK (counted_as IN ('hint', 'worked', 'held', 'primed', 'none')),
  PRIMARY KEY (submission_id, help_kind, help_id),
  UNIQUE (submission_id, ordinal)
);
CREATE INDEX idx_evidence_submission_help_row ON evidence_submission_help(help_kind, help_id);
CREATE TRIGGER evidence_submission_help_no_update BEFORE UPDATE ON evidence_submission_help
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help is append-only'); END;
CREATE TRIGGER evidence_submission_help_no_delete BEFORE DELETE ON evidence_submission_help
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help is append-only'); END;
-- Both unique identities: the row's help and its ordinal (REPLACE at a taken ordinal would swap the row in place).
CREATE TRIGGER evidence_submission_help_no_replace BEFORE INSERT ON evidence_submission_help
WHEN EXISTS (SELECT 1 FROM evidence_submission_help WHERE submission_id = NEW.submission_id
 AND ((help_kind = NEW.help_kind AND help_id = NEW.help_id) OR ordinal = NEW.ordinal))
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help identity is immutable'); END;
CREATE TRIGGER evidence_submission_help_closed BEFORE INSERT ON evidence_submission_help
WHEN NOT EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.submission_id AND NEW.ordinal < help_row_count)
BEGIN SELECT RAISE(ABORT, 'evidence_submission_help membership is closed at capture'); END;

-- evidence_submission_applications (RAW_LEDGER, append-only, new): which record an attempt or a causal report was
-- applied from, written in the application's own transaction; applied_position is the evidence order's maximum then.
-- A later reader finds an attempt's record here, and a future capture reads the item's frontier and anchors from here.
-- An application must agree with its record (owner kind, item and interpretation), so no application can carry
-- another record's anchors. owner_id names no foreign key: a regrade or a replay re-applies attempts in place, and the
-- link must outlive any such rewrite.
CREATE TABLE evidence_submission_applications (
  owner_kind TEXT NOT NULL CHECK (owner_kind IN ('attempt', 'causal_report')),
  owner_id TEXT NOT NULL,
  submission_id TEXT NOT NULL REFERENCES evidence_submissions(id),
  practice_item_id TEXT,
  interpretation TEXT NOT NULL CHECK (interpretation IN ('legacy', 'submit_order', 'historical')),
  applied_position INTEGER NOT NULL CHECK (applied_position >= 0),
  applied_at TEXT NOT NULL,
  PRIMARY KEY (owner_kind, owner_id)
);
CREATE INDEX idx_evidence_submission_applications_position ON evidence_submission_applications(applied_position);
CREATE INDEX idx_evidence_submission_applications_item
  ON evidence_submission_applications(practice_item_id, interpretation, applied_position);
CREATE INDEX idx_evidence_submission_applications_record ON evidence_submission_applications(submission_id);
CREATE TRIGGER evidence_submission_applications_no_update BEFORE UPDATE ON evidence_submission_applications
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications is append-only'); END;
CREATE TRIGGER evidence_submission_applications_no_delete BEFORE DELETE ON evidence_submission_applications
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications is append-only'); END;
CREATE TRIGGER evidence_submission_applications_no_replace BEFORE INSERT ON evidence_submission_applications
WHEN EXISTS (SELECT 1 FROM evidence_submission_applications WHERE owner_kind = NEW.owner_kind
 AND owner_id = NEW.owner_id)
BEGIN SELECT RAISE(ABORT, 'evidence_submission_applications identity is immutable'); END;
CREATE TRIGGER evidence_submission_applications_own_record BEFORE INSERT ON evidence_submission_applications
WHEN NOT EXISTS (SELECT 1 FROM evidence_submissions WHERE id = NEW.submission_id AND owner_kind = NEW.owner_kind
 AND interpretation = NEW.interpretation AND practice_item_id IS NEW.practice_item_id)
BEGIN SELECT RAISE(ABORT, 'an evidence submission application must agree with its record'); END;
CREATE TRIGGER writer_fence_evidence_submission_applications_insert BEFORE INSERT ON evidence_submission_applications
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;

-- The measured admission names the record its creating call captured (NULL for an admission written before records
-- existed, for a resend's existing admission, and when the capture was skipped). Set only at insert: the table is
-- append-only.
ALTER TABLE cold_submission_admissions ADD COLUMN evidence_submission_id TEXT REFERENCES evidence_submissions(id);
