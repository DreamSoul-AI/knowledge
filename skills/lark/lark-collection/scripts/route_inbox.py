"""Local route plans and receipt journal; never sends messages or calls a host."""
import argparse
import copy
import hashlib
import json
import os
import re
from pathlib import Path
import inbox


def selectors(route):
    mention = route.get("mention_id")
    if mention is not None and not isinstance(mention, str):
        raise ValueError("invalid_mention_id")
    markers = route.get("text_markers", [])
    if not isinstance(markers, list):
        raise ValueError("invalid_text_markers")
    patterns = []
    for marker in markers:
        if not isinstance(marker, str):
            raise ValueError("invalid_text_markers")
        marker = marker.replace("＠", "@")
        if not re.fullmatch(r"@[A-Za-z][A-Za-z0-9_-]*", marker):
            raise ValueError("invalid_text_markers")
        patterns.append(re.compile(r"(?<![A-Za-z0-9_.%+@-])" + re.escape(marker)
                                   + r"(?![A-Za-z0-9_-]|\.[A-Za-z0-9])", re.IGNORECASE))
    if not (mention and mention.strip()) and not patterns:
        raise ValueError("route_selector_missing")
    return mention, patterns


def plan(profile, snapshot, routing):
    if routing.get("schema") != "lark-routing/v1":
        raise ValueError("invalid_routing_schema")
    if routing.get("enabled") is not True:
        return {"deliveries": [], "gaps": ["routing_disabled"]}
    if snapshot.get("schema") != "lark-inbox-result/v1":
        raise ValueError("invalid_inbox_snapshot")
    sources = {s["id"]: s for s in profile.get("sources", [])}
    covered = {c["source_id"] for c in snapshot.get("coverage", [])
               if c.get("status") == "covered" and not c.get("stale")}
    deliveries, gaps = {}, []
    routes = routing.get("routes", [])
    if not routes:
        gaps.append("no_routes")
    for route in routes:
        if route.get("enabled") is not True:
            continue
        sid = route.get("source_id")
        source = sources.get(sid)
        required = ("scope_key", "target_thread_id", "authorization_ref")
        if route.get("authorized") is not True or any(
            not isinstance(route.get(k), str) or not route[k].strip() for k in required
        ):
            gaps.append("route_authorization_or_target_missing")
            continue
        try:
            mention, patterns = selectors(route)
        except ValueError as error:
            gaps.append(str(error))
            continue
        if not source or source.get("enabled") is not True or source.get("authorized") is False:
            gaps.append("source_disabled_or_missing")
            continue
        scope = inbox.scope_key(profile, source)
        if route["scope_key"] != scope:
            gaps.append("source_scope_changed")
            continue
        if sid not in covered:
            gaps.append("source_not_covered")
            continue
        created_start = None
        if "created_at_or_after" in route:
            try:
                created_start = inbox._time(route["created_at_or_after"])
            except (ValueError, TypeError):
                gaps.append("invalid_created_at_or_after")
                continue
        for row in snapshot.get("items", []):
            if (row.get("source_id") != sid or row.get("scope_key") != scope
                or row.get("stale") or row.get("local_status") != "unread"
                or row.get("source_status") != "active"
                or not ((mention and mention in row.get("mentions", []))
                        or any(p.search(row.get("text", "").replace("＠", "@")) for p in patterns))):
                continue
            if created_start is not None:
                try:
                    created = inbox._time(row.get("created_at"))
                except (ValueError, TypeError):
                    gaps.append("record_created_at_missing_or_invalid")
                    continue
                if created < created_start:
                    continue
            if row.get("id") != inbox._json([scope, row.get("record_id")]):
                raise ValueError("record_scope_identity_mismatch")
            # Account/object/window, record, actual revision/content and target define a delivery.
            evidence = {k: row.get(k) for k in inbox.SOURCE_FIELDS}
            evidence["mentions"] = sorted(evidence["mentions"] or [])
            key = hashlib.sha256(inbox._json([scope, row["record_id"], evidence,
                                             route["target_thread_id"]]).encode()).hexdigest()
            deliveries[key] = {"id": key, "item_id": row["id"], "source_id": sid,
                "target_thread_id": route["target_thread_id"], "authorization_ref": route["authorization_ref"],
                "source_url": row.get("url"), "title": row.get("title"), "text": row.get("text")}
    if not deliveries and not gaps:
        gaps.append("no_match")
    return {"deliveries": list(deliveries.values()), "gaps": sorted(set(gaps))}


def update(profile, snapshot, routing, journal, action="plan", delivery_id=None, receipt=None):
    result = plan(profile, snapshot, routing)
    state = copy.deepcopy(journal or {"schema": "lark-route-journal/v1", "deliveries": {}})
    if state.get("schema") != "lark-route-journal/v1" or not isinstance(state.get("deliveries"), dict):
        raise ValueError("invalid_route_journal")
    eligible = {r["id"]: r for r in result["deliveries"]}
    blocked = {(r["item_id"], r["target_thread_id"]) for r in state["deliveries"].values()
               if r["status"] in ("inflight", "unknown")}
    eligible = {key: row for key, row in eligible.items()
                if (row["item_id"], row["target_thread_id"]) not in blocked}
    if blocked:
        result["gaps"] = sorted(set(result["gaps"] + ["outstanding_attempt_requires_readback"]))
    for key, row in eligible.items():
        state["deliveries"].setdefault(key, {**row, "status": "pending", "receipt_ref": None})
    if action != "plan":
        if delivery_id not in state["deliveries"]:
            raise ValueError("unknown_delivery")
        row = state["deliveries"][delivery_id]
        if action == "begin":
            if delivery_id not in eligible or row["status"] != "pending":
                raise ValueError("not_authorized_or_already_attempted")
            row["status"] = "inflight"  # Persist BEFORE the Agent invokes an approved native interface.
        elif action in ("received", "unknown"):
            if row["status"] not in ("inflight", "unknown"):
                raise ValueError("no_outstanding_attempt")
            if not isinstance(receipt, str) or not receipt.strip():
                raise ValueError("receipt_evidence_required")
            row.update(status=action, receipt_ref=receipt)
        else:
            raise ValueError("invalid_route_action")
    return {"journal": state, "gaps": result["gaps"], "ready_ids": [
        key for key in eligible if state["deliveries"][key]["status"] == "pending"]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("profile", "snapshot", "routing", "journal"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("action", choices=("plan", "begin", "received", "unknown"))
    p.add_argument("--id")
    p.add_argument("--receipt", help="local/native evidence reference, NOT an authenticated receipt parser")
    a = p.parse_args()
    inbox.ensure_distinct_paths(a.profile, a.snapshot, a.routing, a.journal)
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    with inbox._locks([a.journal]):
        before = inbox._read(a.journal)
        result = update(load(a.profile), load(a.snapshot), load(a.routing),
                        json.loads(before) if before else None, a.action, a.id, a.receipt)
        content = (json.dumps(result["journal"], ensure_ascii=False, indent=2) + "\n").encode()
        if content != before:
            staged = inbox._stage(a.journal, content)
            try:
                if inbox._read(a.journal) != before:
                    raise RuntimeError("concurrent_journal_change")
                os.replace(staged, a.journal)
            finally:
                staged.unlink(missing_ok=True)
    print(json.dumps({"ready_ids": result["ready_ids"], "gaps": result["gaps"]}))


if __name__ == "__main__":
    main()
