// A video's transcript while an inline check is open: an opening or the close sends a held cue's words (or takes them
// away), which changes the cues' lengths and sentence ends the transcript groups by. The grouping is kept while only
// the words change, so the inline editors under a cue (a quick check's answer, the "still unclear" line) stay under the
// same parent and keep what the learner typed. The real panel and the real editors.
import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { ReaderInquiryQuestionDto, ReaderRenderBlockDto, ReaderWatchPlanDto } from "../../api/dto";
import { DIRECT_HUB, WindowScope } from "../desks/lifecycle";
import { InquiryQuickCheck } from "./InquiryQuickCheck";
import { ReconnectLine } from "./ReconnectLine";
import { YouTubeWatchPanel } from "./YouTubeWatchPanel";

vi.mock("../../render/MarkdownMath", () => ({ MarkdownMath: ({ value }: { value: string }) => <span>{value}</span> }));
afterEach(cleanup);

const PLAN: ReaderWatchPlanDto = { sourceId: "src_v", videoId: "vvvv", embedUrl: "https://www.youtube-nocookie.com/embed/vvvv?enablejsapi=1", pausePoints: [] };

function cue(id: string, start: number, end: number, markdown: string, held = false): ReaderRenderBlockDto {
  return {
    displayNodeId: `node-${id}`, spanId: id, blockType: "Text", extractorBlockId: `t=${start}-${end}`,
    markdown, sanitized: false, katexNodes: [], assets: [], ...(held ? { checkHidden: true } : {}),
    health: { status: "ok", recommendedView: "derived", reasonFlags: [] },
  } as ReaderRenderBlockDto;
}

const QUESTION = {
  id: "iq_1", extractionId: "ext_v", sectionId: "sec_1", status: "proposed", questionMd: "Why does the constant cancel?",
  expectedAnswerMd: "It divides out.", spanIds: ["c_b"], practiceItemId: null, answeredAt: null, scopeKind: "inquiry",
  questionStyle: "explain", anchorSpanIds: ["c_b"], inquiryRootEventId: null, responseMd: null, selfCheck: null,
  escalationLearningObjectId: null,
} as unknown as ReaderInquiryQuestionDto;

const LONG = `${"The exponential grows by the same factor whatever you add. ".repeat(5)}`;

function Panel({ blocks }: { blocks: ReaderRenderBlockDto[] }) {
  return (
    <WindowScope lifecycle={{ windowId: "w_vid", state: "active" }} hub={DIRECT_HUB}>
      <YouTubeWatchPanel
        plan={PLAN} blocks={blocks} annotatedSpans={new Set()} guidanceSpans={new Set()} resumeSpan={null}
        findShortcutEnabled={false} onPlaybackSpan={() => undefined} onSeek={() => undefined} onAskSpan={() => undefined}
        onTagMenu={() => undefined}
        inlineNote={{ spanId: "c_b", node: (
          <>
            <InquiryQuickCheck phase="landed" question={QUESTION} onAnswer={() => undefined} onSelfCheck={() => undefined} onDismiss={() => undefined} />
            <ReconnectLine question="does the constant cancel?" placement="inline" onYes={() => undefined} onStillUnclear={() => undefined} />
          </>
        ) }}
      />
    </WindowScope>
  );
}

it("the inline editors under a cue keep their text when a neighbouring cue is unveiled, veiled again and the check closes", () => {
  // While cold the first cue is held (no words): it and the second share one group.
  const held = [cue("c_a", 0, 4, "", true), cue("c_b", 4, 8, "and so the gaps decide."), cue("c_c", 8, 12, "Next, the loss.")];
  const view = render(<Panel blocks={held} />);
  fireEvent.change(screen.getByPlaceholderText("Answer in your own words…"), { target: { value: "it divides out of both" } });
  fireEvent.click(screen.getByRole("button", { name: "still unclear…" }));
  fireEvent.change(screen.getByPlaceholderText("What's still unclear?"), { target: { value: "why the same factor" } });
  // An opening: the first cue's words arrive, long enough (and ending a sentence) that a fresh grouping would split.
  act(() => view.rerender(<Panel blocks={[cue("c_a", 0, 4, LONG), held[1], held[2]]} />));
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("Answer in your own words…").value).toBe("it divides out of both");
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("What's still unclear?").value).toBe("why the same factor");
  // Held again (the words go), then the close sends everything: still the same editors.
  act(() => view.rerender(<Panel blocks={held} />));
  act(() => view.rerender(<Panel blocks={[cue("c_a", 0, 4, LONG), cue("c_b", 4, 8, "and so the gaps decide."), cue("c_c", 8, 12, "Next, the loss.")]} />));
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("Answer in your own words…").value).toBe("it divides out of both");
  expect(screen.getByPlaceholderText<HTMLTextAreaElement>("What's still unclear?").value).toBe("why the same factor");
  // The words did change: the first cue reads now.
  expect(document.body.textContent).toContain("The exponential grows");
});

it("a different transcript (other cues) is grouped afresh", () => {
  const view = render(<Panel blocks={[cue("c_a", 0, 4, LONG), cue("c_b", 4, 8, "and so the gaps decide.")]} />);
  const groups = () => document.querySelectorAll('[aria-label^="Transcript from"]').length;
  expect(groups()).toBe(2);
  act(() => view.rerender(<Panel blocks={[cue("c_x", 0, 4, "one"), cue("c_b", 4, 8, "two")]} />));
  expect(groups()).toBe(1);
});
