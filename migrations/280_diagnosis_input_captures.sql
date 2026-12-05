-- Context evidence is authoritative input, not a projection. Historical reconstruction belongs to activation.
CREATE TABLE diagnosis_input_captures (
 id TEXT PRIMARY KEY NOT NULL,
 owner_kind TEXT NOT NULL,
 owner_id TEXT NOT NULL,
 owner_revision TEXT NOT NULL,
 purpose TEXT NOT NULL,
 basis TEXT NOT NULL CHECK (basis IN ('captured_at_context_build', 'legacy_reconstructed', 'no_context_recorded')),
 algorithm_version TEXT NOT NULL,
 capture_version TEXT NOT NULL,
 builder_version TEXT NOT NULL,
 prompt_version TEXT NOT NULL,
 cutoff_json TEXT NOT NULL CHECK (json_valid(cutoff_json)),
 fragments_json TEXT NOT NULL CHECK (json_valid(fragments_json)),
 dependencies_json TEXT NOT NULL CHECK (json_valid(dependencies_json)),
 record_json TEXT NOT NULL CHECK (json_valid(record_json)),
 rendering_json TEXT NOT NULL CHECK (json_valid(rendering_json)),
 semantic_hash TEXT NOT NULL,
 recorded_at TEXT NOT NULL,
 UNIQUE (owner_kind, owner_id, owner_revision, purpose, semantic_hash)
);
CREATE TRIGGER diagnosis_input_captures_no_update BEFORE UPDATE ON diagnosis_input_captures
BEGIN SELECT RAISE(ABORT, 'diagnosis_input_captures is append-only'); END;
CREATE TRIGGER diagnosis_input_captures_no_delete BEFORE DELETE ON diagnosis_input_captures
BEGIN SELECT RAISE(ABORT, 'diagnosis_input_captures is append-only'); END;
-- REPLACE can bypass delete triggers when recursive_triggers is off. Check both identities before insertion.
CREATE TRIGGER diagnosis_input_captures_no_replace BEFORE INSERT ON diagnosis_input_captures
WHEN EXISTS (SELECT 1 FROM diagnosis_input_captures WHERE id = NEW.id OR
 (owner_kind = NEW.owner_kind AND owner_id = NEW.owner_id AND owner_revision = NEW.owner_revision
  AND purpose = NEW.purpose AND semantic_hash = NEW.semantic_hash))
BEGIN SELECT RAISE(ABORT, 'diagnosis_input_captures identity is immutable'); END;

ALTER TABLE text_write_provenance ADD COLUMN capture_id TEXT REFERENCES diagnosis_input_captures(id);
ALTER TABLE text_write_provenance ADD COLUMN capture_selection_json TEXT CHECK (
 capture_selection_json IS NULL OR (json_valid(capture_selection_json) AND json_type(capture_selection_json) = 'array'));
CREATE INDEX idx_text_write_provenance_capture ON text_write_provenance(capture_id) WHERE capture_id IS NOT NULL;
CREATE TRIGGER text_write_provenance_no_replace BEFORE INSERT ON text_write_provenance
WHEN EXISTS (SELECT 1 FROM text_write_provenance WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'text_write_provenance identity is immutable'); END;
CREATE TRIGGER text_write_provenance_capture_reference BEFORE INSERT ON text_write_provenance
WHEN NEW.provenance_version = 'write_provenance_capture_v1' AND (
 NEW.complete != 0 OR NEW.inputs_json != '{}' OR
 NOT EXISTS (SELECT 1 FROM json_each(NEW.incomplete_reasons_json) WHERE value = 'capture_reference_required') OR
 (NEW.capture_id IS NULL AND coalesce(json_array_length(NEW.capture_selection_json), 0) = 0) OR
 (NEW.capture_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM diagnosis_input_captures WHERE id = NEW.capture_id)))
BEGIN SELECT RAISE(ABORT, 'a capture-backed text requires its immutable capture'); END;
CREATE TRIGGER text_write_provenance_capture_selection BEFORE INSERT ON text_write_provenance
WHEN NEW.capture_selection_json IS NOT NULL AND EXISTS (
 SELECT 1 FROM json_each(NEW.capture_selection_json) AS selected
 WHERE selected.type != 'object'
 OR coalesce(json_type(selected.value, '$.capture_id'), '') != 'text'
 OR coalesce(json_type(selected.value, '$.fragments'), '') != 'array'
 OR NOT EXISTS (SELECT 1 FROM diagnosis_input_captures WHERE id = json_extract(selected.value, '$.capture_id'))
 OR EXISTS (
   SELECT 1 FROM json_each(selected.value, '$.fragments') AS fragment
   WHERE fragment.type != 'text' OR NOT EXISTS (
     SELECT 1 FROM diagnosis_input_captures AS capture, json_each(capture.fragments_json) AS offered
     WHERE capture.id = json_extract(selected.value, '$.capture_id')
       AND json_extract(offered.value, '$.id') = fragment.value
   )
 )
)
BEGIN SELECT RAISE(ABORT, 'a capture selection must name recorded captures and fragments'); END;

CREATE TRIGGER writer_fence_diagnosis_input_captures_insert BEFORE INSERT ON diagnosis_input_captures
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
CREATE TRIGGER writer_fence_text_write_provenance_insert BEFORE INSERT ON text_write_provenance
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
CREATE TRIGGER writer_fence_attempt_diagnoses_insert BEFORE INSERT ON attempt_diagnoses
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
CREATE TRIGGER writer_fence_learner_text_gaps_insert BEFORE INSERT ON learner_text_gaps
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
CREATE TRIGGER writer_fence_misconception_candidates_insert BEFORE INSERT ON misconception_candidates
WHEN EXISTS (SELECT 1 FROM writer_fence WHERE id = 1)
 AND NOT EXISTS (SELECT 1 FROM pragma_function_list
                 WHERE name = lower('learnloop writes under ' || (SELECT algorithm_version FROM writer_fence WHERE id = 1)))
 AND (EXISTS (SELECT 1 FROM pragma_function_list WHERE name GLOB 'learnloop writes under *')
      OR NOT EXISTS (SELECT 1 FROM pragma_function_list WHERE name = 'learnloop fenced writer'))
BEGIN SELECT RAISE(ABORT, 'LearnLoop writer fence: this vault was upgraded while this LearnLoop process had it open, so nothing was saved. Restart LearnLoop from the upgraded version, or reload the vault, and try again.'); END;
