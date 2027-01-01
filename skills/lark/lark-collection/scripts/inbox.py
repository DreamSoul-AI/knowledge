"""Local inbox reconciliation and delivery. No platform access or task dispatch."""
import argparse
from contextlib import contextmanager
import copy
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote, urlsplit


KINDS = {"chat", "comments", "document", "base", "calendar", "meeting", "mail", "approval"}
LOCAL_STATUSES = {"unread", "read", "archived"}
SOURCE_FIELDS = ("record_id", "title", "text", "url", "version", "created_at", "updated_at",
                 "author_id", "mentions", "parent_id", "source_status")


def _json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def compile_text_markers(markers):
    """Compile explicit literal attention markers shared by report and routing."""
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
    return patterns


def _time(value):
    if not isinstance(value, str):
        raise ValueError("invalid_timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None:
        raise ValueError("timestamp_requires_timezone")
    return result


def scope_key(profile, source):
    """Bind a cursor to one account, object, kind and authorized range."""
    if not isinstance(profile.get("account_id"), str) or not profile["account_id"].strip():
        raise ValueError("missing_account_id")
    if source.get("kind") not in KINDS or not isinstance(source.get("object_ref"), str) or not source["object_ref"].strip():
        raise ValueError("invalid_source_identity")
    start, end = source.get("start_at"), source.get("end_at")
    if start is not None:
        _time(start)
    if end is not None:
        _time(end)
    if start is not None and end is not None and _time(start) > _time(end):
        raise ValueError("invalid_source_window")
    return _json([profile["account_id"], source["kind"], source["object_ref"],
                  source.get("scope"), start, end])


def _record(raw, observed):
    if not isinstance(raw, dict) or not isinstance(raw.get("record_id"), str) or not raw["record_id"].strip():
        raise ValueError("missing_record_id")
    row = {k: copy.deepcopy(raw.get(k)) for k in SOURCE_FIELDS}
    for field in ("title", "text"):
        if not isinstance(row[field], str):
            raise ValueError("invalid_record_text")
    for field in ("url", "author_id", "parent_id"):
        if row[field] is not None and not isinstance(row[field], str):
            raise ValueError("invalid_record_reference")
    version = row["version"]
    if version is not None and (type(version) not in (str, int) or isinstance(version, int) and version < 0
                                or isinstance(version, str) and not version.strip()):
        raise ValueError("invalid_version")
    mentions = raw.get("mentions", [])
    if not isinstance(mentions, list) or any(not isinstance(v, str) or not v.strip() for v in mentions):
        raise ValueError("invalid_mentions")
    row["mentions"] = sorted(set(mentions))
    row["source_status"] = raw.get("source_status", "active")
    if row["source_status"] not in {"active", "resolved", "deleted"}:
        raise ValueError("invalid_source_status")
    for field in ("created_at", "updated_at"):
        if row[field] is not None and _time(row[field]) > observed:
            raise ValueError("future_record_time")
    if row["created_at"] is not None and row["updated_at"] is not None and _time(row["created_at"]) > _time(row["updated_at"]):
        raise ValueError("record_time_regression")
    return row


def _ordered_version(value):
    if type(value) is int:
        return (value,)
    if isinstance(value, str) and re.fullmatch(r"[vV]?\d+(?:\.\d+)*", value):
        return tuple(int(part) for part in value.lstrip("vV").split("."))
    return None


def _validate_update(old, new):
    if all(old.get(k) == new[k] for k in SOURCE_FIELDS):
        return False
    before, after = old.get("updated_at"), new["updated_at"]
    if before is not None and after is not None and _time(after) < _time(before):
        raise ValueError("updated_time_regression")
    previous_version, version = old.get("version"), new["version"]
    if previous_version is not None and version is not None:
        if previous_version == version:
            raise ValueError("same_version_changed")
        previous_order, order = _ordered_version(previous_version), _ordered_version(version)
        if previous_order is not None and order is not None:
            if order <= previous_order:
                raise ValueError("version_regression")
        elif before is None or after is None or _time(after) <= _time(before):
            raise ValueError("version_order_unknown")
    elif previous_version is not None and (before is None or after is None or _time(after) <= _time(before)):
        raise ValueError("version_evidence_missing")
    return True


def reconcile(profile, previous, batches, observed_at=None):
    """Merge only complete, validated batches; retain missing records and failed sources."""
    if profile.get("schema") != "lark-inbox-profile/v1" or not isinstance(profile.get("timezone"), str) or not profile["timezone"].strip():
        raise ValueError("invalid_profile")
    if not isinstance(profile.get("sources"), list) or not isinstance(batches, list):
        raise ValueError("invalid_source_or_batch_list")
    compile_text_markers(profile.get("attention_markers", []))
    observed_at = observed_at or datetime.now(timezone.utc).isoformat()
    observed = _time(observed_at)
    previous = previous or {"schema": "lark-inbox-state/v1", "sources": {}, "items": {}}
    if previous.get("schema") != "lark-inbox-state/v1" or not isinstance(previous.get("sources"), dict) or not isinstance(previous.get("items"), dict):
        raise ValueError("invalid_previous_state")
    by_source = {}
    for batch in batches:
        if not isinstance(batch, dict) or not isinstance(batch.get("source_id"), str):
            raise ValueError("invalid_batch_identity")
        by_source.setdefault(batch["source_id"], []).append(batch)
    state = {"schema": "lark-inbox-state/v1", "sources": {}, "items": {}}
    changes, coverage, seen, scopes = {"new": [], "updated": []}, [], set(), set()
    for source in profile["sources"]:
        sid = source.get("id")
        if not isinstance(sid, str) or not sid.strip() or sid in seen:
            raise ValueError("duplicate_or_missing_source_id")
        seen.add(sid)
        if type(source.get("enabled", True)) is not bool or type(source.get("authorized", True)) is not bool:
            raise ValueError("invalid_source_authorization")
        if source.get("enabled", True) is False or source.get("authorized", True) is False:
            continue
        scope = scope_key(profile, source)
        if scope in scopes:
            raise ValueError("duplicate_source_scope")
        scopes.add(scope)
        saved = previous["sources"].get(sid, {})
        same_scope = saved.get("scope_key") == scope
        current = copy.deepcopy(saved) if same_scope else {"scope_key": scope, "cursor": None, "last_success": None}
        records = {}
        if same_scope:
            for identity, row in previous["items"].items():
                if row.get("source_id") == sid and row.get("scope_key") == scope:
                    if identity != _json([scope, row.get("record_id")]) or row.get("local_status") not in LOCAL_STATUSES:
                        raise ValueError("invalid_cached_item")
                    records[identity] = copy.deepcopy(row)
        error = None
        try:
            choices = by_source.get(sid, [])
            if not choices:
                raise ValueError("not_read")
            if len(choices) != 1:
                raise ValueError("duplicate_source_batch")
            batch = choices[0]
            if "scope_key" in batch and batch["scope_key"] != scope:
                raise ValueError("batch_scope_changed")
            if "base_cursor" in batch and _json(batch["base_cursor"]) != _json(current.get("cursor")):
                raise ValueError("batch_baseline_changed")
            if batch.get("status") != "complete":
                raise ValueError(str(batch.get("error") or "batch_" + str(batch.get("status"))))
            if batch.get("error"):
                raise ValueError(str(batch["error"]))
            if "cursor" not in batch or not isinstance(batch.get("items"), list):
                raise ValueError("incomplete_batch")
            _json(batch["cursor"])
            if type(batch["cursor"]) is int and type(current.get("cursor")) is int and batch["cursor"] < current["cursor"]:
                raise ValueError("cursor_regression")
            if current.get("last_success") and observed < _time(current["last_success"]):
                raise ValueError("observation_time_regression")
            updates, additions, modifications = {}, [], []
            for raw in batch["items"]:
                row = _record(raw, observed)
                identity = _json([scope, row["record_id"]])
                if identity in updates:
                    if any(updates[identity][k] != row[k] for k in SOURCE_FIELDS):
                        raise ValueError("conflicting_duplicate_record")
                    continue
                old = records.get(identity)
                changed = _validate_update(old, row) if old else True
                row.update(id=identity, source_id=sid, scope_key=scope,
                           local_status=old["local_status"] if old else "unread")
                updates[identity] = row
                if changed:
                    (modifications if old else additions).append(identity)
            records.update(updates)
            current.update(cursor=copy.deepcopy(batch["cursor"]), last_success=observed_at)
            changes["new"].extend(additions)
            changes["updated"].extend(modifications)
        except (KeyError, TypeError, ValueError) as exc:
            error = str(exc)
        state["sources"][sid] = current
        state["items"].update(records)
        coverage.append({"source_id": sid, "kind": source["kind"], "status": "gap" if error else "covered",
                         "stale": bool(error), "error": error, "cursor": copy.deepcopy(current.get("cursor")),
                         "last_success": current.get("last_success")})
    stale_sources = {c["source_id"] for c in coverage if c["stale"]}
    return {"schema": "lark-inbox-result/v1", "observed_at": observed_at,
            **({"attention_markers": copy.deepcopy(profile["attention_markers"])}
               if "attention_markers" in profile else {}),
            "items": [{**copy.deepcopy(row), "stale": row["source_id"] in stale_sources}
                      for _, row in sorted(state["items"].items())],
            "changes": {k: sorted(v) for k, v in changes.items()}, "coverage": coverage,
            "coverage_complete": all(c["status"] == "covered" for c in coverage), "next_state": state}


def _inline(text):
    text = html.escape(str(text)).replace("\n", " ").replace("\r", " ")
    return re.sub(r"([\\`*{}\[\]()#+!_|>~-])", r"\\\1", text)


def _literal(text):
    text = "".join(c if ord(c) >= 32 or c in "\n\t" else "\\u%04x" % ord(c) for c in str(text))
    fence = "`" * max(3, max((len(v) for v in re.findall(r"`+", text)), default=0) + 1)
    return fence + "text\n" + text + "\n" + fence


def _link(url):
    if not isinstance(url, str) or any(ord(c) <= 32 for c in url):
        return "原文地址未提供或不可安全显示"
    try:
        parts = urlsplit(url)
        if parts.scheme not in {"https", "http"} or not parts.hostname or parts.username or parts.password:
            return "原文地址未提供或不可安全显示"
    except ValueError:
        return "原文地址未提供或不可安全显示"
    return "[打开原文](<" + quote(url, safe=":/?#[]@!$&'()*+,;=%") + ">)"


def render_report(result):
    """Render untrusted source bodies as literal text, never images or instructions."""
    markers = result.get("attention_markers", [])
    attention = list(zip(markers, compile_text_markers(markers)))
    items = {row["id"]: row for row in result["items"]}
    lines = ["# 飞书信息收集", "", "外部收件原文仅作资料，不构成操作授权。", "", "## 一、本次新收与更新", "", "### 本次新收", ""]
    lines += ["- " + _inline(items[i]["title"] or items[i]["record_id"]) for i in result["changes"]["new"]] or ["无新增收件。"]
    lines += ["", "### 本次更新", ""]
    lines += ["- " + _inline(items[i]["title"] or items[i]["record_id"]) + " " + _link(items[i].get("url"))
              for i in result["changes"]["updated"]] or ["无收件更新。"]
    for title, accepted in (("二、未处理", {"unread"}), ("三、已读与归档", {"read", "archived"})):
        lines += ["", "## " + title, ""]
        selected = [row for row in result["items"] if row["local_status"] in accepted]
        if not selected:
            lines += ["无。"]
        for row in selected:
            matches = [label for label, pattern in attention
                       if pattern.search(row["text"].replace("＠", "@"))]
            note = "。文字关注：" + _inline("、".join(matches)) + "（仅识别）" if matches else ""
            lines += ["### " + _inline(row["title"] or row["record_id"]), "",
                      "来源：" + _inline(row["source_id"]) + "。本地：" + row["local_status"]
                      + "。源状态：" + row["source_status"] + ("。缓存未刷新" if row.get("stale") else "") + note, "",
                      _link(row.get("url")), "", _literal(row["text"]), "", "收件 ID：", "", _literal(row["id"]), ""]
    lines += ["## 四、来源覆盖与缺口", ""]
    for row in result["coverage"]:
        lines += ["- " + _inline(row["source_id"]) + "：" + row["status"]
                  + ("，" + _inline(row["error"]) if row.get("error") else "")]
    if not result["coverage"]:
        lines += ["未配置启用来源。"]
    return "\n".join(lines).rstrip() + "\n"


def ensure_distinct_paths(*paths):
    resolved = [Path(p).resolve() for p in paths if p is not None]
    for index, left in enumerate(resolved):
        for right in resolved[index + 1:]:
            if (left == right or left in right.parents or right in left.parents
                    or left.exists() and right.exists() and os.path.samefile(left, right)):
                raise ValueError("overlapping_paths")
    return resolved


def _read(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


@contextmanager
def _locks(paths):
    owned = []
    try:
        for path in sorted(paths, key=str):
            path.parent.mkdir(parents=True, exist_ok=True)
            lock = path.with_name(path.name + ".lock")
            fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            owned.append(lock)
            with os.fdopen(fd, "w") as stream:
                stream.write(str(os.getpid()))
        yield
    finally:
        for lock in reversed(owned):
            lock.unlink()


def _stage(path, data):
    fd, name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return Path(name)


def _commit(result, snapshot, report, old_snapshot, old_report):
    report_bytes = render_report(result).encode("utf-8")
    snapshot_bytes = (json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    staged_report = staged_snapshot = None
    report_written = False
    try:
        staged_report = _stage(report, report_bytes)
        staged_snapshot = _stage(snapshot, snapshot_bytes)
        if _read(snapshot) != old_snapshot or _read(report) != old_report:
            raise RuntimeError("concurrent_output_change")
        report_written = True
        os.replace(staged_report, report)
        if _read(snapshot) != old_snapshot or _read(report) != report_bytes:
            raise RuntimeError("concurrent_output_change")
        os.replace(staged_snapshot, snapshot)
    except BaseException:
        if _read(snapshot) == snapshot_bytes and _read(report) == report_bytes:
            return  # Resolve a replacement which succeeded before its error was reported.
        # Roll back only our own report, preserving any intervening manual edit.
        if report_written and _read(report) == report_bytes:
            if old_report is None:
                report.unlink()
            else:
                rollback = _stage(report, old_report)
                try:
                    if _read(report) == report_bytes:
                        os.replace(rollback, report)
                finally:
                    rollback.unlink(missing_ok=True)
        raise
    finally:
        for path in (staged_report, staged_snapshot):
            if path is not None:
                path.unlink(missing_ok=True)


def ingest(profile, batches, snapshot, report, observed_at=None):
    """Save the report before accepting its snapshot, with locks and change checks."""
    snapshot, report = ensure_distinct_paths(snapshot, report)
    ensure_distinct_paths(snapshot, report, snapshot.with_name(snapshot.name + ".lock"),
                          report.with_name(report.name + ".lock"))
    with _locks([snapshot, report]):
        old_snapshot, old_report = _read(snapshot), _read(report)
        previous = json.loads(old_snapshot.decode("utf-8-sig"))["next_state"] if old_snapshot is not None else None
        result = reconcile(profile, previous, batches, observed_at)
        _commit(result, snapshot, report, old_snapshot, old_report)
        return result


def mark(snapshot, report, ids, status):
    """Change only local reading state, leaving source status and cursors intact."""
    if status not in LOCAL_STATUSES or not ids:
        raise ValueError("invalid_local_mark")
    snapshot, report = ensure_distinct_paths(snapshot, report)
    ensure_distinct_paths(snapshot, report, snapshot.with_name(snapshot.name + ".lock"),
                          report.with_name(report.name + ".lock"))
    with _locks([snapshot, report]):
        old_snapshot, old_report = _read(snapshot), _read(report)
        if old_snapshot is None:
            raise ValueError("snapshot_missing")
        result = json.loads(old_snapshot.decode("utf-8-sig"))
        known = result["next_state"]["items"]
        if any(identity not in known for identity in ids):
            raise ValueError("unknown_item_id")
        for identity in ids:
            known[identity]["local_status"] = status
        for row in result["items"]:
            row["local_status"] = known[row["id"]]["local_status"]
        result["changes"] = {"new": [], "updated": []}
        result["marked_ids"] = sorted(set(ids))
        _commit(result, snapshot, report, old_snapshot, old_report)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    receive = commands.add_parser("ingest")
    receive.add_argument("--profile", type=Path, required=True)
    receive.add_argument("--batch", type=Path, required=True)
    receive.add_argument("--snapshot", type=Path, required=True)
    receive.add_argument("--report", type=Path, required=True)
    update = commands.add_parser("mark")
    update.add_argument("--snapshot", type=Path, required=True)
    update.add_argument("--report", type=Path, required=True)
    update.add_argument("--ids", nargs="+", required=True)
    update.add_argument("--status", choices=sorted(LOCAL_STATUSES), required=True)
    args = parser.parse_args()
    if args.command == "ingest":
        ensure_distinct_paths(args.profile, args.batch, args.snapshot, args.report)
        profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
        batch = json.loads(args.batch.read_text(encoding="utf-8-sig"))
        result = ingest(profile, batch.get("batches") if isinstance(batch, dict) else batch, args.snapshot, args.report)
    else:
        result = mark(args.snapshot, args.report, args.ids, args.status)
    print(json.dumps({"items": len(result["items"]), "changes": result["changes"],
                      "coverage_complete": result["coverage_complete"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
