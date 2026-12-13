#!/usr/bin/env python3
"""Strictly validate desktop-module coverage, metadata, links, and reproducibility."""

from __future__ import annotations

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

import desktop_generate as generator
import generated_provenance


REPO_ROOT = generator.REPO_ROOT
VAULT_ROOT = generator.VAULT_ROOT
CATALOG_ROOT = generator.CATALOG_ROOT
REQUIRED_FRONTMATTER = {
    "title",
    "type",
    "status",
    "refactor_status",
    "version",
    "source_paths",
    "generated",
    "generated_at",
    "tags",
}
MODULE_FRONTMATTER = {
    "module",
    "language",
    "area",
    "source_path",
    "activation_kind",
    "activation_evidence",
}
MODULE_HEADINGS = {
    "Why this module exists",
    "Source facts",
    "Activation and status evidence",
    "Public API",
    "Internal implementation anchors",
    "Who imports or calls it",
    "Dependencies",
    "Larger desktop and workflow participation",
    "Tests that define behavior",
    "Modification guidance",
}
AREA_HEADINGS = {"Responsibility", "Child areas", "Direct modules", "Modification guidance", "Related notes"}
CATALOG_HEADINGS = {
    "Runtime bridge",
    "Area maps",
    "Status and evidence",
    "Find a desktop module",
    "How to change the desktop safely",
    "Maintenance",
}


def split_frontmatter(path: Path) -> tuple[dict[str, Any], str]:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError("missing opening YAML delimiter")
    parts = text.split("---", 2)
    if len(parts) != 3:
        raise ValueError("missing closing YAML delimiter")
    data = YAML(typ="safe").load(parts[1])
    if not isinstance(data, dict):
        raise ValueError("frontmatter is not a mapping")
    return data, parts[2]


def headings(text: str) -> set[str]:
    result: set[str] = set()
    for match in re.finditer(r"^#{1,6}\s+(.+?)\s*$", text, re.MULTILINE):
        result.add(re.sub(r"[`*_]", "", match.group(1)).strip())
    return result


def prose_without_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return re.sub(r"`[^`\n]*`", "", text)


def note_index() -> tuple[dict[str, Path], dict[str, list[Path]]]:
    by_path: dict[str, Path] = {}
    by_stem: dict[str, list[Path]] = defaultdict(list)
    for path in VAULT_ROOT.rglob("*.md"):
        key = path.relative_to(VAULT_ROOT).with_suffix("").as_posix()
        by_path[key] = path
        by_stem[path.stem].append(path)
    return by_path, dict(by_stem)


def resolve_wikilink(source: Path, target: str, by_path: dict[str, Path], by_stem: dict[str, list[Path]]) -> Path | None:
    target = target.strip()
    if not target:
        return source
    if target in by_path:
        return by_path[target]
    candidate = (source.parent / target).resolve()
    try:
        key = candidate.relative_to(VAULT_ROOT).as_posix()
    except ValueError:
        key = ""
    if key in by_path:
        return by_path[key]
    matches = by_stem.get(Path(target).name, [])
    return matches[0] if len(matches) == 1 else None


def validate_links(paths: list[Path]) -> tuple[list[str], int, int, int]:
    errors: list[str] = []
    wikilinks = 0
    fragments = 0
    markdown_links = 0
    by_path, by_stem = note_index()
    for path in paths:
        text = path.read_text(encoding="utf-8")
        prose = prose_without_code(text)
        for match in re.finditer(r"\[\[([^\]]+)\]\]", prose):
            inside = match.group(1)
            target_fragment = inside.split("|", 1)[0]
            target, separator, fragment = target_fragment.partition("#")
            destination = resolve_wikilink(path, target, by_path, by_stem)
            wikilinks += 1
            if destination is None:
                errors.append(f"{path.relative_to(REPO_ROOT)}: unresolved Wikilink [[{inside}]]")
                continue
            if not separator:
                continue
            fragments += 1
            target_text = destination.read_text(encoding="utf-8")
            if fragment.startswith("^"):
                if fragment not in target_text:
                    errors.append(f"{path.relative_to(REPO_ROOT)}: missing block #{fragment} in {destination.relative_to(REPO_ROOT)}")
            else:
                normalized = re.sub(r"[`*_]", "", fragment).strip()
                if normalized not in headings(target_text):
                    errors.append(f"{path.relative_to(REPO_ROOT)}: missing heading #{fragment} in {destination.relative_to(REPO_ROOT)}")

        for raw in re.findall(r"(?<!!)\[[^\]]+\]\(([^)]+)\)", prose):
            target = raw.strip().split("#", 1)[0]
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            markdown_links += 1
            destination = (path.parent / target).resolve()
            if not destination.exists():
                errors.append(f"{path.relative_to(REPO_ROOT)}: missing Markdown target {raw}")
    return errors, wikilinks, fragments, markdown_links


def main() -> int:
    if sys.argv[1:]:
        print("usage: desktop_validate.py", file=sys.stderr)
        return 2
    pairs = generator.source_files()
    sources = [path.resolve() for path, _ in pairs]
    ts_sources = [path for path, language in pairs if language == "TypeScript"]
    rust_sources = [path for path, language in pairs if language == "Rust"]
    expected_modules = {
        generator.note_path(path.resolve(), language): path.resolve()
        for path, language in pairs
    }
    areas = sorted({generator.area_for(path, language) for path, language in pairs})
    expected_areas = {generator.area_note_path(area) for area in areas}
    catalog = CATALOG_ROOT / "Desktop Module Catalog.md"
    expected = set(expected_modules) | expected_areas | {catalog}
    actual = set(CATALOG_ROOT.rglob("*.md")) if CATALOG_ROOT.exists() else set()
    errors: list[str] = []
    audited_infos = generator.collect_infos()
    activation_counts: dict[str, int] = defaultdict(int)
    for info in audited_infos.values():
        activation_counts[info.activation_kind] += 1

    # The inventory and activation counts are review gates: a new desktop file
    # must be classified by the activation audit before these numbers change.
    # followups-nov1c: HiddenNotesSettings.tsx (Settings) and ScopeFromPassage.tsx (the Notes rail);
    # RW5d P3: components/askFigures.tsx (show me in the Ask panel); teacher TE1: LessonScreen.tsx;
    # teacher TE1b: screens/today/LessonSuggestionCard.tsx (Today's lesson suggestion card).
    # Reader RW5c: screens/reader/figures/figureLabels.tsx (a checked figure's code-owned labels).
    # Teacher TE2-log: screens/lessonActivity.ts (the lesson screen's activity intervals; entry-reachable).
    # Mobile v2 V2 adds screens/feedback/answerExposureGate.ts.
    # Teacher TE3b: screens/today/LessonOfferBlock.tsx (the offer card as a block of Today's plan; entry-reachable).
    # Mobile v2 V4 (Codex review F8): screens/reader/visitClock.ts (the Reader visit's clock, shared with the phone).
    # Owner captures (Nov 8): screens/workbench/BookPassage.tsx (the book's way, shown in Workbench help).
    # Instruct hand-off IH1, IH3: screens/today/LessonOfferPage.tsx and screens/today/SomethingElse.tsx.
    # Instruct hand-off IH6: screens/today/QuestionInProgress.tsx.
    # Recognition and effort RE0: screens/attemptClock.ts and screens/useAttemptClock.ts (the attempt's active clock).
    # Refactor C5 removed six with the Golden Path: GoldenPathScreen.tsx, GoldenPathSetup.tsx, TriageDecisionAid.tsx,
    # ExemplarConfirmDialog.tsx, WhyDiagnosisOverlay.tsx and fixtures/goldenpath/index.ts.
    # Teach hand-offs (Nov 14): app/checkHandoff.ts (a diagnostic check's hand-off to a Teacher lesson; entry-reachable).
    # Student-journey fixes (Nov 14): components/NewSubjectControl.tsx (create a subject where none exists).
    # Waiting you can see (Nov 19): components/Waiting.tsx and copy/waiting.ts (the shared waiting indicator; entry-reachable).
    # Broken controls, second round (Reader): components/scrollWithin.ts (a Reader scroll moves its own pane, never the shell).
    # The one OK to use AI: app/aiOk.ts (requests waiting for the sheet's answer; entry-reachable).
    # What comes next, dated: app/nextPractice.ts (what comes next, dated; entry-reachable, shared with the phone).
    # An honest wait: app/waitDetail.ts (a wait's lines from recorded facts; entry-reachable, shared with the phone).
    # Reader workbench v2 RD1 (the desks): screens/desks/ DeskShell.tsx, Shelf.tsx, geometry.ts, lifecycle.tsx,
    # outbox.ts, keys/router.ts, keys/listeners.ts, model/workspace.ts, windows/SourceWindow.tsx,
    # windows/PanelWindow.tsx and api/poller.ts (entry-reachable through the Reader place's lazy DeskShell);
    # fixtures/desks/ sources.ts, workspace.ts, fakeCore.ts and harness.tsx (the synthetic workspace and the
    # visual harness page; vitest-support).
    # A source kind is one row: api/sourceKinds.ts (generated from SOURCE_KINDS; entry-reachable).
    # Reader workbench v2 RD2 (the overview): screens/desks/overview/ engine.ts, controller.ts, Card.tsx,
    # links.ts and miniature.ts (entry-reachable through DeskShell).
    # Reader workbench v2 RD4b (the scratchpads): screens/desks/pads/ model.ts, stickyTabs.ts, host.ts,
    # PadStackWindow.tsx, PadOverlays.tsx, SketchCanvas.tsx, DrainPanel.tsx, PassageMarks.tsx and
    # screens/desks/fitMath.tsx (entry-reachable through DeskShell); fixtures/desks/pads.ts (vitest-support).
    # Reader workbench v2 RD5b (the context menu): screens/desks/menu/ model.ts, ContextMenu.tsx, verbs.ts and
    # KnowsPanel.tsx (entry-reachable through DeskShell).
    # Reader workbench v2 RD6b (the goal lens): screens/desks/goal/ model.ts, controller.ts, GoalBand.tsx, marks.tsx,
    # PathView.tsx and GoalLayer.tsx (entry-reachable through DeskShell); fixtures/desks/goal.ts (vitest-support).
    # RD8a: the eight screens/desks/pen modules (recognizer, input, geometry, host, live, PenLayer, inkCache, InkLine).
    # Reader workbench v2 RD9a (lesson windows): screens/LessonView.tsx (the lesson screen's content, extracted) and
    # screens/desks/lesson/ model.ts, host.ts, LessonPaper.tsx and PathLessonRow.tsx (entry-reachable);
    # fixtures/desks/lessons.ts (vitest-support).
    # The notebook frame (NotebookFrame.tsx, bridge.ts), pad cells (PadCell.tsx, padNotebooks.ts, menuBridge.ts) and
    # notebook lessons (LessonNotebook.tsx).
    # Reader workbench v2 RD10 (video and carried polish): screens/desks/video/ model.ts, desk.ts, ChaptersPanel.tsx,
    # VideoWindow.tsx, FollowChip.tsx and followLens.ts, and screens/desks/carried/related.ts (entry-reachable);
    # fixtures/desks/video.ts (vitest-support).
    # RD5's fix round: screens/desks/menu/ExerciseSheet.tsx (Make it practice on an exercise; entry-reachable).
    # RD-retire parity (side by side): screens/desks/sideBySide/pairs.ts. RD-retire parity's real-body tests:
    # fixtures/desks/realDesk.tsx (vitest-support).
    # RD-retire parity (rows 2034, 2039): screens/desks/problem/ problemPads.ts and ProblemPad.tsx,
    # screens/desks/companion/companionFigures.tsx and screens/reader/figures/sharedParams.ts (entry-reachable);
    # fixtures/desks/figures.ts and workbench.ts (vitest-support).
    # Reader workbench v2 RD7 (inline cold checks): screens/desks/checks/ model.ts, controller.ts, CheckCard.tsx and
    # VeilLayer.tsx (entry-reachable); fixtures/desks/checks.ts (vitest-support).
    # RD-retire's loose ends: fixtures/desks/realApp.tsx (the whole app over the real desks; vitest-support).
    # RD-retire phase 2, step 1: screens/desks/source/ScopedSource.tsx and types.ts (entry-reachable).
    # RD-retire phase 2, step 2: screens/ReaderScreen.tsx, screens/reader/readerKeys.ts and searchBasis.ts deleted;
    # screens/desks/model/restore.ts (entry-reachable) and fixtures/deskShellStub.tsx (vitest-support) added.
    # Reader workbench v3 and daily adherence: 25 entry-reachable modules (screens/desks StackedSpines, deskEventBus,
    # useWb3Desk, whispers, companion/PreRevealHunchBox, pads/ ClipAccumulatorRail, CompareTableBlock,
    # EphemeralSandboxPopover, LensPalette, SpokenBlock, source/ CheckpointSynthesis, FluidPeekCard, FormulaDagCard,
    # PaperWeaverBridge, PinStrip, ScimSkimBar, SymbolGlossPopover; knowledgeMap/TransparencyStrip; practice/
    # FrictionReactionChips, MotivationAnchorToggle; reader/ReadingPathMap; today/ CalmDailyRings, IgnitionLaunchCard,
    # ZeroSighWrapUp, useAdherenceSurface), on a main already at 438 with 24 vitest-support files.
    # Progress in words and the jargon sweep: app/goalWords.ts, app/progressWords.ts, components/ProgressWords.tsx
    # (entry-reachable) and fixtures/learnerText.ts (vitest-support).
    # Settings cleared: fixtures/settings.ts (vitest-support).
    # Teacher TE6 round 5 (held items): copy/heldNotice.ts and components/HeldNotice.tsx (entry-reachable).
    # A check's veiled book reads refreshed in place (RD7-96, RD7-97): api/readGeneration.ts (entry-reachable).
    # Lessons you can find: screens/lessons/LessonsPage.tsx, screens/lessons/lessonWords.ts, screens/lessonStep.ts,
    # screens/today/offerWords.tsx and screens/feedback/teachMe.ts (entry-reachable).
    # Lesson steps LS0: screens/lessonRecovery.ts, the unresolved lesson words (entry-reachable).
    # Reveal adjudication stage 1b: app/helpReveals.ts and screens/feedback/HelpReveals.tsx (entry-reachable).
    # The Reader's shared watch over the book cards and the companion's whole-block preview:
    # screens/reader/bookCardWatch.ts and screens/desks/companion/answerPreview.ts (entry-reachable).
    # A lesson reply not opened yet: app/lessonReplyView.ts, app/useReadAgainOnReturn.ts and copy/lessonReplies.ts
    # (entry-reachable).
    if len(ts_sources) != 483:
        errors.append(f"source inventory drift: expected 483 TypeScript/TSX files, found {len(ts_sources)}")
    if len(rust_sources) != 6:
        errors.append(f"source inventory drift: expected 6 authored Rust modules, found {len(rust_sources)}")
    for path in sorted(expected - actual):
        errors.append(f"missing expected note: {path.relative_to(REPO_ROOT)}")
    for path in sorted(actual - expected):
        errors.append(f"unexpected note: {path.relative_to(REPO_ROOT)}")
    errors.extend(generated_provenance.note_errors())

    covered_sources: dict[str, list[Path]] = defaultdict(list)
    yaml_checked = 0
    for path in sorted(actual):
        try:
            frontmatter, body = split_frontmatter(path)
        except Exception as error:
            errors.append(f"{path.relative_to(REPO_ROOT)}: invalid YAML frontmatter: {error}")
            continue
        yaml_checked += 1
        missing = REQUIRED_FRONTMATTER - set(frontmatter)
        if missing:
            errors.append(f"{path.relative_to(REPO_ROOT)}: missing frontmatter keys {sorted(missing)}")
        if frontmatter.get("status") != "current":
            errors.append(f"{path.relative_to(REPO_ROOT)}: status must be current")
        if frontmatter.get("generated") is not True:
            errors.append(f"{path.relative_to(REPO_ROOT)}: generated must be boolean true")
        if not isinstance(frontmatter.get("generated_at"), str):
            errors.append(f"{path.relative_to(REPO_ROOT)}: generated_at must be a quoted string")
        errors.extend(generated_provenance.stamp_errors(frontmatter, body, str(path.relative_to(REPO_ROOT))))
        if not isinstance(frontmatter.get("tags"), list) or not frontmatter.get("tags"):
            errors.append(f"{path.relative_to(REPO_ROOT)}: tags must be a non-empty list")
        source_paths = frontmatter.get("source_paths")
        if not isinstance(source_paths, list) or not source_paths:
            errors.append(f"{path.relative_to(REPO_ROOT)}: source_paths must be a non-empty list")
        else:
            for source_path in source_paths:
                if not isinstance(source_path, str) or not (REPO_ROOT / source_path).exists():
                    errors.append(f"{path.relative_to(REPO_ROOT)}: source path does not exist: {source_path!r}")

        note_type = frontmatter.get("type")
        if note_type == "desktop-module-reference":
            missing_module = MODULE_FRONTMATTER - set(frontmatter)
            if missing_module:
                errors.append(f"{path.relative_to(REPO_ROOT)}: missing module keys {sorted(missing_module)}")
            source_path = frontmatter.get("source_path")
            if isinstance(source_path, str):
                covered_sources[source_path].append(path)
                source = (REPO_ROOT / source_path).resolve()
                if source not in sources:
                    errors.append(f"{path.relative_to(REPO_ROOT)}: source_path is outside the live inventory: {source_path}")
                else:
                    audited = audited_infos[source]
                    if frontmatter.get("refactor_status") != audited.refactor_status:
                        errors.append(
                            f"{path.relative_to(REPO_ROOT)}: refactor_status does not match audited {audited.refactor_status}"
                        )
                    if frontmatter.get("activation_kind") != audited.activation_kind:
                        errors.append(
                            f"{path.relative_to(REPO_ROOT)}: activation_kind does not match audited {audited.activation_kind}"
                        )
                    if frontmatter.get("activation_evidence") != audited.activation_evidence:
                        errors.append(f"{path.relative_to(REPO_ROOT)}: activation_evidence is stale")
                    language = "TypeScript" if source.is_relative_to(generator.TS_ROOT) else "Rust"
                    if generator.note_path(source, language) != path:
                        errors.append(f"{path.relative_to(REPO_ROOT)}: note path does not mirror {source_path}")
            missing_headings = MODULE_HEADINGS - headings(body)
            if missing_headings:
                errors.append(f"{path.relative_to(REPO_ROOT)}: missing module headings {sorted(missing_headings)}")
        elif note_type == "desktop-area-map":
            if frontmatter.get("refactor_status") != "ACTIVE":
                errors.append(f"{path.relative_to(REPO_ROOT)}: current all-active area must be ACTIVE")
            missing_headings = AREA_HEADINGS - headings(body)
            if missing_headings:
                errors.append(f"{path.relative_to(REPO_ROOT)}: missing area headings {sorted(missing_headings)}")
        elif note_type == "map-of-content" and path == catalog:
            if frontmatter.get("refactor_status") != "ACTIVE":
                errors.append(f"{path.relative_to(REPO_ROOT)}: current all-active catalog must be ACTIVE")
            missing_headings = CATALOG_HEADINGS - headings(body)
            if missing_headings:
                errors.append(f"{path.relative_to(REPO_ROOT)}: missing catalog headings {sorted(missing_headings)}")
        else:
            errors.append(f"{path.relative_to(REPO_ROOT)}: unexpected type {note_type!r}")

    expected_source_paths = {source.relative_to(REPO_ROOT).as_posix() for source in sources}
    for source_path in sorted(expected_source_paths):
        notes = covered_sources.get(source_path, [])
        if len(notes) != 1:
            errors.append(f"source coverage must be 1:1 for {source_path}: found {len(notes)} notes")
    for source_path, notes in sorted(covered_sources.items()):
        if source_path not in expected_source_paths:
            errors.append(f"catalog covers unexpected source {source_path}")
        if len(notes) != 1:
            errors.append(f"duplicate source coverage for {source_path}: {len(notes)} notes")

    expected_activation_counts = {
        # Mobile v2 V2: screens/feedback/answerExposureGate.ts, the pure gate split out for the phone.
        # Teacher TE3b: screens/today/LessonOfferBlock.tsx.
        # Owner captures (Nov 8): screens/workbench/BookPassage.tsx. IH1, IH3: LessonOfferPage.tsx, SomethingElse.tsx.
        # IH6: QuestionInProgress.tsx. RE0: attemptClock.ts, useAttemptClock.ts. C5: the six Golden Path files left.
        # Waiting you can see: components/Waiting.tsx, copy/waiting.ts. Reader scrolls: components/scrollWithin.ts.
        # The one OK to use AI: app/aiOk.ts. What comes next, dated: app/nextPractice.ts. An honest wait: app/waitDetail.ts.
        # RD1: the ten screens/desks modules and api/poller.ts; api/sourceKinds.ts (a source kind is one row).
        # RD2: the five screens/desks/overview modules.
        # RD4b: the seven screens/desks/pads modules and screens/desks/fitMath.tsx.
        # RD5b: the four screens/desks/menu modules. RD6b: the six screens/desks/goal modules.
        # RD8a: the eight screens/desks/pen modules.
        # The notebook frame: screens/desks/notebook/NotebookFrame.tsx and bridge.ts. Pad cells: PadCell.tsx,
        # padNotebooks.ts and menuBridge.ts. Notebook lessons: LessonNotebook.tsx.
        # RD9a: screens/LessonView.tsx and the four screens/desks/lesson modules.
        # RD10: the six screens/desks/video modules and screens/desks/carried/related.ts.
        # RD5's fix round: screens/desks/menu/ExerciseSheet.tsx.
        # RD-retire parity (side by side): screens/desks/sideBySide/pairs.ts. Rows 2034, 2039: problemPads.ts,
        # ProblemPad.tsx, companionFigures.tsx and sharedParams.ts. RD7: the four screens/desks/checks modules. RD7's fix round: checks/hold.ts,
        # checks/holdContext.ts and app/checkGate.tsx.
        # RD-retire phase 2, step 1: screens/desks/source/ScopedSource.tsx and types.ts.
        # RD-retire phase 2, step 2: ReaderScreen.tsx, readerKeys.ts and searchBasis.ts deleted, model/restore.ts added,
        # and fixtures/readerRenderView.ts read by tests alone now (the old screen's offline demo went with it).
        # RD-retire's review fix round: screens/reader/readingReports.ts (reading reports bound to their vault).
        # Progress in words: app/goalWords.ts, app/progressWords.ts, components/ProgressWords.tsx.
        # Teacher TE6 round 5: copy/heldNotice.ts and components/HeldNotice.tsx.
        # RD7-96, RD7-97: api/readGeneration.ts.
        # Lessons you can find: lessons/LessonsPage.tsx, lessons/lessonWords.ts, lessonStep.ts, today/offerWords.tsx,
        # feedback/teachMe.ts.
        # Calm Daily Rings motion (owner, Dec 7): screens/today/ringMotion.ts.
        # Lesson steps LS0: screens/lessonRecovery.ts.
        # Reveal adjudication stage 1b: app/helpReveals.ts, screens/feedback/HelpReveals.tsx.
        # The Reader's shared watch over the book cards and the companion's whole-block preview:
        # screens/reader/bookCardWatch.ts, screens/desks/companion/answerPreview.ts.
        # A lesson reply not opened yet, said on Today and on the practice screen: app/lessonReplyView.ts,
        # app/useReadAgainOnReturn.ts, copy/lessonReplies.ts.
        "entry-reachable build graph": 453,
        # RW5d P2 sketch compartment: sketch.worker.ts and sketchWorkerCore.ts, bundled by vite.config.mjs.
        "bundled worker entry": 2,
        "compiler-implicit": 2,
        # RD1: fixtures/desks (sources, workspace, fakeCore, harness). RD4b: fixtures/desks/pads.ts. RD6b: fixtures/desks/goal.ts.
        # RD9a: fixtures/desks/lessons.ts. RD10: fixtures/desks/video.ts. RD-retire: fixtures/desks/realDesk.tsx, figures.ts and workbench.ts. RD7: fixtures/desks/checks.ts.
        # RD-retire's loose ends: fixtures/desks/realApp.tsx. RD-retire phase 2, step 2: fixtures/deskShellStub.tsx and
        # fixtures/readerRenderView.ts.
        # The jargon sweep: fixtures/learnerText.ts (the learner-text scan the deny-list and nouns tests share).
        # Settings cleared: fixtures/settings.ts (a filled Settings payload for the Settings screen's tests).
        "vitest-support": 26,
        "native-entry-reachable": 6,
    }
    if dict(activation_counts) != expected_activation_counts:
        errors.append(
            f"activation audit drift: expected {expected_activation_counts}, found {dict(activation_counts)}"
        )
    status_counts: dict[str, int] = defaultdict(int)
    for info in audited_infos.values():
        status_counts[info.refactor_status] += 1
    if dict(status_counts) != {"ACTIVE": 489}:
        errors.append(f"lifecycle classification drift requires review: {dict(status_counts)}")

    link_errors, wikilinks, fragments, markdown_links = validate_links(sorted(actual))
    errors.extend(link_errors)
    reproducible = subprocess.run(
        [sys.executable, str(REPO_ROOT / "docs/learnloop-architecture-vault/_scripts/desktop_generate.py"), "--check"],
        cwd=REPO_ROOT,
        text=True,
        capture_output=True,
    )
    if reproducible.returncode != 0:
        errors.append("reproducibility check failed:\n" + reproducible.stderr.strip())

    if errors:
        print(f"Desktop catalog validation failed with {len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print(
        "Desktop catalog validation passed: "
        f"{len(ts_sources)}/{len(ts_sources)} TypeScript/TSX + "
        f"{len(rust_sources)}/{len(rust_sources)} Rust modules, "
        f"{len(areas)} area maps, {yaml_checked} YAML documents, "
        f"status audit ACTIVE={status_counts['ACTIVE']} "
        f"({activation_counts['entry-reachable build graph']} entry-build + "
        f"{activation_counts['bundled worker entry']} bundled-worker + "
        f"{activation_counts['compiler-implicit']} compiler-implicit + "
        f"{activation_counts['vitest-support']} vitest-support + "
        f"{activation_counts['native-entry-reachable']} native-entry), "
        f"{wikilinks} Wikilinks ({fragments} fragments), "
        f"{markdown_links} Markdown/source links, reproducible byte-for-byte"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
