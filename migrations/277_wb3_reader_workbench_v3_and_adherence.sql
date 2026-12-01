-- Reader Workbench v3, In-Text Flow Instruments (FormulaDAG), Knowledge Map Transparency & Daily Adherence
-- (docs/specs/spec_reader_workbench_v3_and_daily_adherence.md §8, mvp-0.77).
--
-- 1. Ten new tables:
--      source_symbol_defs          RECEIPT (append-only): position-sensitive symbol/notation glosses per section.
--      source_formula_dags         RECEIPT (append-only): wigglystuff.FormulaDAG-compatible equation dependency DAGs.
--      source_section_scaffolds    RECEIPT (append-only): PaperWeaver bridges, Scim structural facets, Pass-2 prompts.
--      reading_path_section_passes WORKFLOW: Timeful Reading Path Pass-1 / Pass-2 state and pre-questions.
--      pad_block_syncs             WORKFLOW: Synced / transcluded block references across Desks.
--      pad_lenses                  WORKFLOW: Built-in, learner-authored, and ThinkFlow-extracted /lens workflows.
--      adherence_pause_days        RAW_LEDGER (append-only): Explicit Pause / Rest Day events preserving streak honesty.
--      session_cliffhangers        RAW_LEDGER (append-only): Zeigarnik "Handle for tomorrow" curiosity cues.
--      item_deferrals              RAW_LEDGER (append-only): "Not right now" exponential-backoff deferrals & 3x triage.
--      attempt_reactions           RAW_LEDGER (append-only): 1-tap metacognitive friction chips (never numeric FSRS).
-- 2. Existing table extensions:
--      desks                       gains posture ('syllabus' | 'quest') and accumulator_json.
--      companion_exchange_context  gains learner_hunch, pinned_span_ids_json, recent_symbol_lookups_json,
--                                  motivation_excerpt.
--      desk_windows                widens kind CHECK with 'reading_path' (temp-then-rename per 272).
--      pad_block_versions          widens kind CHECK with 'compare_table', 'spoken', 'synced_ref' and provenance CHECK
--                                  with 'spoken_transcription' (temp-then-rename per 266).
--      source_annotation_versions  widens annotation_type CHECK with 'salience' (temp-then-rename per 266).
PRAGMA foreign_keys = OFF;

-- 1. Ten new tables -------------------------------------------------------------------------------------------------

CREATE TABLE source_symbol_defs (
  def_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  symbol_latex TEXT NOT NULL,
  normalized_key TEXT NOT NULL,
  short_gloss TEXT NOT NULL,
  convention_note TEXT,
  defining_span_id TEXT NOT NULL,
  defining_eq_label TEXT,
  scope_start_span_id TEXT,
  scope_end_span_id TEXT,
  learning_object_id TEXT,
  judgment_ref TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_source_symbol_defs_section ON source_symbol_defs(extraction_id, section_id, content_hash);
CREATE INDEX idx_source_symbol_defs_key ON source_symbol_defs(extraction_id, normalized_key);

CREATE TRIGGER source_symbol_defs_no_update
BEFORE UPDATE ON source_symbol_defs
BEGIN
    SELECT RAISE(ABORT, 'source_symbol_defs is append-only');
END;

CREATE TRIGGER source_symbol_defs_no_delete
BEFORE DELETE ON source_symbol_defs
BEGIN
    SELECT RAISE(ABORT, 'source_symbol_defs is append-only');
END;

CREATE TRIGGER source_symbol_defs_no_replace
BEFORE INSERT ON source_symbol_defs
WHEN EXISTS (SELECT 1 FROM source_symbol_defs WHERE def_id = NEW.def_id)
BEGIN
    SELECT RAISE(ABORT, 'source_symbol_defs is append-only');
END;

CREATE TABLE source_formula_dags (
  dag_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  root_span_id TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  dag_json TEXT NOT NULL,
  judgment_ref TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_source_formula_dags_section ON source_formula_dags(extraction_id, section_id, content_hash);
CREATE INDEX idx_source_formula_dags_span ON source_formula_dags(extraction_id, root_span_id);

CREATE TRIGGER source_formula_dags_no_update
BEFORE UPDATE ON source_formula_dags
BEGIN
    SELECT RAISE(ABORT, 'source_formula_dags is append-only');
END;

CREATE TRIGGER source_formula_dags_no_delete
BEFORE DELETE ON source_formula_dags
BEGIN
    SELECT RAISE(ABORT, 'source_formula_dags is append-only');
END;

CREATE TRIGGER source_formula_dags_no_replace
BEFORE INSERT ON source_formula_dags
WHEN EXISTS (SELECT 1 FROM source_formula_dags WHERE dag_id = NEW.dag_id)
BEGIN
    SELECT RAISE(ABORT, 'source_formula_dags is append-only');
END;

CREATE TABLE source_section_scaffolds (
  scaffold_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('skim_facets', 'paperweaver_bridge', 'pass2_prompt')),
  fingerprint TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  judgment_ref TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_source_section_scaffolds_lookup
  ON source_section_scaffolds(extraction_id, section_id, kind, fingerprint);

CREATE TRIGGER source_section_scaffolds_no_update
BEFORE UPDATE ON source_section_scaffolds
BEGIN
    SELECT RAISE(ABORT, 'source_section_scaffolds is append-only');
END;

CREATE TRIGGER source_section_scaffolds_no_delete
BEFORE DELETE ON source_section_scaffolds
BEGIN
    SELECT RAISE(ABORT, 'source_section_scaffolds is append-only');
END;

CREATE TRIGGER source_section_scaffolds_no_replace
BEFORE INSERT ON source_section_scaffolds
WHEN EXISTS (SELECT 1 FROM source_section_scaffolds WHERE scaffold_id = NEW.scaffold_id)
BEGIN
    SELECT RAISE(ABORT, 'source_section_scaffolds is append-only');
END;

CREATE TABLE reading_path_section_passes (
  pass_id TEXT PRIMARY KEY,
  extraction_id TEXT NOT NULL,
  section_id TEXT NOT NULL,
  goal_id TEXT,
  pass_number INTEGER NOT NULL DEFAULT 1 CHECK (pass_number >= 1),
  pre_questions_json TEXT,
  completed_at TEXT,
  next_pass_eligible_at TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX idx_reading_path_section_passes_section
  ON reading_path_section_passes(extraction_id, section_id, pass_number);

CREATE TABLE pad_block_syncs (
  sync_id TEXT PRIMARY KEY,
  canonical_block_id TEXT NOT NULL,
  ref_block_id TEXT NOT NULL,
  ref_pad_id TEXT NOT NULL REFERENCES pads(pad_id),
  ref_desk_id TEXT,
  created_at TEXT NOT NULL,
  unlinked_at TEXT
);
CREATE INDEX idx_pad_block_syncs_canonical ON pad_block_syncs(canonical_block_id, unlinked_at);
CREATE INDEX idx_pad_block_syncs_ref ON pad_block_syncs(ref_block_id, unlinked_at);

CREATE TABLE pad_lenses (
  lens_id TEXT PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  title TEXT NOT NULL,
  origin TEXT NOT NULL CHECK (origin IN ('builtin', 'extracted', 'learner')),
  stages_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  archived_at TEXT
);
CREATE INDEX idx_pad_lenses_origin ON pad_lenses(origin, archived_at);

CREATE TABLE adherence_pause_days (
  event_id TEXT PRIMARY KEY,
  day TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('pause', 'cancel')),
  reason TEXT NOT NULL DEFAULT 'rest' CHECK (reason IN ('rest', 'travel', 'crunch', 'other')),
  note TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX idx_adherence_pause_days_day ON adherence_pause_days(day, created_at);

CREATE TRIGGER adherence_pause_days_no_update
BEFORE UPDATE ON adherence_pause_days
BEGIN
    SELECT RAISE(ABORT, 'adherence_pause_days is append-only');
END;

CREATE TRIGGER adherence_pause_days_no_delete
BEFORE DELETE ON adherence_pause_days
BEGIN
    SELECT RAISE(ABORT, 'adherence_pause_days is append-only');
END;

CREATE TRIGGER adherence_pause_days_no_replace
BEFORE INSERT ON adherence_pause_days
WHEN EXISTS (SELECT 1 FROM adherence_pause_days WHERE event_id = NEW.event_id)
BEGIN
    SELECT RAISE(ABORT, 'adherence_pause_days is append-only');
END;

CREATE TABLE session_cliffhangers (
  cliffhanger_id TEXT PRIMARY KEY,
  session_id TEXT,
  desk_id TEXT,
  goal_id TEXT,
  text TEXT NOT NULL CHECK (length(trim(text)) > 0),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_session_cliffhangers_created ON session_cliffhangers(created_at DESC);

CREATE TRIGGER session_cliffhangers_no_update
BEFORE UPDATE ON session_cliffhangers
BEGIN
    SELECT RAISE(ABORT, 'session_cliffhangers is append-only');
END;

CREATE TRIGGER session_cliffhangers_no_delete
BEFORE DELETE ON session_cliffhangers
BEGIN
    SELECT RAISE(ABORT, 'session_cliffhangers is append-only');
END;

CREATE TRIGGER session_cliffhangers_no_replace
BEFORE INSERT ON session_cliffhangers
WHEN EXISTS (SELECT 1 FROM session_cliffhangers WHERE cliffhanger_id = NEW.cliffhanger_id)
BEGIN
    SELECT RAISE(ABORT, 'session_cliffhangers is append-only');
END;

CREATE TABLE item_deferrals (
  deferral_id TEXT PRIMARY KEY,
  practice_item_id TEXT NOT NULL,
  session_id TEXT,
  defer_count_in_run INTEGER NOT NULL DEFAULT 1 CHECK (defer_count_in_run >= 1),
  backoff_until TEXT NOT NULL,
  triage_state TEXT CHECK (triage_state IS NULL OR triage_state IN ('pending', 'rewritten', 'linked', 'retired')),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_item_deferrals_item ON item_deferrals(practice_item_id, created_at DESC);

CREATE TRIGGER item_deferrals_no_update
BEFORE UPDATE ON item_deferrals
BEGIN
    SELECT RAISE(ABORT, 'item_deferrals is append-only');
END;

CREATE TRIGGER item_deferrals_no_delete
BEFORE DELETE ON item_deferrals
BEGIN
    SELECT RAISE(ABORT, 'item_deferrals is append-only');
END;

CREATE TRIGGER item_deferrals_no_replace
BEFORE INSERT ON item_deferrals
WHEN EXISTS (SELECT 1 FROM item_deferrals WHERE deferral_id = NEW.deferral_id)
BEGIN
    SELECT RAISE(ABORT, 'item_deferrals is append-only');
END;

CREATE TABLE attempt_reactions (
  reaction_id TEXT PRIMARY KEY,
  attempt_id TEXT NOT NULL,
  reaction TEXT NOT NULL CHECK (reaction IN ('parroting', 'fuzzy_why', 'wall_of_text', 'already_solid')),
  created_at TEXT NOT NULL
);
CREATE INDEX idx_attempt_reactions_attempt ON attempt_reactions(attempt_id, created_at);

CREATE TRIGGER attempt_reactions_no_update
BEFORE UPDATE ON attempt_reactions
BEGIN
    SELECT RAISE(ABORT, 'attempt_reactions is append-only');
END;

CREATE TRIGGER attempt_reactions_no_delete
BEFORE DELETE ON attempt_reactions
BEGIN
    SELECT RAISE(ABORT, 'attempt_reactions is append-only');
END;

CREATE TRIGGER attempt_reactions_no_replace
BEFORE INSERT ON attempt_reactions
WHEN EXISTS (SELECT 1 FROM attempt_reactions WHERE reaction_id = NEW.reaction_id)
BEGIN
    SELECT RAISE(ABORT, 'attempt_reactions is append-only');
END;

-- 2. Extensions to existing tables ----------------------------------------------------------------------------------

ALTER TABLE desks ADD COLUMN posture TEXT NOT NULL DEFAULT 'syllabus' CHECK (posture IN ('syllabus', 'quest'));
ALTER TABLE desks ADD COLUMN accumulator_json TEXT;

ALTER TABLE companion_exchange_context ADD COLUMN learner_hunch TEXT;
ALTER TABLE companion_exchange_context ADD COLUMN pinned_span_ids_json TEXT;
ALTER TABLE companion_exchange_context ADD COLUMN recent_symbol_lookups_json TEXT;
ALTER TABLE companion_exchange_context ADD COLUMN motivation_excerpt TEXT;

-- Widen desk_windows.kind CHECK with 'reading_path'
CREATE TABLE desk_windows__277 (
  window_id TEXT PRIMARY KEY,
  desk_id TEXT NOT NULL REFERENCES desks(desk_id),
  slot INTEGER NOT NULL CHECK (slot >= 0),
  pane INTEGER NOT NULL DEFAULT 0 CHECK (pane IN (0, 1)),
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
  kind TEXT NOT NULL CHECK (kind IN (
    'source', 'video', 'pad', 'pad_stack', 'lesson', 'thread', 'compare', 'panel', 'figure_notebook', 'preparing',
    'reading_path'
  )),
  spec_json TEXT NOT NULL,
  view_json TEXT NOT NULL DEFAULT '{}',
  opened_at TEXT NOT NULL,
  closed_at TEXT
);
INSERT INTO desk_windows__277 (window_id, desk_id, slot, pane, active, kind, spec_json, view_json, opened_at, closed_at)
SELECT window_id, desk_id, slot, pane, active, kind, spec_json, view_json, opened_at, closed_at
FROM desk_windows;
DROP TABLE desk_windows;
ALTER TABLE desk_windows__277 RENAME TO desk_windows;
CREATE INDEX idx_desk_windows_desk ON desk_windows(desk_id, closed_at, slot, pane);

-- Widen pad_block_versions.kind and provenance CHECKs
CREATE TABLE pad_block_versions__277 (
  version_id TEXT PRIMARY KEY,
  block_id TEXT NOT NULL,
  supersedes_id TEXT REFERENCES pad_block_versions(version_id),
  pad_id TEXT NOT NULL REFERENCES pads(pad_id),
  position_key TEXT NOT NULL,
  day TEXT,
  kind TEXT NOT NULL CHECK (kind IN (
    'text', 'note', 'source_quote', 'source_piece', 'tutor_quote', 'figure', 'sketch', 'cell', 'ink',
    'lifted', 'check_cell', 'compare_table', 'spoken', 'synced_ref'
  )),
  body_md TEXT NOT NULL DEFAULT '',
  payload_json TEXT NOT NULL DEFAULT '{}',
  provenance TEXT NOT NULL CHECK (provenance IN (
    'learner', 'source', 'tutor', 'learnloop', 'ink_transcription', 'learner_correction', 'spoken_transcription'
  )),
  tombstone INTEGER NOT NULL DEFAULT 0 CHECK (tombstone IN (0, 1)),
  client_id TEXT,
  created_at TEXT NOT NULL,
  CHECK (supersedes_id IS NULL OR supersedes_id != version_id)
);
INSERT INTO pad_block_versions__277 (
  version_id, block_id, supersedes_id, pad_id, position_key, day, kind, body_md, payload_json, provenance,
  tombstone, client_id, created_at
)
SELECT version_id, block_id, supersedes_id, pad_id, position_key, day, kind, body_md, payload_json, provenance,
       tombstone, client_id, created_at
FROM pad_block_versions;
DROP TABLE pad_block_versions;
ALTER TABLE pad_block_versions__277 RENAME TO pad_block_versions;
CREATE UNIQUE INDEX idx_pad_block_versions_one_child ON pad_block_versions(supersedes_id)
  WHERE supersedes_id IS NOT NULL;
CREATE UNIQUE INDEX idx_pad_block_versions_one_root ON pad_block_versions(block_id)
  WHERE supersedes_id IS NULL;
CREATE INDEX idx_pad_block_versions_pad ON pad_block_versions(pad_id, block_id);

CREATE TRIGGER pad_block_versions_same_block
BEFORE INSERT ON pad_block_versions
WHEN NEW.supersedes_id IS NOT NULL
 AND COALESCE((SELECT block_id FROM pad_block_versions WHERE version_id = NEW.supersedes_id), '') != NEW.block_id
BEGIN
    SELECT RAISE(ABORT, 'a block version supersedes a version of another block');
END;

CREATE TRIGGER pad_block_versions_no_update
BEFORE UPDATE ON pad_block_versions
BEGIN
    SELECT RAISE(ABORT, 'pad_block_versions is append-only');
END;

CREATE TRIGGER pad_block_versions_no_delete
BEFORE DELETE ON pad_block_versions
BEGIN
    SELECT RAISE(ABORT, 'pad_block_versions is append-only');
END;

CREATE TRIGGER pad_block_versions_no_replace
BEFORE INSERT ON pad_block_versions
WHEN EXISTS (SELECT 1 FROM pad_block_versions WHERE version_id = NEW.version_id)
  OR (NEW.supersedes_id IS NOT NULL AND EXISTS (SELECT 1 FROM pad_block_versions WHERE supersedes_id = NEW.supersedes_id))
  OR (NEW.supersedes_id IS NULL AND EXISTS (SELECT 1 FROM pad_block_versions WHERE block_id = NEW.block_id AND supersedes_id IS NULL))
BEGIN
    SELECT RAISE(ABORT, 'pad_block_versions is append-only');
END;

-- Widen source_annotation_versions.annotation_type CHECK with 'salience'
CREATE TABLE source_annotation_versions__277 (
  id TEXT PRIMARY KEY,
  annotation_id TEXT NOT NULL REFERENCES source_annotations(id),
  version_ordinal INTEGER NOT NULL,
  annotation_type TEXT NOT NULL
    CHECK (annotation_type IN ('highlight', 'question', 'confusion', 'interpretation', 'disposition', 'salience')),
  learner_text TEXT NOT NULL DEFAULT '',
  what_i_think_is_going_on TEXT,
  privacy_locality TEXT NOT NULL DEFAULT 'local_private',
  authorship TEXT NOT NULL DEFAULT 'learner'
    CHECK (authorship IN ('learner', 'ai', 'expert', 'author')),
  client_idempotency_key TEXT,
  created_at TEXT NOT NULL,
  UNIQUE(annotation_id, version_ordinal)
);
INSERT INTO source_annotation_versions__277 (
  id, annotation_id, version_ordinal, annotation_type, learner_text, what_i_think_is_going_on,
  privacy_locality, authorship, client_idempotency_key, created_at
)
SELECT id, annotation_id, version_ordinal, annotation_type, learner_text, what_i_think_is_going_on,
       privacy_locality, authorship, client_idempotency_key, created_at
FROM source_annotation_versions;
DROP TABLE source_annotation_versions;
ALTER TABLE source_annotation_versions__277 RENAME TO source_annotation_versions;
CREATE INDEX idx_source_annotation_versions_ann ON source_annotation_versions(annotation_id, version_ordinal);

PRAGMA foreign_keys = ON;
