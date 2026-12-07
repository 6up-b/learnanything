-- Teacher v2 TE8a: open lessons leave partial records (spec_teacher_v2 §8.3 D, §7.2 step 1;
-- docs/reviews/teacher-te8a.md).
--
-- Numbered 282 on its branch: 281 is claimed by a branch that lands before this one (the migration runner has no
-- contiguity rule, so the gap is harmless until that branch lands).
--
-- lesson_partial_receipts (RECEIPT, append-only, new): one row per session end of a lesson still open, written when
-- a reader first notices that the session ended (its app session recorded an end, or its last journalled activity
-- fell on an earlier local day), and only when a node landed since the lesson's previous partial receipt. It records
-- the nodes landed in that session and the delayed retention checks committed for them then; a later close
-- supersedes the receipt's open nodes, never its landed ones. ``seq`` is the lesson's last journalled turn at the
-- session's end (lesson_turns.seq), so two readers noticing the same end write one row (UNIQUE). AD reads its nodes
-- through its material view (READING, as lesson_receipts is); nothing replays it and it has no replayer. Written only
-- at the open-lessons tag and later, so its inserts join the writer fence (migration 275's rule).
CREATE TABLE lesson_partial_receipts (
  id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  seq INTEGER NOT NULL CHECK (seq >= 1),
  receipt_version TEXT NOT NULL,
  session_ended_at TEXT NOT NULL,
  receipt_json TEXT NOT NULL,
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, seq)
);
CREATE INDEX lesson_partial_receipts_written ON lesson_partial_receipts(created_at, lesson_id);
CREATE TRIGGER lesson_partial_receipts_no_update BEFORE UPDATE ON lesson_partial_receipts
BEGIN SELECT RAISE(ABORT, 'lesson_partial_receipts is append-only'); END;
CREATE TRIGGER lesson_partial_receipts_no_delete BEFORE DELETE ON lesson_partial_receipts
BEGIN SELECT RAISE(ABORT, 'lesson_partial_receipts is append-only'); END;
CREATE TRIGGER writer_fence_lesson_partial_receipts_insert BEFORE INSERT ON lesson_partial_receipts
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
