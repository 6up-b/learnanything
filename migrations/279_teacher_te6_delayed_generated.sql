-- Teacher v2 TE6: a lesson's generated delayed retention check (spec_teacher_v2 §7.2-§7.3;
-- docs/reviews/teacher-te6.md).
--
-- Numbered 279 on its branch: 278 is claimed by a branch that lands before this one (the migration runner has no
-- contiguity rule, so the gap is harmless until that branch lands).
--
-- 1. followup_generation_jobs.kind (WORKFLOW) gains 'lesson_delayed': one generation job per landed node whose
--    retention check is generated (dedupe_key 'lesson_delayed:<lesson id>:<node>:retention'), FG1's authoring
--    operation, retried while the plan route is down until the check's date.
-- 2. generated_probe_items.source (RAW_LEDGER) gains 'lesson_delayed': once its check is served the question is
--    FG1's single-use identity, burned at first serve. generated_probe_burns' foreign key names this table and
--    resolves to the rebuilt one.
-- 3. lesson_delayed_checks (RECEIPT, append-only, new): each delayed check's commitment and what became of it, one
--    row per event and at most one of each kind per check (UNIQUE), so a retried write is idempotent. 'committed'
--    records the vault-or-generated draw when the node lands (its propensity), 'admitted' the generated question
--    sealed before its screen, 'ready' its Check once commitment, 'served' the moment it was put in front of the
--    learner (and made an ordinary item), 'missing' and 'exposed' why there is none. Replay never reads it and it
--    has no replayer; the receipt, the brief and the delivery reader read it. Written only at mvp-0.80 and later,
--    so its inserts join the writer fence (migration 275's rule).
-- 4. lesson_delayed_sealed (RAW_LEDGER, append-only, new): a generated question's content (its question, key,
--    rubric and hints, the practice item it becomes) from the moment it is written until it is served. It is not a
--    practice item, so no reader that lists, searches, embeds, exports or prompts with items can find it; only
--    the author that writes it, the screen that vets it and the serve step that makes it an ordinary item read
--    ``sealed_json`` (``db.stores.lesson_delayed_sealed``, checked by tests/test_lesson_delayed_sealed_census.py).
--    ``digests_json`` holds hashes only (prompt, stem, word shingles, numbers), so an author can be refused an echo
--    of a sealed question without its text entering a prompt. The item id is fixed here, so the ledger, the Check
--    once commitment and every later attempt name one id before and after it is served. Fenced like the ledger.
--
-- Each rebuild follows 248 exactly: SQLite cannot widen a CHECK in place, so the table is rebuilt
-- temp-then-rename with every row and id preserved, under PRAGMA foreign_keys = OFF; DROP TABLE removes the old
-- indexes and triggers, which are recreated on the renamed table with the same names and definitions; the runner's
-- foreign_key_check runs before the migration commits. No row changes.
PRAGMA foreign_keys = OFF;

-- 1. followup_generation_jobs -------------------------------------------------
CREATE TABLE followup_generation_jobs__279 (
  id TEXT PRIMARY KEY,
  kind TEXT NOT NULL CHECK (kind IN ('workflow', 'entry_episode', 'need', 'lesson', 'lesson_delayed')),
  dedupe_key TEXT NOT NULL UNIQUE,
  workflow_id TEXT REFERENCES followup_workflows(id),
  probe_episode_id TEXT,
  need_id TEXT,
  state TEXT NOT NULL DEFAULT 'queued'
    CHECK (state IN ('queued', 'leased', 'done', 'failed', 'skipped')),
  attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
  lease_owner TEXT,
  lease_expires_at TEXT,
  lease_epoch INTEGER NOT NULL DEFAULT 0,
  not_before TEXT,
  last_error TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
INSERT INTO followup_generation_jobs__279 (
  id, kind, dedupe_key, workflow_id, probe_episode_id, need_id, state, attempt_count, lease_owner,
  lease_expires_at, lease_epoch, not_before, last_error, created_at, updated_at
)
SELECT
  id, kind, dedupe_key, workflow_id, probe_episode_id, need_id, state, attempt_count, lease_owner,
  lease_expires_at, lease_epoch, not_before, last_error, created_at, updated_at
FROM followup_generation_jobs;

DROP TABLE followup_generation_jobs;
ALTER TABLE followup_generation_jobs__279 RENAME TO followup_generation_jobs;

CREATE INDEX followup_generation_jobs_order ON followup_generation_jobs(state, created_at, id);

-- 2. generated_probe_items ----------------------------------------------------
CREATE TABLE generated_probe_items__279 (
  practice_item_id TEXT PRIMARY KEY,
  item_revision TEXT NOT NULL,
  source TEXT NOT NULL CHECK (source IN ('workflow', 'entry', 'mint', 'batch', 'manual', 'lesson', 'lesson_delayed')),
  workflow_id TEXT REFERENCES followup_workflows(id),
  probe_episode_id TEXT,
  created_at TEXT NOT NULL
);
INSERT INTO generated_probe_items__279 (
  practice_item_id, item_revision, source, workflow_id, probe_episode_id, created_at
)
SELECT practice_item_id, item_revision, source, workflow_id, probe_episode_id, created_at
FROM generated_probe_items;

DROP TABLE generated_probe_items;
ALTER TABLE generated_probe_items__279 RENAME TO generated_probe_items;

CREATE INDEX generated_probe_items_workflow ON generated_probe_items(workflow_id);
CREATE TRIGGER generated_probe_items_no_delete
BEFORE DELETE ON generated_probe_items
BEGIN
    SELECT RAISE(ABORT, 'generated_probe_items is append-only');
END;
CREATE TRIGGER generated_probe_items_no_update
BEFORE UPDATE ON generated_probe_items
BEGIN
    SELECT RAISE(ABORT, 'generated_probe_items is append-only');
END;

-- 3. lesson_delayed_checks ----------------------------------------------------
CREATE TABLE lesson_delayed_checks (
  id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  node_id TEXT NOT NULL,
  purpose TEXT NOT NULL CHECK (purpose IN ('retention')),
  learning_object_id TEXT NOT NULL,
  event TEXT NOT NULL CHECK (event IN ('committed', 'admitted', 'ready', 'served', 'missing', 'exposed')),
  -- The draw's result, on every event of the check: 'vault' (the picker's item) or 'generated'.
  source TEXT NOT NULL CHECK (source IN ('vault', 'generated')),
  item_id TEXT,
  commitment_id TEXT,
  generation_job_id TEXT,
  due TEXT,
  reason TEXT,
  detail_json TEXT NOT NULL DEFAULT '{}',
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, node_id, purpose, event)
);
CREATE INDEX lesson_delayed_checks_item ON lesson_delayed_checks(item_id);
CREATE TRIGGER lesson_delayed_checks_no_update BEFORE UPDATE ON lesson_delayed_checks
BEGIN SELECT RAISE(ABORT, 'lesson_delayed_checks is append-only'); END;
CREATE TRIGGER lesson_delayed_checks_no_delete BEFORE DELETE ON lesson_delayed_checks
BEGIN SELECT RAISE(ABORT, 'lesson_delayed_checks is append-only'); END;
CREATE TRIGGER writer_fence_lesson_delayed_checks_insert BEFORE INSERT ON lesson_delayed_checks
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;


-- 4. lesson_delayed_sealed ----------------------------------------------------
CREATE TABLE lesson_delayed_sealed (
  item_id TEXT PRIMARY KEY,
  lesson_id TEXT NOT NULL REFERENCES lessons(id),
  node_id TEXT NOT NULL,
  purpose TEXT NOT NULL CHECK (purpose IN ('retention')),
  learning_object_id TEXT NOT NULL,
  surface_family TEXT,
  item_revision TEXT NOT NULL,
  digests_json TEXT NOT NULL,
  sealed_json TEXT NOT NULL,
  algorithm_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE (lesson_id, node_id, purpose)
);
CREATE INDEX lesson_delayed_sealed_learning_object ON lesson_delayed_sealed(learning_object_id);
CREATE TRIGGER lesson_delayed_sealed_no_update BEFORE UPDATE ON lesson_delayed_sealed
BEGIN SELECT RAISE(ABORT, 'lesson_delayed_sealed is append-only'); END;
CREATE TRIGGER lesson_delayed_sealed_no_delete BEFORE DELETE ON lesson_delayed_sealed
BEGIN SELECT RAISE(ABORT, 'lesson_delayed_sealed is append-only'); END;
CREATE TRIGGER writer_fence_lesson_delayed_sealed_insert BEFORE INSERT ON lesson_delayed_sealed
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;


PRAGMA foreign_keys = ON;
