// 1-tap spoken Explain-Back pad block (WB3 WC3, spec §4.3): calm record/stop waveform pill, editable transcript
// with `spoken_transcription` / `learner_correction` provenance badge, and explicit `Submit as teach-back` exit.
import { useEffect, useState } from "react";

export interface SpokenBlockProps {
  blockId: string;
  bodyMd: string;
  provenance: string;
  durationSeconds?: number | null;
  isRecording?: boolean;
  submittedAsTeachBack?: boolean;
  editable?: boolean;
  onStartRecord?: () => void;
  onStopRecord?: () => void;
  onCommitTranscript?: (nextText: string) => void;
  onSubmitTeachBack?: () => void;
}

function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds)) return "";
  const whole = Math.max(0, Math.round(seconds));
  const mins = Math.floor(whole / 60);
  const secs = whole % 60;
  return `${mins}:${String(secs).padStart(2, "0")}`;
}

export function SpokenBlock({
  blockId,
  bodyMd,
  provenance,
  durationSeconds,
  isRecording = false,
  submittedAsTeachBack = false,
  editable = true,
  onStartRecord,
  onStopRecord,
  onCommitTranscript,
  onSubmitTeachBack,
}: SpokenBlockProps) {
  const [draft, setDraft] = useState(bodyMd);
  useEffect(() => {
    setDraft(bodyMd);
  }, [bodyMd]);

  const badgeLabel =
    provenance === "learner_correction" ? "learner_correction" : "spoken_transcription";
  const dur = formatDuration(durationSeconds);
  const hasText = draft.trim().length > 0;

  return (
    <div className="wb3-spoken-block" data-spoken-block={blockId} data-recording={isRecording ? "yes" : "no"}>
      <div className="wb3-spoken-bar">
        <button
          type="button"
          className={`wb3-spoken-pill${isRecording ? " active" : ""}`}
          aria-pressed={isRecording}
          onClick={() => (isRecording ? onStopRecord?.() : onStartRecord?.())}
        >
          <svg className="wb3-waveform" width="22" height="12" viewBox="0 0 22 12" aria-hidden="true">
            <rect x="1" y="4" width="2" height="4" rx="1" fill="currentColor" />
            <rect x="5" y="2" width="2" height="8" rx="1" fill="currentColor" />
            <rect x="9" y="1" width="2" height="10" rx="1" fill="currentColor" />
            <rect x="13" y="3" width="2" height="6" rx="1" fill="currentColor" />
            <rect x="17" y="4" width="2" height="4" rx="1" fill="currentColor" />
          </svg>
          <span>{isRecording ? "Stop recording" : "Record explain-back"}</span>
        </button>
        <span className="wb3-spoken-badge" data-provenance={badgeLabel}>{badgeLabel}</span>
        {dur ? <span className="wb3-spoken-dur">{dur}</span> : null}
      </div>
      <textarea
        className="wb3-spoken-transcript"
        data-desk-typing=""
        aria-label="Spoken explain-back transcript"
        value={draft}
        readOnly={!editable}
        rows={3}
        placeholder="Transcript appears here · edit freely to correct wording…"
        onChange={(event) => setDraft(event.target.value)}
        onBlur={() => {
          if (draft !== bodyMd) onCommitTranscript?.(draft);
        }}
      />
      <div className="wb3-spoken-actions">
        {submittedAsTeachBack ? (
          <span className="wb3-spoken-submitted">submitted · teach-back</span>
        ) : (
          <button
            type="button"
            className="wb3-spoken-submit"
            disabled={!hasText || !onSubmitTeachBack}
            onClick={() => onSubmitTeachBack?.()}
          >
            Submit as teach-back
          </button>
        )}
      </div>
    </div>
  );
}
