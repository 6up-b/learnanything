// The synthetic workspace's Teacher lessons (spec §11.1, §18.3): one finished lesson on softmax (a check answered
// and graded, a close card), its additions pad, and a fake lesson service for the harness: lesson.view replays what
// a lesson recorded, lesson.turn's opening makes a new lesson after a short wait, lesson.list names them. Every
// call is recorded, so the harness can show a review made no turn. Project-authored text only.
import type { LessonStepJobDto, LessonSummaryDto, LessonTurnInput, LessonViewDto, PadBlockDto, PadViewDto } from "../../api/dto";

export const FIXTURE_LESSON_ID = "fx_lesson_softmax";
export const FIXTURE_ADDITIONS_PAD_ID = "fx_pad_lesson_adds";
const T = "2026-11-21T10:00:00Z";

export const FIXTURE_LESSON_VIEW: LessonViewDto = {
  version: 1,
  lessonId: FIXTURE_LESSON_ID,
  goal: "softmax and cross-entropy: the log undoes the exp",
  learningObjectIds: ["fx_lo_softmax"],
  closed: true,
  closeReason: "goal_reached",
  feed: [
    { kind: "message", text: "Each score becomes a weight: $p_k = e^{h_k} / \\sum_j e^{h_j}$. Taking the log turns the division into a subtraction:\n\n$$\n\\ln p_k = h_k - \\ln \\sum_{j=1}^{n} e^{h_j} = h_k - \\operatorname{LSE}(h_1, h_2, \\ldots, h_n)\n$$\n\nSo the loss for the right class $y$ is the gap between the log-sum-exp and its score.", choices: [] },
    { kind: "check", checkRef: "fx_chk1", node: "n1", question: "If every score goes up by 3, what happens to the loss?", form: "free", choices: [], unanchored: false },
    { kind: "learner", text: "nothing: the log-sum-exp goes up by 3 as well, so the gap stays the same", checkRef: "fx_chk1" },
    { kind: "check_result", checkRef: "fx_chk1", result: "correct", graderFeedback: "Right: a shared shift cancels in $h_y - \\operatorname{LSE}(h)$.", unanchored: false, answerLabel: null },
    { kind: "close", reason: "goal_reached", recap: "Retrieve later: the loss is $\\operatorname{LSE}(h) - h_y$, and a shared shift of the scores leaves it alone.",
      delayedChecks: [{ learningObjectId: "fx_lo_softmax", title: "softmax", purpose: "retention", due: "2026-11-25" }] },
  ],
  plan: [
    { id: "n1", statement: "the log undoes the exp", position: "visited" },
    { id: "n2", statement: "a shared shift leaves the loss alone", position: "visited" },
  ],
  openCheck: null,
  openPrediction: null,
  quickCheck: { learningObjectIds: ["fx_lo_softmax"] },
  inspector: { doctrine: "fx-doctrine", route: "fixture", model: "fixture-teacher", forecasts: [] },
};

/** An open lesson for the lesson screen's run (`?lessonscreen=1`): planned in three steps, at the second, two turns of
 *  the teacher with the learner's question between them, and a prediction open. Invented content. */
export const FIXTURE_OPEN_LESSON_ID = "fx_lesson_dot";
export const FIXTURE_OPEN_LESSON_VIEW: LessonViewDto = {
  version: 1,
  lessonId: FIXTURE_OPEN_LESSON_ID,
  goal: "Dot product",
  learningObjectIds: ["fx_lo_dot"],
  closed: false,
  closeReason: null,
  feed: [
    { kind: "message", text: "You said you already take a dot product component by component, so we start from what it *measures*.", choices: [] },
    { kind: "message", text: "Take $a = (3, 2)$ and $b = (1, 4)$. The part of $b$ along $a$ is a multiple $t\\,a$ chosen so that $b - t\\,a$ is perpendicular to $a$:\n\n$$\na \\cdot (b - t\\,a) = 0 \\quad\\Longrightarrow\\quad t = \\frac{a \\cdot b}{a \\cdot a} = \\frac{11}{13}\n$$", choices: [] },
    { kind: "learner", text: "So t only depends on the angle and the lengths? If b were twice as long, t doubles.", checkRef: null },
    { kind: "message", text: "Yes: $t$ is linear in $b$. Before we check that with numbers, a prediction.", choices: [] },
    { kind: "prediction", node: "n2", prompt: "If $b$ is turned until it is perpendicular to $a$, what happens to its projection?", choices: [] },
  ],
  plan: [
    { id: "n1", statement: "What a dot product measures", position: "visited" },
    { id: "n2", statement: "Projection onto a line", position: "current" },
    { id: "n3", statement: "When the projection is zero", position: "upcoming" },
  ],
  openCheck: null,
  openPrediction: { node: "n2", prompt: "If $b$ is turned until it is perpendicular to $a$, what happens to its projection?", choices: [] },
  quickCheck: { learningObjectIds: ["fx_lo_dot"] },
  inspector: { doctrine: "fx-doctrine", route: "fixture", model: "fixture-teacher", forecasts: ["fx_f1"] },
};

export const FIXTURE_LESSON_SUMMARY: LessonSummaryDto = {
  lessonId: FIXTURE_LESSON_ID,
  title: "softmax + cross-entropy",
  goal: FIXTURE_LESSON_VIEW.goal,
  openedAt: T,
  closed: true,
  closeReason: "goal_reached",
  learningObjectIds: ["fx_lo_softmax"],
  madeFrom: "question",
  additionsPadId: FIXTURE_ADDITIONS_PAD_ID,
};

export function fixtureAdditionsPad(): PadViewDto {
  const block: PadBlockDto = {
    blockId: "fx_b_add1", headVersionId: "fx_b_add1_v1", kind: "text", provenance: "learner", positionKey: "a",
    bodyMd: "why does the gradient not depend on which wrong class got the mass?", payload: {}, day: null,
    createdAt: "2026-11-22T09:00:00Z", updatedAt: "2026-11-22T09:00:00Z", submissions: [],
  };
  return {
    version: 1,
    pad: { padId: FIXTURE_ADDITIONS_PAD_ID, kind: "lesson_additions", title: "your additions · softmax + cross-entropy", kept: false,
      homeDeskId: null, workbenchSessionId: null, lessonId: FIXTURE_LESSON_ID, version: 1, createdAt: T, updatedAt: T },
    blocks: [block],
    anchors: [],
  };
}

/** An opened lesson's first view: the teacher's opening, waiting for the learner. */
function openingView(lessonId: string, goal: string): LessonViewDto {
  return {
    version: 1, lessonId, goal, learningObjectIds: ["fx_lo_softmax"], closed: false, closeReason: null,
    feed: [{ kind: "message", text: "Let's start from the passage you picked: what does dividing every score by $T$ do to the weights?", choices: [] }],
    plan: [{ id: "n1", statement: "temperature reshapes the weights", position: "current" }],
    openCheck: null, openPrediction: null, quickCheck: { learningObjectIds: ["fx_lo_softmax"] },
    inspector: { doctrine: "fx-doctrine", route: "fixture", model: "fixture-teacher", forecasts: [] },
  };
}

export class FixtureLessons {
  readonly calls: Array<{ command: string; input: unknown }> = [];
  private views = new Map<string, LessonViewDto>([[FIXTURE_LESSON_ID, FIXTURE_LESSON_VIEW],
                                                  [FIXTURE_OPEN_LESSON_ID, FIXTURE_OPEN_LESSON_VIEW]]);
  private summaries = new Map<string, LessonSummaryDto>([[FIXTURE_LESSON_ID, FIXTURE_LESSON_SUMMARY]]);
  private count = 0;
  /** lesson.step's jobs: each runs `turn` and is read back by its request id. */
  private steps = new Map<string, LessonStepJobDto>();

  /** A step as a polled job (lesson.step): answers at once; the turn lands on a later poll. */
  step(input: LessonTurnInput & { requestId: string }): LessonStepJobDto {
    this.calls.push({ command: "lesson_step", input });
    const { requestId, ...turn } = input;
    // As the sidecar: the step's input (a reply, an answer) is kept on the request, and the reply says so.
    const keptInput = ["reply", "answer_prediction", "answer_check", "answer_probe"].includes(turn.action);
    const job: LessonStepJobDto = { requestId, status: "running", done: false, sent: true, lessonId: turn.lessonId ?? null,
                                    view: null, kept: false, keptInput, error: null };
    this.steps.set(requestId, job);
    void this.turn(turn).then((view) => {
      const now = this.steps.get(requestId);
      if (now && now.status === "running") this.steps.set(requestId, { ...now, status: "done", done: true, view, lessonId: view.lessonId });
      else if (now) this.steps.set(requestId, { ...now, done: true, kept: true, lessonId: view.lessonId });
    });
    return job;
  }

  stepJob(input: { requestId: string }): LessonStepJobDto {
    const job = this.steps.get(input.requestId);
    if (!job) throw { code: "job_not_found", message: `No step ${input.requestId}.` };
    return job;
  }

  stepCancel(input: { requestId: string }): LessonStepJobDto {
    this.calls.push({ command: "lesson_step_cancel", input });
    const job = this.stepJob(input);
    const cancelled = job.done ? job : { ...job, status: "cancelled" as const };
    this.steps.set(input.requestId, cancelled);
    return cancelled;
  }

  constructor(private readonly delay: (ms: number) => Promise<void> = (ms) => new Promise((resolve) => setTimeout(resolve, ms))) {}

  async turn(input: LessonTurnInput): Promise<LessonViewDto> {
    this.calls.push({ command: "lesson_turn", input });
    if (input.action === "open") {
      // A turn takes a while: the opening tab shows the teacher writing meanwhile.
      await this.delay(900);
      this.count += 1;
      const lessonId = `fx_lesson_opened_${this.count}`;
      const view = openingView(lessonId, "temperature in softmax");
      this.views.set(lessonId, view);
      this.summaries.set(lessonId, { lessonId, title: "temperature in softmax", goal: view.goal, openedAt: "2026-11-23T10:00:00Z", closed: false,
        closeReason: null, learningObjectIds: ["fx_lo_softmax"], madeFrom: input.entry === "reader_selection" ? "selection" : "topic", additionsPadId: null });
      return view;
    }
    const view = this.views.get(String(input.lessonId)) ?? FIXTURE_LESSON_VIEW;
    return view;
  }

  view(input: { lessonId: string }): LessonViewDto {
    this.calls.push({ command: "lesson_view", input });
    const view = this.views.get(input.lessonId);
    if (!view) throw { code: "not_found", message: `No lesson ${input.lessonId}.` };
    return view;
  }

  list(input: { lessonIds?: string[]; learningObjectIds?: string[] }): { lessons: LessonSummaryDto[] } {
    this.calls.push({ command: "lesson_list", input });
    const all = [...this.summaries.values()].reverse();
    return { lessons: all.filter((lesson) => (!input.lessonIds || input.lessonIds.includes(lesson.lessonId))
      && (!input.learningObjectIds || lesson.learningObjectIds.some((lo) => input.learningObjectIds!.includes(lo)))) };
  }
}
