"""Read-only collection for reveal_adjudication_stored; never a product writer."""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime
import hashlib
import json
from typing import Any

from learnloop.db import evidence_order

KINDS = ("tutor", "hint", "teacher", "reader")
VERSION = "reveal-stored-v1"


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def decoded(value: Any, default=None):
    return json.loads(value) if isinstance(value, str) and value else (default if value is None else value)


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass
class Sample:
    kind: str
    source_id: str
    item_id: str
    shown: str
    stem: str
    criteria: list[dict]
    answer_key: Any
    at: str
    stored_score: float | None = None
    reconstructed_score: float | None = None
    stored_decision: bool | None = None
    threshold: float = 0.8
    item_basis: str = "current_item_unpinned"
    attempt_id: str | None = None
    primed: bool | None = None
    attempt_link: str = "none"
    administration_id: str | None = None
    threshold_035_applies: bool = False
    linked_reveal_amount: float | None = None
    linked_source_review_amount: float | None = None
    reconstructed_decision: bool | None = None

    @property
    def id(self):
        return digest([VERSION, asdict(self)])

    @property
    def score(self):
        return self.stored_score if self.stored_score is not None else self.reconstructed_score


def rows(connection, table):
    if not connection.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone():
        return []
    # The table names are literals supplied by this module, never CLI input.
    # An exposure row's place in the evidence order is not part of what this collection reads.
    return [evidence_order.hide(dict(row)) for row in connection.execute(f'SELECT * FROM "{table}"')]


def collect(vault, connection):
    from learnloop.tutor.reader_modes import displayed_text
    from learnloop.tutor.tutor_qa import answer_leak_overlap
    from learnloop.vault.models import resolved_rubric
    from learnloop.vault.models import PracticeItem
    from learnloop.vault.hashes import practice_item_hash

    samples, omissions = [], Counter()
    attempts = sorted(rows(connection, "practice_attempts"), key=lambda r: (instant(r["created_at"]), r["id"]))
    contracts = {r["id"]: decoded(r["contract_json"]) for r in rows(connection, "assessment_contract_versions")}
    snapshots = {}
    for r in rows(connection, "practice_item_snapshots"):
        payload = decoded(r["item_json"])
        snapshots[practice_item_hash(PracticeItem.model_validate(payload))] = payload
    reveals = rows(connection, "reveal_events")

    def item_data(item_id, row=None):
        row = row or {}
        contract = contracts.get(row.get("assessment_contract_version_id"))
        if contract and contract.get("practice_item_id") == item_id:
            return contract, "pinned_contract"
        snapshot = snapshots.get(row.get("practice_item_hash"))
        if snapshot and snapshot.get("id") == item_id:
            return snapshot, "pinned_snapshot"
        item = vault.practice_items.get(item_id)
        if item is None:
            return {}, "missing_item"
        payload = item.model_dump(mode="json")
        payload["grading_rubric"] = resolved_rubric(vault, item).model_dump(mode="json")
        if row.get("practice_item_hash"):
            if row["practice_item_hash"] != practice_item_hash(item):
                return {}, "missing_pinned_revision"
            return payload, "matching_item_hash"
        return payload, "current_item_unpinned"

    def add(kind, row, item_id, shown, *, data=None, basis=None, at=None, explicit=None, link_temporal=True, **kw):
        if data is None:
            data, basis = item_data(item_id, row)
        criteria = data.get("criteria") or (data.get("grading_rubric") or {}).get("criteria") or []
        if not shown.strip() or not data.get("prompt") or not criteria or "expected_answer" not in data:
            omissions[f"{kind}:missing_text_item_or_rubric"] += 1
            return
        at = at or row.get("answered_at") or row.get("shown_at") or row.get("created_at")
        if not at:
            omissions[f"{kind}:missing_display_time"] += 1
            return
        sample = Sample(kind, str(row["id"]), str(item_id), shown, data["prompt"], criteria,
                        data["expected_answer"], at, item_basis=basis, **kw)
        # A tutor feedback attempt precedes the reply; it is never the following attempt.
        following = next((a for a in attempts if (explicit or link_temporal) and a["practice_item_id"] == item_id
                          and ((a["id"] == explicit and instant(a["created_at"]) >= instant(at)) if explicit
                               else instant(a["created_at"]) > instant(at))), None)
        if following:
            sample.attempt_id, sample.primed = following["id"], bool(following["primed"])
            sample.attempt_link = "explicit" if explicit else "next_item_temporal"
        samples.append(sample)

    questions = rows(connection, "question_events")
    for row in questions:
        if row.get("answer_status") != "answered" or not row.get("answer_md"):
            continue
        context = decoded(row.get("source_context_json"), {})
        if context.get("withheld"):
            omissions["withheld_question"] += 1
            continue
        shown = "\n\n".join(part for part in [
            displayed_text(row["answer_md"], context.get("reader_tutor")),
            *[str(citation.get(field) or "") for citation in context.get("citations") or []
              for field in ("label", "excerpt")],
        ] if part.strip())
        item_id = row.get("practice_item_id")
        if item_id:
            data, basis = item_data(item_id, row)
            score = row.get("leak_overlap")
            linked = [r["amount"] for r in reveals if r.get("question_event_id") == row["id"]
                      and r["source_kind"] == "tutor_answer" and r["practice_item_id"] == item_id]
            sources = [r["amount"] for r in reveals if r.get("question_event_id") == row["id"]
                       and r["source_kind"] == "source_review" and r["practice_item_id"] == item_id]
            add("tutor", row, item_id, shown, data=data, basis=basis,
                stored_score=score, stored_decision=bool(row.get("leak_suspected")),
                threshold_035_applies=score is not None, linked_reveal_amount=sum(linked) if linked else None,
                linked_source_review_amount=sum(sources) if sources else None,
                reconstructed_score=answer_leak_overlap(
                    displayed_text(row["answer_md"], context.get("reader_tutor"), excerpt=False),
                    data.get("expected_answer", "")) if score is None else None)
        if row.get("context") == "reader":
            from learnloop.reader.reader_dialogue import lexical_reserve_reveal
            surfaces = {s["id"]: s for s in rows(connection, "activity_surfaces")}
            at = row.get("answered_at") or row["created_at"]
            seen = set()
            for reservation in rows(connection, "activity_surface_reservations"):
                if (reservation["purpose"] != "assessment" or instant(reservation["reserved_at"]) > instant(at)
                        or (reservation.get("closed_at") and instant(reservation["closed_at"]) <= instant(at))
                        or reservation["surface_id"] in seen):
                    continue
                surface = surfaces.get(reservation["surface_id"])
                if not surface:
                    continue
                seen.add(surface["id"])
                body = decoded(surface["surface_json"], {})
                sid = surface.get("legacy_practice_item_id") or body.get("practice_item_id") or surface["id"]
                data = {**body, "prompt": body.get("prompt") or body.get("statement") or body.get("question")}
                basis = "immutable_surface"
                if not (data.get("grading_rubric") or data.get("criteria")):
                    fallback, basis = item_data(sid)
                    # Retain the reserved stem/key when a legacy item's rubric supplies the missing criteria.
                    data = {**fallback, **{k: v for k, v in data.items() if v is not None}}
                hit, score = lexical_reserve_reveal(row["answer_md"], {**surface, "surface": body},
                                                   citations=context.get("citations") or [])
                add("reader", {**row, "id": f"{row['id']}:{surface['id']}"}, sid, shown,
                    data=data, basis=basis, reconstructed_score=score, reconstructed_decision=hit,
                    administration_id=reservation.get("administration_id"))

    for row in rows(connection, "help_assists"):
        if not row.get("shown") or row.get("assist_kind") != "hint":
            continue
        data, basis = item_data(row["practice_item_id"], row)
        text = row.get("body_md")
        if not text:
            index = row.get("authored_index")
            hints = data.get("hints") or []
            text = hints[index] if isinstance(index, int) and 0 <= index < len(hints) else ""
        from learnloop.hints.service import reveal_amount
        score = None
        if data.get("id") and text:
            score = reveal_amount(PracticeItem.model_validate(data), text)
        add("hint", row, row["practice_item_id"], text or "", data=data, basis=basis,
            reconstructed_score=score, threshold=0.35, explicit=row.get("attempt_id"),
            threshold_035_applies=row.get("counted_by") == "server")

    payloads = {r["turn_id"]: decoded(r["payload_json"], {}) for r in rows(connection, "lesson_turn_payloads")}
    checks = rows(connection, "lesson_checks")
    open_checks = {}
    turns = rows(connection, "lesson_turns")
    for row in sorted(turns, key=lambda r: (r["lesson_id"], r["seq"])):
        if row["validation"] != "ok":
            continue
        payload = payloads.get(row["id"], {})
        lesson = row["lesson_id"]
        if row["action"] == "pose_check":
            open_checks[lesson] = payload
        elif row["action"] in {"check_answer", "check_result", "withdraw_check", "check_withdrawn", "close"}:
            open_checks.pop(lesson, None)
        elif row["action"] == "teacher_turn" and lesson in open_checks:
            from learnloop.teacher.service import _displayed, _stored_turn
            from learnloop.teacher.guards import solution_overlap
            from learnloop.teacher.checks import render_prompt
            from learnloop.teacher.contracts import CheckV1
            held = open_checks[lesson]
            check = CheckV1.model_validate(held["check"])
            fields = _displayed(_stored_turn({"payload": payload}))
            shown = "\n".join(text for _, text in fields)
            own = set(check.choices or [])
            relisted = bool(own) and own <= {text for field, text in fields if field == "choice"}
            measured = "\n".join(t for f, t in fields if not (relisted and f == "choice" and t in own))
            closed = next((c for c in checks if c["lesson_id"] == lesson and c["check_ref"] == held["check_ref"]), {})
            data = {"prompt": render_prompt(check), "expected_answer": check.committed_solution,
                    "criteria": [{"id": c.id, "description": c.fact, "points": c.points} for c in check.rubric]}
            # Only the withdrawal turn carries a persisted solution overlap; a lesson-wide debit is not it.
            withdrawal = next((payloads.get(t["id"], {}) for t in turns
                               if t["lesson_id"] == lesson and t["action"] == "check_withdrawn"
                               and decoded(t.get("refs_json"), {}).get("turn") == row["id"]), {})
            add("teacher", row, held["item_id"], shown, data=data, basis="posed_check",
                stored_score=withdrawal.get("overlap"), reconstructed_score=solution_overlap(measured, check.committed_solution),
                stored_decision=True if withdrawal else None, threshold=0.35,
                threshold_035_applies=bool(payload.get("help_reply")),
                explicit=closed.get("attempt_id"), link_temporal=False)
    omissions["reveal_ledger_rows"] = len(reveals)
    return sorted(samples, key=lambda s: s.id), dict(omissions)
