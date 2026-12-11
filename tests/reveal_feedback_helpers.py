"""What the reveal feedback tests share: a judged attempt, a follow-up hold on it, and the feedback read of the reveal
verdicts from before the judgment inputs, kept verbatim as the reference the additions are compared with (an attempt
whose window holds no judgment input must serialize exactly as it did).
"""

from __future__ import annotations

from typing import Any

from learnloop.attempts import reveal_judgment as RJ
from learnloop.db.stores import reveal_verdicts as store

from tests.reveal_verdict_fakes import LO, RevealDecider, Verdict, ask, at, judge, reveal_vault, submit

PARAPHRASE = "Count the aces, then divide that count by how many cards there are in total."


def judged_attempt(tmp_path):
    """(paths, vault, repository, attempt): a reply judged to give the answer away (criterion ``setup`` quoted), then
    an answer that it made practice with help."""

    paths, vault, repository = reveal_vault(tmp_path)
    event = ask(vault, repository, PARAPHRASE, minutes=1)
    judge(vault, repository, event, RevealDecider(Verdict(gave_away=True, criteria={"setup": ("true", PARAPHRASE)})),
          minutes=1.5)
    attempt, _debug = submit(vault, repository, minutes=2)
    return paths, vault, repository, attempt


def hold_feedback(repository, attempt_id: str) -> None:
    """A follow-up workflow holding this attempt's feedback, as the post-attempt pipeline opens one."""

    from learnloop.clock import utc_now_iso
    from learnloop.db.stores.followup_serve import insert_workflow

    with repository.atomic(), repository.connection() as connection:
        insert_workflow(connection, {
            "id": "fw_reveal", "source_attempt_id": attempt_id, "revision_key": "joint", "learning_object_id": LO,
            "session_id": None, "surface": "desktop", "origin": "practice", "feedback_held": 1,
            "created_at": utc_now_iso(at(2.5)),
        })


def stage_1a_fields(repository: Any, attempt: dict[str, Any], **_kwargs: Any) -> dict[str, Any]:
    """What the bundle carried at the tag before the judgment inputs: ``help_reveals`` alone."""

    return {"help_reveals": _help_reveals(repository, attempt)}


def _help_reveals(repository: Any, attempt: dict[str, Any]) -> list[dict[str, Any]]:
    """The verdicts on the tutor replies shown in an attempt's window (after the item's previous attempt, up to the
    attempt), for its feedback: each display's status, whether it gave the answer away, and per criterion its judgment
    with the quote that proves it. ``in_force_at_submit``: the submission knew the verdict (its sequence at or below
    the attempt's watermark); ``arrived_after_submit``: it came later and changed nothing about how this answer was
    counted."""

    submitted_at, item_id = str(attempt["created_at"]), str(attempt["practice_item_id"])
    earlier = [row for row in repository.list_recent_attempts_by_practice_item(item_id, limit=5, until=submitted_at)
               if str(row["id"]) != str(attempt["id"])]
    since = str(earlier[0]["created_at"]) if earlier else None
    with repository.connection() as connection:
        rows = store.verdicts_between(connection, practice_item_id=item_id, since=since, until=submitted_at)
        watermark = store.watermark_of(connection, "attempt", str(attempt["id"])) or 0
    shown = []
    for row in rows:
        ok = row["status"] == RJ.OK
        known = int(row["seq"]) <= watermark
        shown.append({
            "display_id": row["display_id"], "displayed_at": row["displayed_at"], "status": row["status"],
            "gave_away_answer": bool(row["gave_away_answer"]) if ok else None,
            "criteria": [{key: entry.get(key) for key in ("criterion_id", "revealed", "quote", "start", "end")
                          if key in entry} for entry in store.decoded_criteria(row)] if ok else [],
            "in_force_at_submit": ok and known,
            "arrived_after_submit": not known,
        })
    return shown
