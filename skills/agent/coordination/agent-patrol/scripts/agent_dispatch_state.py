"""Local idempotency journal for Code Mode Agent dispatch batches."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile


MARKER = re.compile(r"\[dashboard-task:[a-zA-Z0-9_.:/-]{1,200}\|stage:[a-zA-Z0-9_-]{1,128}\]")
MAX_BYTES = 2_000_000


class JournalError(ValueError):
    pass


@contextmanager
def locked(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(path.suffix + ".lock")
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise JournalError("派发台账正被另一轮更新") from error
    try:
        yield
    finally:
        lock.rmdir()


def read_journal(path):
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {"schema": 1, "records": {}}
    if len(raw) > MAX_BYTES:
        raise JournalError("本机派发台账超过大小上限")
    data = json.loads(raw.decode("utf-8"))
    if data.get("schema") != 1 or not isinstance(data.get("records"), dict):
        raise JournalError("本机派发台账结构无效")
    return data


def write_journal(path, data):
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(encoded) > MAX_BYTES:
        raise JournalError("本机派发台账超过大小上限")
    fd, temporary = tempfile.mkstemp(prefix=f"{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as output:
            output.write(encoded)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def validate_items(items):
    if not isinstance(items, list) or not 1 <= len(items) <= 32:
        raise JournalError("派发条目数量无效")
    seen = set()
    for item in items:
        marker = item.get("marker") if isinstance(item, dict) else None
        if not isinstance(marker, str) or not MARKER.fullmatch(marker) or marker in seen:
            raise JournalError("派发标记无效或重复")
        seen.add(marker)
    return items


def claim(path, items):
    items = validate_items(items)
    with locked(path):
        data = read_journal(path)
        now = datetime.now(timezone.utc).isoformat()
        results = []
        changed = False
        for item in items:
            old = data["records"].get(item["marker"])
            if old and old["status"] == "retry_authorized" and any(
                    old[key] != item.get(key) for key in ("target_key", "task_key", "stage_id")):
                raise JournalError("恢复后的认领不得更换原任务或目标")
            if old and old["status"] != "retry_authorized":
                results.append({"marker": item["marker"], "claimed": False,
                                "status": old["status"], "reason": "该任务阶段已有本机派发记录，需先回读对端"})
                continue
            data["records"][item["marker"]] = {
                "status": "pending", "target_key": item["target_key"],
                **({"history": [*old.get("history", []), {k: v for k, v in old.items() if k != "history"}]} if old else {}),
                "task_key": item["task_key"], "stage_id": item["stage_id"], "created_at": now,
            }
            changed = True
            results.append({"marker": item["marker"], "claimed": True, "status": "pending"})
        if changed:
            write_journal(path, data)
        return {"items": results}


def finish(path, items):
    if not isinstance(items, list) or not 1 <= len(items) <= 32:
        raise JournalError("派发结果数量无效")
    allowed = {"accepted_by_tool", "needs_reconcile"}
    with locked(path):
        data = read_journal(path)
        for item in items:
            marker, status = item.get("marker"), item.get("status")
            record = data["records"].get(marker)
            if not isinstance(marker, str) or not record or record["status"] != "pending" or status not in allowed:
                raise JournalError("找不到待完成的派发记录，或结果状态无效")
        now = datetime.now(timezone.utc).isoformat()
        for item in items:
            record = data["records"][item["marker"]]
            record.update(status=item["status"], updated_at=now)
            if isinstance(item.get("detail"), str):
                record["detail"] = item["detail"][:500]
        write_journal(path, data)
        return {"updated": len(items)}


def reconcile(path, items):
    """Supervisor-only recovery of proven pre-send failure, never an automatic resend."""
    items = validate_items(items)
    with locked(path):
        data = read_journal(path)
        for item in items:
            record = data["records"].get(item["marker"])
            if (not record or record["status"] not in {"pending", "needs_reconcile"}
                    or record["status"] != item.get("expected_status")
                    or record["created_at"] != item.get("expected_created_at")
                    or item.get("send_not_attempted") is not True
                    or item.get("marker_absent") is not True
                    or item.get("authorize_retry") is not True
                    or not isinstance(item.get("evidence_refs"), list)
                    or not item["evidence_refs"]
                    or any(not isinstance(ref, str) or not ref.strip() for ref in item["evidence_refs"])
                    or any(not isinstance(item.get(key), str) or len(item[key].strip()) < 8
                           for key in ("actor", "source_message_ref", "reason"))):
                raise JournalError("恢复需主管明确授权、未尝试发送证据、原标记回读和匹配的旧记录")
        now = datetime.now(timezone.utc).isoformat()
        for item in items:
            record = data["records"][item["marker"]]
            record.setdefault("reconciliations", []).append({**item, "reconciled_at": now})
            record.update(status="retry_authorized", updated_at=now)
        write_journal(path, data)
        return {"updated": len(items), "status": "retry_authorized"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("action", choices=("claim", "finish", "reconcile"))
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    result = {"claim": claim, "finish": finish, "reconcile": reconcile}[args.action](args.store, payload.get("items"))
    print(json.dumps(result, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    try:
        main()
    except (JournalError, OSError, json.JSONDecodeError) as error:
        raise SystemExit(str(error))
