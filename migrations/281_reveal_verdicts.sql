-- The Decider's verdict on one display of help, judged against the question's rubric: per criterion "not revealed",
-- "partly revealed" or "revealed" with the shortest shown passage that proves it, and whether the help gave the answer
-- away. One row per judged display and practice item, written once by the job that asked (never by replay, never
-- re-asked), kept beside the word count's own rows in reveal_events, which stay as they were written.
--
-- displayed_at is when the help was shown (the instant readers' windows place it at); known_at is when the verdict
-- was stored (what a decision at an instant could have known). status 'ok' is a verdict; every other status is the
-- Decider giving no answer, stored so the display is not asked again, and moves nothing. criteria_json is a list of
-- {criterion_id, revealed: 'true'|'partial'|'false', quote, start, end}; shows_any is 1 when an 'ok' verdict gave the
-- answer away or judged at least one criterion fully revealed (the readers' index into it).
CREATE TABLE reveal_verdicts (
  id TEXT PRIMARY KEY NOT NULL,
  display_kind TEXT NOT NULL CHECK (display_kind IN ('tutor_answer')),
  display_id TEXT NOT NULL,
  practice_item_id TEXT NOT NULL,
  learning_object_id TEXT,
  contract_version_id TEXT,
  attempt_id TEXT,
  basis TEXT,
  shown_hash TEXT NOT NULL,
  input_hash TEXT NOT NULL,
  displayed_at TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN (
    'ok', 'unavailable', 'refused', 'failed', 'invalid', 'no_rubric', 'too_many_criteria')),
  gave_away_answer INTEGER CHECK (gave_away_answer IS NULL OR gave_away_answer IN (0, 1)),
  shows_any INTEGER NOT NULL DEFAULT 0 CHECK (shows_any IN (0, 1)),
  criteria_json TEXT NOT NULL CHECK (json_valid(criteria_json) AND json_type(criteria_json) = 'array'),
  judgment_ids_json TEXT NOT NULL CHECK (json_valid(judgment_ids_json) AND json_type(judgment_ids_json) = 'array'),
  model TEXT,
  question_set_version TEXT NOT NULL,
  latency_ms INTEGER,
  known_at TEXT NOT NULL,
  CHECK (status = 'ok' OR (gave_away_answer IS NULL AND shows_any = 0)),
  CHECK (status != 'ok' OR gave_away_answer IS NOT NULL),
  UNIQUE (display_kind, display_id, practice_item_id)
);
CREATE INDEX idx_reveal_verdicts_item ON reveal_verdicts(practice_item_id, displayed_at);
CREATE INDEX idx_reveal_verdicts_learning_object ON reveal_verdicts(learning_object_id, displayed_at)
  WHERE learning_object_id IS NOT NULL;
CREATE TRIGGER reveal_verdicts_no_update BEFORE UPDATE ON reveal_verdicts
BEGIN SELECT RAISE(ABORT, 'reveal_verdicts is append-only'); END;
CREATE TRIGGER reveal_verdicts_no_delete BEFORE DELETE ON reveal_verdicts
BEGIN SELECT RAISE(ABORT, 'reveal_verdicts is append-only'); END;
-- REPLACE can bypass delete triggers when recursive_triggers is off.
CREATE TRIGGER reveal_verdicts_no_replace BEFORE INSERT ON reveal_verdicts
WHEN EXISTS (SELECT 1 FROM reveal_verdicts WHERE id = NEW.id OR
 (display_kind = NEW.display_kind AND display_id = NEW.display_id AND practice_item_id = NEW.practice_item_id))
BEGIN SELECT RAISE(ABORT, 'reveal_verdicts identity is immutable'); END;

CREATE TRIGGER writer_fence_reveal_verdicts_insert BEFORE INSERT ON reveal_verdicts
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
