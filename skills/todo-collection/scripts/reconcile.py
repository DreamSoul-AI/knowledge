"""Reconcile reviewed observations locally; never fetch or dispatch work."""
import argparse
import copy
import json
import os
from pathlib import Path
from datetime import datetime
import tempfile

COMPONENTS = {"log": {"body", "comments", "replies"}, "message": {"body", "comments", "replies"},
              "meeting": {"actions"}, "task": {"body"}, "conversation": {"messages"}}


def timestamp(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("Timestamp requires timezone")
    return result


def key(item):
    for field in ("matter_id", "obligation_id"):
        if not isinstance(item.get(field), str) or not item[field].strip():
            raise ValueError("Missing obligation identity")
    return json.dumps([item["matter_id"], item["obligation_id"]], ensure_ascii=False, separators=(",", ":"))


def reconcile(data):
    if data.get("schema") != "todo-collection/v1":
        raise ValueError("Unknown input schema")
    now = timestamp(data["now"])
    max_age = data.get("max_age_seconds", 86400)
    if type(max_age) is not int or max_age < 0:
        raise ValueError("Invalid freshness window")
    state = copy.deepcopy(data.get("state", {"cursors": {}, "candidates": {}}))
    cursors, cache = state["cursors"], state["candidates"]
    existing = {}
    for task in data.get("hub", []):
        k = key(task)
        if k in existing or task.get("status") not in ("ready", "in_progress", "blocked", "completed"):
            raise ValueError("Ambiguous or unsupported existing task")
        existing[k] = task
    changed, suppressed, coverage, seen_sources = {}, {}, [], set()
    if not isinstance(cursors, dict) or not isinstance(cache, dict):
        raise ValueError("Invalid checkpoint state")
    for source in data["sources"]:
        sid = source["id"]
        if not isinstance(sid, str) or not sid or sid in seen_sources:
            raise ValueError("Missing or duplicate source")
        seen_sources.add(sid)
        cursor = cursors.get(sid, 0)
        if type(cursor) is not int or cursor < 0:
            raise ValueError("Invalid checkpoint")
        gap, ended, committed_pages = None, False, 0
        if source.get("authorized") is not True:
            gap = "not_authorized"
        elif source.get("kind") not in COMPONENTS:
            gap = "unknown_source_kind"
        elif not source.get("pages"):
            gap = source.get("error", "not_read")
        for page in source.get("pages", []) if gap is None else []:
            if ended:
                gap = "page_after_end"
                break
            try:
                age = (now - timestamp(page["observed_at"])).total_seconds()
                if page.get("error"):
                    raise ValueError(str(page["error"]))
                if page.get("from") != cursor or type(page.get("to")) is not int or page["to"] < cursor or (page["to"] == cursor and (page.get("has_more") is not False or page.get("items") != [])):
                    raise ValueError("cursor_gap")
                if not 0 <= age <= max_age:
                    raise ValueError("stale_or_future_source")
                if page.get("complete") is not True or type(page.get("has_more")) is not bool:
                    raise ValueError("incomplete_page")
                if not COMPONENTS[source["kind"]].issubset(page.get("components", [])):
                    raise ValueError("missing_components")
                updates = {}
                for item in page["items"]:
                    k = key(item)
                    for field in ("record_id", "source_ref", "identity_basis", "title", "remaining"):
                        if not isinstance(item.get(field), str) or not item[field].strip():
                            raise ValueError("missing_item_evidence")
                    if type(item.get("revision")) is not int or item["revision"] < 0:
                        raise ValueError("invalid_revision")
                    if type(item.get("completed")) is not bool or item.get("disposition") not in ("ai", "human", "review"):
                        raise ValueError("invalid_item_status")
                    withdrawn = item.get("withdrawn", False)
                    if type(withdrawn) is not bool or (withdrawn and (item["completed"] or not isinstance(item.get("withdrawal_basis"), str) or not item["withdrawal_basis"].strip())):
                        raise ValueError("invalid_withdrawal")
                    refkey = json.dumps([sid, item["record_id"]], ensure_ascii=False)
                    # A message may initially contain several deliverables, but
                    # cannot silently acquire a different identity on replay.
                    known_identity = refkey in cache.get(k, {}).get("sources", {})
                    if not known_identity:
                        for other_key, cached_row in cache.items():
                            previous = updates.get(other_key, cached_row)["sources"].get(refkey)
                            if other_key != k and previous and not previous.get("withdrawn", False):
                                raise ValueError("record_identity_remap_requires_withdrawal")
                    row = copy.deepcopy(updates.get(k, cache.get(k, {"candidate_id": k, "sources": {}})))
                    old = row["sources"].get(refkey)
                    if old and old["revision"] > item["revision"]:
                        raise ValueError("revision_regression")
                    observation = {f: item[f] for f in ("revision", "source_ref", "identity_basis", "title", "remaining", "completed", "disposition")}
                    observation["progress"] = item.get("progress", "")
                    # Optional fields leave legacy v1 observations byte-compatible.
                    if withdrawn:
                        observation.update(withdrawn=True, withdrawal_basis=item["withdrawal_basis"])
                    if old and old.get("withdrawn") and not withdrawn:
                        if not isinstance(item.get("reopening_basis"), str) or not item["reopening_basis"].strip():
                            raise ValueError("reopening_requires_evidence")
                        observation["reopening_basis"] = item["reopening_basis"]
                    elif item.get("reopening_basis"):
                        observation["reopening_basis"] = item["reopening_basis"]
                    if old and old["revision"] == item["revision"] and old != observation:
                        raise ValueError("same_revision_changed")
                    row["sources"][refkey] = observation
                    row.update(matter_id=item["matter_id"], obligation_id=item["obligation_id"], title=item["title"])
                    updates[k] = row
                # A page is atomic: failed validation above cannot move its cursor or cache.
                for k, row in updates.items():
                    if cache.get(k) != row:
                        cache[k] = row
                        changed[k] = row
                cursor = page["to"]
                cursors[sid] = cursor
                ended = page["has_more"] is False
                committed_pages += 1
            except (ValueError, KeyError, TypeError) as exc:
                gap = str(exc)
                break
        if gap is None and not ended:
            gap = "pagination_not_finished"
        if gap is None and source.get("error"):
            gap = source["error"]
        coverage.append({"source_id": sid, "cursor": cursor, "status": "gap" if gap else "covered", "gap": gap,
                         "committed_pages": committed_pages})
    # Revoked or omitted sources must not survive in result OR next_state.
    # Drop their cursor so renewed authorization requires a fresh read from zero.
    allowed = {s["id"] for s in data["sources"] if s.get("authorized") is True and s.get("kind") in COMPONENTS}
    for sid in list(cursors):
        if sid not in allowed:
            del cursors[sid]
    for k, row in list(cache.items()):
        sources = row.get("sources", {})
        for ref in list(sources):
            try:
                source_id, _ = json.loads(ref)
            except (TypeError, ValueError):
                raise ValueError("Invalid cached source identity")
            if source_id not in allowed:
                del sources[ref]
        if not sources:
            del cache[k]
        else:
            # Row title cannot retain text from a removed source.
            row["title"] = next(iter(sources.values()))["title"]
    candidates = []
    # Current Hub status must be re-evaluated even when source pages do not change.
    # Reconciliation is idempotent: the stable candidate identity enables an upsert.
    for k, row in cache.items():
        hub = existing.get(k)
        observations = [r for r in row["sources"].values() if not r.get("withdrawn", False)]
        if not observations:
            suppressed[k] = {"candidate_id": k, "reason": "obligation_withdrawn",
                             "sources": copy.deepcopy(row["sources"])}
            continue
        if hub and hub["status"] == "completed":
            suppressed[k] = {"candidate_id": k, "reason": "existing_completed", "task_id": hub["task_id"]}
            continue
        if all(r["completed"] for r in observations):
            suppressed[k] = {"candidate_id": k, "reason": "obligation_completed"}
            continue
        outstanding = [r for r in observations if not r["completed"]]
        kinds = {r["disposition"] for r in outstanding}
        candidates.append({**copy.deepcopy(row), "title": observations[0]["title"],
                           "action": "append_to_existing" if hub else "upsert_candidate",
                           "task_id": hub["task_id"] if hub else None, "executable": False,
                           "disposition": next(iter(kinds)) if len(kinds) == 1 and not any(r["completed"] for r in observations) else "review",
                           "outstanding": list(dict.fromkeys(r["remaining"] for r in outstanding)),
                           "completion_conflict": any(r["completed"] for r in observations)})
    # Selection is an explicit handover, never completion or a write request.
    handover, selected_ids = [], set()
    available = {row["candidate_id"]: row for row in candidates}
    for choice in data.get("selection", []):
        k = key(choice)
        if k in selected_ids or k not in cache or type(choice.get("selected_today")) is not bool:
            raise ValueError("invalid_selection_identity")
        selected_ids.add(k)
        if not isinstance(choice.get("selection_basis"), str) or not choice["selection_basis"].strip():
            raise ValueError("missing_selection_evidence")
        if not choice["selected_today"]:
            continue
        if k not in available:
            raise ValueError("selected_obligation_not_outstanding")
        progressed = choice.get("actual_progress_confirmed", False)
        if type(progressed) is not bool or (progressed and (not isinstance(choice.get("progress_basis"), str) or not choice["progress_basis"].strip())):
            raise ValueError("missing_progress_evidence")
        handover.append({"candidate_id": k, "matter_id": choice["matter_id"],
                         "obligation_id": choice["obligation_id"], "selected_today": True,
                         "selection_basis": choice["selection_basis"],
                         "actual_progress_confirmed": progressed,
                         "progress_basis": choice.get("progress_basis", "") if progressed else "",
                         "new_item_checked": progressed,
                         "existing_item_action": "apply_confirmed_progress" if progressed else "preserve_existing_progress",
                         "sources": copy.deepcopy(available[k]["sources"]), "executable": False})
    return {"schema": "todo-collection-result/v1", "candidates": candidates,
            "log_handover": handover,
            "suppressed": list(suppressed.values()), "coverage": coverage,
            "coverage_complete": all(r["status"] == "covered" for r in coverage), "next_state": state}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    result = json.dumps(reconcile(data), ensure_ascii=False, indent=2) + "\n"
    if not args.output:
        print(result, end="")
        return
    if args.output.resolve() == args.input.resolve():
        raise ValueError("Output must not overwrite input")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=args.output.name + ".", dir=args.output.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(result)
        os.replace(temporary, args.output)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == "__main__":
    main()
