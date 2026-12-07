// UX Phase 2 fix round 4 (whole-stage verify 20261021-134216-8mdDfN item 2):
// classic is base by construction.
//
// Every file this stage changed under screens/ and components/ is listed
// here, each changed behaviour with how classic stays base's:
//   - "simple-only": the behaviour runs only in the simple shell. `evidence`
//     names the gate in the file (a `simpleShell()` branch, the
//     `screenLeavesKey` guard, which answers false in classic, a prop only the
//     simple shell passes, or a component only the simple shell mounts) and
//     `classicVerbatim` the base code the classic branch still runs, which
//     must appear unchanged in both this tree and base (see BASE).
//   - "shared": it runs in both shells, with the reason that is safe.
// The list must match the stage's diff against base exactly (git, when the
// base commit is reachable), so a new change cannot land unlisted.
import { execSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// The stage was built on c80c54cbb (RW7a). At its landing onto main, the
// base became main's tip before the merge (a9ae97e34, the merge's first
// parent: RW5a, both security landings and RW2c on top of c80c54cbb), so
// every check below compares the stage's own changes with the main it
// landed on, and main's later work (figures, the workbench's help, Compare
// with the book's method) is classic's own base (docs/reviews/ux-phase2.md,
// "Landing onto main").
const BASE = "a9ae97e34";
// At RW5b's landing (docs/reviews/reader-workbench-RW5b.md, "Landing onto
// main"), the first later stage to change screens/ and components/, the
// stage's diff stopped being "the tree against BASE": the tree now holds
// RW5b's changes too. The two diff checks below compare BASE with
// UX2_LANDED instead, the main RW5b's landing merge was cut from (558e85ab1,
// that merge's first parent: UX2 landed and recorded, nothing after it), so
// they keep checking exactly UX2's own changes and need no move at later
// landings. The manifest and every check are unchanged; the checks that
// read the tree (gates, classic verbatim in tree and base, the palette)
// still read it.
const UX2_LANDED = "558e85ab1";
const SRC = join(__dirname, "..");
const APP_ROOT = join(SRC, "..");
const REPO_PREFIX = "apps/learnloop-tauri/src/";
// Paths as git prints them relative to the app root (`--relative`, ls-files).
const LOCAL_PREFIX = "src/";

interface Behaviour {
  behaviour: string;
  kind: "simple-only" | "shared";
  /** Each must match the file (or `in`, when the gate lives elsewhere). */
  evidence: RegExp[];
  in?: string;
  /** Base code the classic branch runs, present unchanged in both trees. */
  classicVerbatim?: string[];
  reason?: string;
}

const APP = "app/App.tsx";

export const STAGE_CHANGES: Record<string, Behaviour[]> = {
  "components/CommandPalette.tsx": [
    {
      behaviour: "the palette: plain commands first, the learnloop shell behind >, reset on opening, chrome part",
      kind: "simple-only",
      evidence: [/if \(props\.shell === "simple"\) return <SimpleCommandPalette \{\.\.\.props\} \/>;/, /return <ClassicCommandPalette \{\.\.\.base\} \/>;/],
      reason: "ClassicCommandPalette is base's component verbatim (checked below)"
    }
  ],
  "components/KeyboardHelp.tsx": [
    {
      behaviour: "Keyboard & help (new)",
      kind: "simple-only",
      in: APP,
      evidence: [/onKeyboardHelp: \(\) => setKeysHelpOpen\(true\)/, /\{ id: "keys", label: "Keyboard & help"/],
      reason: "opened only from the simple nav's ⋯ and the simple palette's plain commands"
    }
  ],
  "components/NoticeHost.tsx": [
    { behaviour: "the notice host (new)", kind: "simple-only", in: APP, evidence: [/\{simple && !settingsOpen \? <NoticeHost /] }
  ],
  "components/OutlineAndPlan.tsx": [
    {
      behaviour: "Esc closes the build-plan modal",
      kind: "simple-only",
      evidence: [/const escCloses = simpleShell\(\);/, /if \(escCloses\) onClose\(\);/, /escCloses \? "esc close" : "esc back"/],
      classicVerbatim: ['if (step === "plan") setStep("outline");', "else onClose();"]
    }
  ],
  "components/ShellNav.tsx": [
    {
      behaviour: "the simple nav (new)",
      kind: "simple-only",
      in: "components/ui.tsx",
      evidence: [/if \(shell === "simple" && simpleNav\) \{/]
    }
  ],
  "components/ui.tsx": [
    {
      behaviour: "TerminalFrame draws the simple nav",
      kind: "simple-only",
      evidence: [/shell = "classic",/, /if \(shell === "simple" && simpleNav\) \{/],
      reason: "classic is the default and falls through to base's frame"
    },
    {
      behaviour: "the titlebar is a key scope of its own",
      kind: "simple-only",
      evidence: [/<div className="titlebar" data-tauri-drag-region \{\.\.\.keyScope\("window"\)\}>/],
      reason: "keyScope renders nothing in classic (app/keyScope.ts)"
    },
    {
      behaviour: 'TopTab gains "underhood"',
      kind: "shared",
      // The Lessons place later added its own member after it ("lessons", also a type: classic reaches that tab only
      // from the palette, and no classic tab, key or screen sets it).
      evidence: [/\| "errors" \| "settings" \| "underhood"(?: \| "lessons")?;/],
      reason: "a type: no tab, key or screen of classic sets it"
    }
  ],
  "screens/FeedbackScreen.tsx": [
    { behaviour: "modified keys are the shell's", kind: "simple-only", evidence: [/if \(screenLeavesKey\(event\)\) return;/], reason: "screenLeavesKey is false in classic (keymap.test.ts)" }
  ],
  "screens/KnowledgeMapScreen.tsx": [
    {
      behaviour: "one error per failed feed, with its source and retry",
      kind: "simple-only",
      evidence: [/const simple = simpleShell\(\);/, /useReportQueryError\(snapshotQuery, onError, simple\);/, /if \(simple\) return;/],
      classicVerbatim: [
        "const loadError = snapshotQuery.error ?? historyQuery.error ?? decayQuery.error;",
        "if (loadError) onError(loadError.message);"
      ]
    }
  ],
  "screens/LibraryScreen.tsx": [
    {
      behaviour: "one error per failed read, with its source and retry",
      kind: "simple-only",
      evidence: [/const simple = simpleShell\(\);/, /useReportQueryError\(treeQuery, onError, simple\);/, /if \(simple\) return;/],
      classicVerbatim: [
        "const loadError = treeQuery.error ?? proposalsQuery.error ?? sourceSetsQuery.error;",
        "if (loadError) onError(loadError.message);"
      ]
    },
    {
      behaviour: "databases leave the file tree; the first file is a note",
      kind: "simple-only",
      evidence: [/if \(!data \|\| shellMode\(\) === "classic"\) return data;/, /if \(shell === "classic"\) return firstFilePath\(nodes\);/]
    },
    { behaviour: "modified keys are the shell's", kind: "simple-only", evidence: [/if \(screenLeavesKey\(event\)\) return;/] },
    { behaviour: "onError takes an ErrorReport", kind: "shared", evidence: [/onError: ReportError;/], reason: "a type: classic's onError ignores the report and shows base's toast" }
  ],
  "screens/ProposalsScreen.tsx": [
    { behaviour: "repeat marks", kind: "simple-only", evidence: [/snapshot && simpleShell\(\) \? repeatedPendingProposals/] },
    { behaviour: "modified keys are the shell's", kind: "simple-only", evidence: [/if \(screenLeavesKey\(event\)\) return;/] }
  ],
  "screens/reader/ReaderWorkingPosture.tsx": [
    {
      behaviour: "the palette's ask waits in the workbench",
      kind: "simple-only",
      // The Reader's retirement (phase 2 step 2): the palette's ask summons the desks' companion, so nothing sets
      // askWaiting any more; its default renders the posture as base did.
      evidence: [/askWaiting = null,/],
      reason: "absent (its default, null), the posture renders exactly as base's"
    }
  ],
  "screens/ReaderScreen.tsx": [
    {
      behaviour: "the palette's ask opens Ask from every posture",
      kind: "simple-only",
      in: APP,
      evidence: [/\{\.\.\.\(simple \? \{ askRequest: readerAskRequest \} : \{\}\)\}/],
      reason: "without askRequest (classic) the effects return at once"
    }
  ],
  "screens/SqliteBrowser.tsx": [
    {
      behaviour: "Data's read-only gate",
      kind: "simple-only",
      evidence: [/editGate = false/, /useState\(!editGate\)/],
      reason: "only Under the hood → Data passes editGate; without it every edit path is base's"
    },
    { behaviour: "modified keys are not grid keys", kind: "simple-only", evidence: [/if \(simpleShell\(\) && \(event\.ctrlKey \|\| event\.metaKey \|\| event\.altKey\)\) return;/] }
  ],
  "screens/TodayScreen.tsx": [
    { behaviour: "modified keys are the shell's", kind: "simple-only", evidence: [/if \(screenLeavesKey\(event\)\) return;/] }
  ],
  "screens/UnderTheHoodScreen.tsx": [
    { behaviour: "Under the hood (new)", kind: "simple-only", in: APP, evidence: [/if \(simple && placeOfTab\(tab\) === "underhood"\) \{/] }
  ],
  "components/frameFocus.ts": [
    {
      behaviour: "a clicked chrome control lets go of the focus, back to the body (new)",
      kind: "simple-only",
      in: "components/ShellNav.tsx",
      evidence: [/releaseFocusAfterPointer\(event\);/],
      // Round 6: the simple frame body is not focusable (pinned in reader/intentBoxInShell.test.tsx).
      reason: "called only by the simple nav, its ⋯ rows and Under the hood's list"
    }
  ],
  "screens/underhood/tools.tsx": [
    { behaviour: "Under the hood's tools (new)", kind: "simple-only", in: APP, evidence: [/if \(simple && placeOfTab\(tab\) === "underhood"\) \{/] }
  ]
};

/** Fix round 5: files whose whole change against base is the target rule
 *  (`screenLeavesKey` at the top of each window keydown listener, false in
 *  classic) and, for some, a `keyScope` part (nothing in classic) and their
 *  imports. Checked line by line against base below, so nothing else can hide
 *  in them. */
export const TARGET_RULE_FILES = [
  "components/AddSource.tsx",
  "components/AskOverlay.tsx",
  "components/CommandOverlayFrame.tsx",
  "components/ConnectAI.tsx",
  "components/DialogueProbe.tsx",
  "components/FacetInspector.tsx",
  "components/InspectorOverlay.tsx",
  "components/NewVaultWizard.tsx",
  "components/OpenInSource.tsx",
  "components/PdfReaderPane.tsx",
  "components/pdfSelection/usePdfSelection.ts",
  "components/QuickAddDialog.tsx",
  "components/SessionFinishHud.tsx",
  "components/SourceLibrarySidebar.tsx",
  "components/StudyMapBriefWizard.tsx",
  "components/WriteCardDialog.tsx",
  "screens/CalibrationScreen.tsx",
  "screens/DiagnosticReviewScreen.tsx",
  "screens/ExamScreen.tsx",
  // Removed since (the Golden Path screen); the record stays, since the checks read git history.
  "screens/GoldenPathScreen.tsx",
  "screens/GraphScreen.tsx",
  "screens/IngestScreen.tsx",
  "screens/PracticeScreen.tsx",
  "screens/reader/bareAlt.ts",
  "screens/reader/LibraryPane.tsx",
  "screens/reader/useIntentBox.ts",
  "screens/reader/useReaderCues.ts",
  "screens/reader/useReaderInquiry.ts",
  "screens/reader/useReaderRecap.ts",
  "screens/reader/useReadingProgress.ts",
  "screens/reader/WrapUpOffer.tsx",
  "screens/reader/WrapUpPanel.tsx",
  "screens/reader/YouTubeWatchPanel.tsx",
  "screens/RepairScreen.tsx",
  "screens/ReviewScreen.tsx",
  "screens/StartScreen.tsx",
  "screens/today/DailyPlanView.tsx"
];

const ALLOWED_ADDED = [
  /^import \{ (?:screenLeavesKey|keyScope) \} from "(?:\.\.\/)+app\/(?:keymap|keyScope)";$/,
  /^\s*if \(screenLeavesKey\(\w+(?:, \{[^}]*\})?\)\) return;$/
];
const KEY_SCOPE_SPREAD = / \{\.\.\.keyScope\("[a-z-]+"\)\}/;

function read(path: string): string {
  return readFileSync(join(SRC, path), "utf8");
}

function git(command: string): string | null {
  try {
    return execSync(`git ${command}`, { cwd: APP_ROOT, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] });
  } catch {
    return null;
  }
}

const baseReachable = git(`cat-file -e ${BASE}^{commit}`) !== null && git(`cat-file -e ${UX2_LANDED}^{commit}`) !== null;

function baseFile(path: string): string {
  const text = git(`show ${BASE}:${REPO_PREFIX}${path}`);
  if (text === null) throw new Error(`${path} is not in ${BASE}`);
  return text;
}

describe("classic is base by construction", () => {
  it("names a gate for every simple-only behaviour, and a reason for every shared one", () => {
    for (const [file, behaviours] of Object.entries(STAGE_CHANGES)) {
      expect(behaviours.length, file).toBeGreaterThan(0);
      for (const entry of behaviours) {
        const text = read(entry.in ?? file);
        for (const pattern of entry.evidence) expect(pattern.test(text), `${file}: ${entry.behaviour}: ${pattern}`).toBe(true);
        if (entry.kind === "shared") expect(entry.reason, `${file}: ${entry.behaviour}`).toBeTruthy();
      }
    }
  });

  it("lists exactly the files this stage changed under screens/ and components/", () => {
    if (!baseReachable) return; // a checkout without the base commit has nothing to compare against
    const changed = (git(`diff --relative --name-only ${BASE} ${UX2_LANDED} -- src/screens src/components`) ?? "")
      .split("\n")
      .filter((line) => line && !/\.test\.tsx?$/.test(line) && !line.includes("__snapshots__"))
      .map((line) => line.slice(LOCAL_PREFIX.length));
    expect([...new Set(changed)].sort()).toEqual([...Object.keys(STAGE_CHANGES), ...TARGET_RULE_FILES].sort());
  });

  it("runs base's code in each classic branch, unchanged", () => {
    if (!baseReachable) return;
    for (const [file, behaviours] of Object.entries(STAGE_CHANGES)) {
      for (const entry of behaviours) {
        for (const snippet of entry.classicVerbatim ?? []) {
          expect(read(file).includes(snippet), `${file} still has: ${snippet}`).toBe(true);
          expect(baseFile(file).includes(snippet), `base ${file} has: ${snippet}`).toBe(true);
        }
      }
    }
  });

  it("changes nothing but the target rule and key scopes in the round-5 guard files", () => {
    if (!baseReachable) return;
    for (const file of TARGET_RULE_FILES) {
      const diff = git(`diff -U0 ${BASE} ${UX2_LANDED} -- ${LOCAL_PREFIX}${file}`) ?? "";
      const removed = diff.split("\n").filter((line) => line.startsWith("-") && !line.startsWith("---")).map((line) => line.slice(1));
      const added = diff.split("\n").filter((line) => line.startsWith("+") && !line.startsWith("+++")).map((line) => line.slice(1));
      expect(added.length, `${file} changed`).toBeGreaterThan(0);
      for (const line of added) {
        const allowed = ALLOWED_ADDED.some((pattern) => pattern.test(line)) || (KEY_SCOPE_SPREAD.test(line) && removed.includes(line.replace(KEY_SCOPE_SPREAD, "")));
        expect(allowed, `${file}: an added line that is not the target rule or a key scope: ${line}`).toBe(true);
      }
      for (const line of removed) {
        expect(added.some((candidate) => candidate.replace(KEY_SCOPE_SPREAD, "") === line), `${file}: a removed line: ${line}`).toBe(true);
      }
    }
  });

  it("keeps base's palette component verbatim as the classic palette", () => {
    if (!baseReachable) return;
    const component = (text: string, name: string) => {
      const start = text.indexOf(name);
      const end = text.indexOf("\nfunction readHistory()", start);
      expect(start, name).toBeGreaterThanOrEqual(0);
      return text.slice(start + name.length, end);
    };
    const base = component(baseFile("components/CommandPalette.tsx"), "export function CommandPalette({");
    const classic = component(read("components/CommandPalette.tsx"), "function ClassicCommandPalette({");
    expect(classic).toBe(base);
  });
});

// Fix round 6: round 5's focusable frame body took the focus on every click
// on plain content (the Reader's intent box then ignored the next key). The
// frame body stays unfocusable in both shells, as in base.
it("keeps main.frame-body unfocusable (no tabIndex) in both shells", () => {
  const ui = read("components/ui.tsx");
  const mains = ui.match(/<main className="frame-body"[^>]*>/g) ?? [];
  expect(mains.length).toBeGreaterThanOrEqual(2);
  for (const tag of mains) expect(tag, tag).not.toMatch(/tabIndex/);
});

// ── UX Phase 3: Today (docs/reviews/ux-phase3.md) ─────────────────────────
//
// The same shape for UX Phase 3's own changes under screens/ and components/:
// every changed file is listed with how classic stays base's (each new
// behaviour is simple-only, gated where named; a shared one says why it is
// safe). BASE and UX2_LANDED above are UX2's and do not move. UX3's own files
// are found by its commits (subjects starting "UX Phase 3") after the stage's
// base, so a later landing on main changes nothing here and needs no move.
const UX3_BASE = "e9d4de1aa";

export const UX3_CHANGES: Record<string, Behaviour[]> = {
  "components/GoalBanner.tsx": [
    {
      behaviour: "the banner's own standing rule is exported for the goal card",
      kind: "shared",
      evidence: [/export function statusOf\(attainment: number \| null\)/],
      reason: "an export only: the banner draws the same in both shells, and only the simple Today's goal card imports it"
    }
  ],
  "components/GoalCard.tsx": [
    {
      behaviour: "the goal card (new)",
      kind: "simple-only",
      in: "screens/today/TodayPlace.tsx",
      evidence: [/<GoalCard goal=\{primaryGoal\}/],
      reason: "mounted only by TodayPlace, which only the simple shell mounts"
    }
  ],
  "screens/today/TodayPlace.tsx": [
    {
      behaviour: "Today as one place: Start and Today merged (new)",
      kind: "simple-only",
      in: APP,
      evidence: [/if \(simple && tab === "start"\) return todayPlace\(\);/, /if \(simple\) return todayPlace\(\);/],
      reason: "classic falls through to StartScreen and TodayScreen, unchanged"
    }
  ],
  "components/InboxStrip.tsx": [
    {
      behaviour: "fix round 1 (F5): a count-free rendering for Today's expanded captures",
      kind: "simple-only",
      in: "screens/today/TodayPlace.tsx",
      evidence: [/<InboxStrip subjects=\{subjects\} onAsk=\{onAsk\} countFree \/>/],
      reason: "only TodayPlace passes countFree; without it (classic's strip) the counts render exactly as before"
    }
  ],
  "screens/ReaderScreen.tsx": [
    {
      behaviour: "fix round 1 (F3): an opened passage may name the reading it was found on",
      kind: "simple-only",
      in: APP,
      evidence: [/setReaderSource\(\{ card, spanId, reading \}\);/],
      reason: "only Today's threads (openPassageNow, simple-only) set reading; without it openSource is called with no options, as in base"
    }
  ],
  "screens/reader/useReaderWorkbench.ts": [
    {
      behaviour: "Today's resume ▸ asks the workbench to resume a problem",
      kind: "simple-only",
      in: APP,
      evidence: [/\.\.\.\(simple\s*\?\s*\{ resumeProblem: readerResume,/],
      reason: "only the simple shell passes resumeProblem; without it the effect returns at once"
    }
  ]
};

/** App's classic paths that UX3 kept: the session-first notices (implicit
 *  sessions are the simple shell's) and Start and Today themselves. */
const UX3_APP_CLASSIC = [
  'needSession("practice");',
  'needSession("exercise");',
  'needSession("checkMe");',
  'needSession("redo");',
  'needSession("primed");',
  'if (shellRef.current === "classic") needSession("quickCheck");',
  "<StartScreen",
  "<TodayScreen"
];

describe("UX Phase 3 keeps classic base's", () => {
  it("names a gate for every simple-only behaviour, and a reason for every shared one", () => {
    for (const [file, behaviours] of Object.entries(UX3_CHANGES)) {
      expect(behaviours.length, file).toBeGreaterThan(0);
      for (const entry of behaviours) {
        const text = read(entry.in ?? file);
        for (const pattern of entry.evidence) expect(pattern.test(text), `${file}: ${entry.behaviour}: ${pattern}`).toBe(true);
        if (entry.kind === "shared") expect(entry.reason, `${file}: ${entry.behaviour}`).toBeTruthy();
      }
    }
  });

  it("gates every implicit session on the simple shell and keeps classic's notices and screens", () => {
    const app = read(APP);
    for (const snippet of UX3_APP_CLASSIC) expect(app.includes(snippet), snippet).toBe(true);
    // Every call that starts an implicit session sits in a simple-shell branch.
    // Fix round 1 (F1): the actions go through withImplicitSession (the start
    // bound to its vault), whose own one call is the helper's body.
    const lines = app.split("\n");
    const helper = lines.findIndex((line) => /function withImplicitSession\(/.test(line));
    expect(helper).toBeGreaterThan(-1);
    const calls = lines
      .map((line, index) => ({ line, index }))
      .filter(({ line }) => /\b(?:withImplicitSession|implicitSession)\(/.test(line) && !/function (?:withImplicitSession|implicitSession)\(/.test(line))
      .filter(({ line, index }) => !(index > helper && index <= helper + 4 && /void implicitSession\(\)/.test(line)));
    expect(calls.length).toBeGreaterThanOrEqual(6);
    for (const { index } of calls) {
      const context = lines.slice(Math.max(0, index - 3), index + 1).join("\n");
      expect(/shellRef\.current === "simple"/.test(context), `an implicit start at line ${index + 1} is gated`).toBe(true);
    }
  });

  it("lists exactly the files UX3's commits changed under screens/ and components/", () => {
    if (git(`cat-file -e ${UX3_BASE}^{commit}`) === null) return;
    const commits = (git(`log --format=%H -E --grep="^UX Phase 3" ${UX3_BASE}..HEAD`) ?? "").split("\n").filter(Boolean);
    const changed = new Set<string>();
    for (const commit of commits) {
      for (const line of (git(`show --relative --name-only --format= ${commit} -- src/screens src/components`) ?? "").split("\n")) {
        if (line && !/\.test\.tsx?$/.test(line) && !line.includes("__snapshots__")) changed.add(line.slice(LOCAL_PREFIX.length));
      }
    }
    if (commits.length === 0) return; // a checkout without UX3's history has nothing to compare against
    expect([...changed].sort()).toEqual(Object.keys(UX3_CHANGES).sort());
  });
});
