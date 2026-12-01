"""Cross-desk synced / transcluded concept blocks (WB3 WC5, spec §4.5).

Uses migration 277's ``pad_block_syncs`` table and ``kind='synced_ref'`` blocks:
- ``create_synced_ref`` creates a ``synced_ref`` block in a target pad pointing to a canonical block.
- ``unlink_sync`` marks ``unlinked_at`` on ``pad_block_syncs`` and optionally materializes a standalone local copy.
- ``list_sync_peers`` lists every active synced peer across pads/desks for a canonical or ref block.
- ``edit_canonical_or_keep_both`` routes edits from either Desk onto the canonical block chain with optimistic
  locking (falling back to ``KeepBoth`` on conflict, never silently overwriting).
"""
from __future__ import annotations

from typing import Any

from learnloop.clock import utc_now_iso
from learnloop.db.stores import pad_reads as reads
from learnloop.db.stores import pads as store
from learnloop.desks.protocol import OpConflict, OpRefused
from learnloop.ids import new_ulid
from learnloop.pads.blocks import EDITABLE_KINDS, key_between


def _next_position_key(connection: Any, pad_id: str) -> str:
    standing = [str(h["position_key"]) for h in reads.heads(connection, pad_id) if not h["tombstone"]]
    return key_between(max(standing) if standing else None, None)


def _key_after(connection: Any, pad_id: str, head: dict[str, Any]) -> str:
    here = str(head["position_key"])
    following = [
        str(other["position_key"])
        for other in reads.heads(connection, pad_id)
        if not other["tombstone"] and other["block_id"] != head["block_id"] and str(other["position_key"]) > here
    ]
    try:
        return key_between(here, min(following) if following else None)
    except ValueError:
        return here


def _resolve_root_canonical(connection: Any, block_id: str) -> str:
    """Follow active ``pad_block_syncs`` pointers to the root canonical block id (never chains synced_refs)."""

    current = block_id
    seen: set[str] = set()
    while current not in seen:
        seen.add(current)
        row = connection.execute(
            "SELECT canonical_block_id FROM pad_block_syncs WHERE ref_block_id = ? AND unlinked_at IS NULL "
            "ORDER BY created_at DESC LIMIT 1",
            (current,),
        ).fetchone()
        if row is None or not row[0]:
            break
        current = str(row[0])
    return current


def create_synced_ref(
    repository: Any,
    *,
    canonical_block_id: str,
    target_pad_id: str,
    ref_block_id: str | None = None,
    target_desk_id: str | None = None,
    position_key: str | None = None,
    sync_id: str | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Create a ``synced_ref`` block in ``target_pad_id`` synced with ``canonical_block_id``."""

    now = utc_now_iso(clock)
    sid = sync_id or new_ulid()
    rbid = ref_block_id or new_ulid()
    vid = new_ulid()

    with repository.atomic():
        connection = repository.connection()
        root_id = _resolve_root_canonical(connection, canonical_block_id)
        canonical = reads.head(connection, root_id)
        if canonical is None or canonical["tombstone"]:
            raise OpRefused("block_not_found", "Couldn’t find the canonical block to sync.")
        if canonical["kind"] not in EDITABLE_KINDS or canonical["kind"] == "synced_ref":
            raise OpRefused("not_syncable", "Only editable learner blocks can be synced across desks.")
        target_pad = reads.pad(connection, target_pad_id)
        if target_pad is None:
            raise OpRefused("pad_not_found", "Couldn’t find the destination pad.")
        if target_pad["archived_at"] is not None:
            raise OpRefused("pad_archived", "The destination pad is archived.")
        if reads.head(connection, rbid) is not None:
            raise OpRefused("block_exists", "A block with that ref_block_id already exists.")

        desk_id = target_desk_id if target_desk_id is not None else target_pad.get("home_desk_id")
        pos = position_key or _next_position_key(connection, target_pad_id)
        payload = {
            "sync_id": sid,
            "canonical_block_id": root_id,
            "canonical_pad_id": str(canonical["pad_id"]),
        }
        store.insert_version(connection, {
            "version_id": vid,
            "block_id": rbid,
            "supersedes_id": None,
            "pad_id": target_pad_id,
            "position_key": pos,
            "day": now[:10] if target_pad["kind"] == "running" else None,
            "kind": "synced_ref",
            "body_md": canonical["body_md"],
            "payload": payload,
            "provenance": "learnloop",
            "tombstone": False,
            "client_id": client_id,
            "created_at": now,
        })
        connection.execute(
            "INSERT INTO pad_block_syncs (sync_id, canonical_block_id, ref_block_id, ref_pad_id, ref_desk_id, "
            "created_at, unlinked_at) VALUES (?, ?, ?, ?, ?, ?, NULL)",
            (sid, root_id, rbid, target_pad_id, desk_id, now),
        )
        store.touch_pad(connection, target_pad_id, now)
        peer_count = int(connection.execute(
            "SELECT COUNT(*) FROM pad_block_syncs WHERE canonical_block_id = ? AND unlinked_at IS NULL",
            (root_id,),
        ).fetchone()[0])

    return {
        "sync_id": sid,
        "canonical_block_id": root_id,
        "canonical_pad_id": str(canonical["pad_id"]),
        "ref_block_id": rbid,
        "ref_pad_id": target_pad_id,
        "ref_desk_id": desk_id,
        "version_id": vid,
        "peer_count": peer_count + 1,
    }


def unlink_sync(
    repository: Any,
    *,
    sync_id: str | None = None,
    ref_block_id: str | None = None,
    preserve_local_copy: bool = True,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Unlink a synced reference; optionally materialize a standalone copy of the canonical block's words."""

    if not sync_id and not ref_block_id:
        raise OpRefused("sync_id_required", "Provide either sync_id or ref_block_id to unlink.")
    now = utc_now_iso(clock)

    with repository.atomic():
        connection = repository.connection()
        if sync_id:
            row = connection.execute(
                "SELECT sync_id, canonical_block_id, ref_block_id, ref_pad_id, ref_desk_id, unlinked_at "
                "FROM pad_block_syncs WHERE sync_id = ?",
                (sync_id,),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT sync_id, canonical_block_id, ref_block_id, ref_pad_id, ref_desk_id, unlinked_at "
                "FROM pad_block_syncs WHERE ref_block_id = ? AND unlinked_at IS NULL ORDER BY created_at DESC LIMIT 1",
                (ref_block_id,),
            ).fetchone()
        if row is None:
            raise OpRefused("sync_not_found", "Couldn’t find that synced block link.")
        found_sync_id, canonical_id, found_ref_id, ref_pad_id, _ref_desk_id, existing_unlinked = (
            str(row[0]), str(row[1]), str(row[2]), str(row[3]), row[4], row[5],
        )
        if existing_unlinked is not None:
            return {
                "sync_id": found_sync_id,
                "canonical_block_id": canonical_id,
                "ref_block_id": found_ref_id,
                "unlinked_at": str(existing_unlinked),
                "kept_local_copy": preserve_local_copy,
            }
        connection.execute(
            "UPDATE pad_block_syncs SET unlinked_at = ? WHERE sync_id = ?",
            (now, found_sync_id),
        )
        ref_head = reads.head(connection, found_ref_id)
        canonical_head = reads.head(connection, canonical_id)
        if ref_head is not None and not ref_head["tombstone"]:
            if preserve_local_copy:
                body_md = canonical_head["body_md"] if canonical_head is not None else ref_head["body_md"]
                local_kind = (
                    canonical_head["kind"]
                    if canonical_head is not None and canonical_head["kind"] in EDITABLE_KINDS
                    and canonical_head["kind"] != "synced_ref"
                    else "text"
                )
                local_prov = (
                    canonical_head["provenance"]
                    if canonical_head is not None and canonical_head["provenance"] != "learnloop"
                    else "learner"
                )
                store.insert_version(connection, {
                    "version_id": new_ulid(),
                    "block_id": found_ref_id,
                    "supersedes_id": ref_head["version_id"],
                    "pad_id": ref_pad_id,
                    "position_key": ref_head["position_key"],
                    "day": ref_head["day"],
                    "kind": local_kind,
                    "body_md": body_md,
                    "payload": {"unlinked_from_block_id": canonical_id, "unlinked_at": now},
                    "provenance": local_prov,
                    "tombstone": False,
                    "client_id": client_id,
                    "created_at": now,
                })
            else:
                store.insert_version(connection, {
                    "version_id": new_ulid(),
                    "block_id": found_ref_id,
                    "supersedes_id": ref_head["version_id"],
                    "pad_id": ref_pad_id,
                    "position_key": ref_head["position_key"],
                    "day": ref_head["day"],
                    "kind": ref_head["kind"],
                    "body_md": ref_head["body_md"],
                    "payload": ref_head["payload"],
                    "provenance": ref_head["provenance"],
                    "tombstone": True,
                    "client_id": client_id,
                    "created_at": now,
                })
            store.touch_pad(connection, ref_pad_id, now)

    return {
        "sync_id": found_sync_id,
        "canonical_block_id": canonical_id,
        "ref_block_id": found_ref_id,
        "unlinked_at": now,
        "kept_local_copy": preserve_local_copy,
    }


def list_sync_peers(repository: Any, block_id: str) -> dict[str, Any]:
    """List the canonical block and every active synced peer across desks."""

    with repository.connection() as connection:
        root_id = _resolve_root_canonical(connection, block_id)
        canonical = reads.head(connection, root_id)
        if canonical is None:
            raise OpRefused("block_not_found", "Couldn’t find this block.")
        canonical_pad = reads.pad(connection, str(canonical["pad_id"])) or {}
        canonical_desk_id = canonical_pad.get("home_desk_id")
        rows = connection.execute(
            "SELECT sync_id, ref_block_id, ref_pad_id, ref_desk_id, created_at "
            "FROM pad_block_syncs WHERE canonical_block_id = ? AND unlinked_at IS NULL "
            "ORDER BY created_at, sync_id",
            (root_id,),
        ).fetchall()
        peers = [
            {
                "sync_id": str(r[0]),
                "ref_block_id": str(r[1]),
                "ref_pad_id": str(r[2]),
                "ref_desk_id": r[3],
                "created_at": str(r[4]),
            }
            for r in rows
        ]
        desks = {d for d in [canonical_desk_id, *(p["ref_desk_id"] for p in peers)] if d}
    return {
        "canonical_block_id": root_id,
        "canonical_pad_id": str(canonical["pad_id"]),
        "canonical_desk_id": canonical_desk_id,
        "canonical_head_version_id": str(canonical["version_id"]),
        "peers": peers,
        "peer_count": len(peers) + 1,
        "desk_count": max(len(desks), 1 if not peers else len(peers) + 1),
    }


def edit_canonical_or_keep_both(
    repository: Any,
    *,
    block_id: str,
    expected_head: str,
    body_md: str | None = None,
    payload: dict[str, Any] | None = None,
    keep_both: dict[str, Any] | None = None,
    version_id: str | None = None,
    client_id: str = "workbench",
    clock: Any = None,
) -> dict[str, Any]:
    """Edit either a canonical block or any of its ``synced_ref`` peers on the canonical chain.

    If ``expected_head`` is stale:
    - With ``keep_both`` (``{block_id, version_id?, label?}``): preserves the server's canonical head and lands
      these words as a conflict block right after it (``KeepBoth`` semantics).
    - Without ``keep_both``: raises ``OpConflict`` naming the canonical block's current head.
    """

    now = utc_now_iso(clock)
    with repository.atomic():
        connection = repository.connection()
        root_id = _resolve_root_canonical(connection, block_id)
        canonical = reads.head(connection, root_id)
        if canonical is None or canonical["tombstone"]:
            raise OpRefused("block_removed", "That synced block was removed.")
        canonical_pad_id = str(canonical["pad_id"])
        if canonical["kind"] not in EDITABLE_KINDS:
            raise OpRefused("not_editable", "Add your own note below this line.")

        if canonical["version_id"] != expected_head:
            if keep_both is None:
                raise OpConflict({"block_id": root_id, "head_version_id": canonical["version_id"]})
            kb_block_id = str(keep_both.get("block_id") or new_ulid())
            if reads.head(connection, kb_block_id) is not None:
                raise OpRefused("block_exists", "This conflict block already exists.")
            kb_version_id = str(keep_both.get("version_id") or new_ulid())
            seen = reads.version(connection, expected_head)
            base = seen if seen is not None and seen["block_id"] == root_id else canonical
            kb_payload = dict(payload if payload is not None else (base["payload"] or {}))
            kb_payload["conflict"] = {
                "of_block_id": root_id,
                "expected_head": expected_head,
                "server_head_version_id": canonical["version_id"],
                "label": str(keep_both.get("label") or ""),
                "at": now,
            }
            store.insert_version(connection, {
                "version_id": kb_version_id,
                "block_id": kb_block_id,
                "supersedes_id": None,
                "pad_id": canonical_pad_id,
                "position_key": _key_after(connection, canonical_pad_id, canonical),
                "day": canonical["day"],
                "kind": base["kind"],
                "body_md": body_md if body_md is not None else base["body_md"],
                "payload": kb_payload,
                "provenance": "learner_correction" if base["kind"] in ("ink", "spoken") else base["provenance"],
                "tombstone": False,
                "client_id": client_id,
                "created_at": now,
            })
            store.touch_pad(connection, canonical_pad_id, now)
            return {
                "status": "kept_both",
                "canonical_block_id": root_id,
                "canonical_pad_id": canonical_pad_id,
                "head_version_id": str(canonical["version_id"]),
                "kept_both": {"block_id": kb_block_id, "head_version_id": kb_version_id},
            }

        vid = version_id or new_ulid()
        next_body = body_md if body_md is not None else canonical["body_md"]
        next_payload = payload if payload is not None else canonical["payload"]
        next_prov = "learner_correction" if canonical["kind"] in ("ink", "spoken") else canonical["provenance"]
        store.insert_version(connection, {
            "version_id": vid,
            "block_id": root_id,
            "supersedes_id": canonical["version_id"],
            "pad_id": canonical_pad_id,
            "position_key": canonical["position_key"],
            "day": canonical["day"],
            "kind": canonical["kind"],
            "body_md": next_body,
            "payload": next_payload,
            "provenance": next_prov,
            "tombstone": False,
            "client_id": client_id,
            "created_at": now,
        })
        store.touch_pad(connection, canonical_pad_id, now)

    return {
        "status": "ok",
        "canonical_block_id": root_id,
        "canonical_pad_id": canonical_pad_id,
        "head_version_id": vid,
    }


__all__ = [
    "create_synced_ref",
    "edit_canonical_or_keep_both",
    "list_sync_peers",
    "unlink_sync",
]
