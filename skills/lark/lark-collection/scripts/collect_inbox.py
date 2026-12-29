"""Explicit-source read-only orchestration. No shell, login, dispatch or remote marks."""
import argparse
import copy
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def iso(value):
    if value is None or value == "": return None
    if isinstance(value, str) and "T" in value: return value
    seconds = float(value)
    if seconds > 100000000000: seconds /= 1000
    return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).isoformat()


class CLI:
    def __init__(self, work_dir):
        root = Path(work_dir).resolve()
        root.mkdir(parents=True, exist_ok=True)
        self.work = Path(tempfile.mkdtemp(prefix="read-", dir=root))
        self.calls = 0

    def call(self, args):
        # All argv comes from fixed readers; never from a profile command string.
        self.calls += 1
        (self.work / ("request-%04d.json" % self.calls)).write_text(json.dumps(args, ensure_ascii=False), encoding="utf-8")
        result = subprocess.run([os.environ.get("LARK_CLI_BIN", "lark-cli"), *args],
                                cwd=self.work, capture_output=True, encoding="utf-8", timeout=120)
        (self.work / ("response-%04d.json" % self.calls)).write_text(result.stdout, encoding="utf-8")
        if result.returncode:
            (self.work / ("stderr-%04d.txt" % self.calls)).write_text(result.stderr, encoding="utf-8")
            raise RuntimeError("read command failed (exit %s); inspect private stderr" % result.returncode)
        return json.loads(result.stdout)

    def identity(self, account):
        r = self.call(["whoami", "--as", "user"])
        if (r.get("identity") != "user" or r.get("available") is not True
                or (r.get("onBehalfOf") or {}).get("openId") != account):
            raise ValueError("current authorized user does not match account_id")

    def data(self, args):
        r = self.call([*args, "--as", "user"])
        if r.get("ok") is not True or r.get("identity") != "user":
            raise ValueError("unverified read response")
        return r["data"]


def paged(cli, args, max_pages=100):
    cursor, seen, rows = "", set(), []
    for _ in range(max_pages):
        data = cli.data(args + (["--page-token", cursor] if cursor else []))
        items = data.get("items")
        if not isinstance(items, list) or type(data.get("has_more")) is not bool:
            raise ValueError("missing complete page contract")
        rows.extend(items)
        if not data["has_more"]: return rows
        token = data.get("page_token")
        if not isinstance(token, str) or not token or token in seen:
            raise ValueError("missing or cyclic opaque cursor")
        seen.add(token)
        cursor = token
    raise ValueError("page limit reached before exhaustion")


def im_record(row, url):
    mid = row["message_id"]
    body = row.get("body") or {}
    content = body.get("content", "")
    if not isinstance(content, str): content = json.dumps(content, ensure_ascii=False)
    return {"record_id": mid, "title": "Message", "text": content, "url": row.get("message_app_link") or url,
            "version": row.get("update_time") or row.get("create_time"),
            "created_at": iso(row.get("create_time")), "updated_at": iso(row.get("update_time")),
            "author_id": (row.get("sender") or {}).get("id"),
            "mentions": [x["id"] for x in row.get("mentions", []) if isinstance(x.get("id"), str)],
            "parent_id": row.get("parent_id") or row.get("root_id"),
            "source_status": "deleted" if row.get("deleted") is True else "active"}


def read_im(source, cli):
    args = ["im", "+chat-messages-list", "--chat-id", source["object_ref"], "--order", "asc", "--page-size", "50"]
    # Re-read the bounded configured conversation instead of creation-time paging:
    # an old root can receive a new reply outside its creation window.
    rows = paged(cli, args)
    # Expand every returned thread, including replies outside the root's creation window.
    for thread in sorted({r["thread_id"] for r in rows if r.get("thread_id")}):
        rows += paged(cli, ["im", "+threads-messages-list", "--thread", thread, "--order", "asc", "--page-size", "50"])
    result = {}
    for row in rows:
        item = im_record(row, "")
        old = result.get(item["record_id"])
        if old and old != item: raise ValueError("message changed during pagination; retry stable read")
        result[item["record_id"]] = item
    items = list(result.values())
    selected = window_context(items, source)
    return selected, {"pagination": "exhausted", "window": [source.get("start_at"), source.get("end_at")],
                      "link_gaps": sum(not row["url"] for row in selected)}


def read_document(source, cli):
    if source.get("start_at") or source.get("end_at"):
        raise ValueError("document revision read has no authoritative historical time-window filter")
    # Inline comments are deliberately not counted as complete comment coverage.
    data = cli.data(["docs", "+fetch", "--doc", source["object_ref"], "--doc-format", "xml"])
    doc = data["document"]
    if not isinstance(doc.get("content"), str) or doc.get("revision_id") is None:
        raise ValueError("missing document content or revision")
    return [{"record_id": doc["document_id"], "title": doc.get("title", "Document"),
             "text": doc["content"], "url": source["object_ref"], "version": doc["revision_id"],
             "created_at": None, "updated_at": None, "author_id": None, "mentions": [],
             "parent_id": None, "source_status": "active"}], {"revision": doc["revision_id"]}


def comment_module():
    package = Path(__file__).resolve().parents[2] / "lark-comment-review"
    # Installed leaf packages share a parent; classified source packages do too.
    script_dir = package / "scripts"
    if not (script_dir / "collect_comments.py").is_file():
        raise ValueError("complete lark-comment-review dependency not installed alongside lark-collection")
    sys.path.insert(0, str(script_dir))
    try:
        spec = importlib.util.spec_from_file_location("inbox_comment_reader", script_dir / "collect_comments.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally: sys.path.pop(0)


def read_comments(profile, source, cli):
    module = comment_module()
    class Adapter:
        def page(self, url, comment_id=None, cursor="", solved="all"):
            args = ["drive", "+list-replies" if comment_id else "+list-comments", "--url", url, "--page-size", "100"]
            args += ["--comment-id", comment_id] if comment_id else ["--solved-status", solved, "--comment-scope", "all", "--need-relation"]
            if cursor: args += ["--page-token", cursor]
            return cli.data(args)
    scope = {"account_id": profile["account_id"], "documents": [{"url": source["object_ref"]}]}
    state = module.collect(scope, {"version": 1, "documents": {}}, Adapter(), solved="all")
    status = state["last_run"]["statuses"][source["object_ref"]]
    if not status["complete"]: raise ValueError("comment collection incomplete")
    rows = module.search(state)
    return [{"record_id": module.record_id(r), "title": "Comment", "text": r["text"],
             "url": r["url"], "version": r["updated_at"], "created_at": iso(r["created_at"]),
             "updated_at": iso(r["updated_at"]), "author_id": r["author_id"], "mentions": r["mentions"],
             "parent_id": r["comment_id"], "source_status": "resolved" if r["is_solved"] else "active"}
            for r in rows], {"collection": "complete pagination, not atomic snapshot"}


def window_context(items, source):
    if not source.get("start_at") and not source.get("end_at"): return items
    def stamp(value):
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None: raise ValueError("source time must specify timezone")
        return parsed.timestamp()
    lo = stamp(source["start_at"]) if source.get("start_at") else float("-inf")
    hi = stamp(source["end_at"]) if source.get("end_at") else float("inf")
    if lo > hi: raise ValueError("invalid source time window")
    matches = []
    for item in items:
        value = item.get("updated_at") or item.get("created_at")
        if value is None: raise ValueError("unknown message time cannot certify bounded coverage")
        if lo <= stamp(value) <= hi: matches.append(item)
    roots = {r.get("parent_id") or r["record_id"] for r in matches}
    return [r for r in items if (r.get("parent_id") or r["record_id"]) in roots]


def collect(profile, cli, previous=None, scope_key_fn=None):
    if scope_key_fn is None:
        spec = importlib.util.spec_from_file_location("inbox_reader_core", Path(__file__).with_name("inbox.py"))
        core = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(core)
        scope_key_fn = core.scope_key
    previous = previous or {}
    if profile.get("schema") != "lark-inbox-profile/v1" or not profile.get("account_id"):
        raise ValueError("explicit profile schema and account_id required")
    if not isinstance(profile.get("timezone"), str) or not profile["timezone"].strip() or not isinstance(profile.get("sources"), list):
        raise ValueError("explicit timezone and sources list required")
    seen, active, scopes = set(), [], set()
    for source in profile["sources"]:
        if not isinstance(source, dict) or not isinstance(source.get("id"), str) or not source["id"].strip() or source["id"] in seen:
            raise ValueError("duplicate or missing source id")
        seen.add(source["id"])
        if type(source.get("enabled", True)) is not bool or type(source.get("authorized", True)) is not bool:
            raise ValueError("source authorization must be boolean")
        if source.get("enabled", True) is False or source.get("authorized", True) is False: continue
        key = scope_key_fn(profile, source)  # identity and dated scope checked before any network
        if key in scopes: raise ValueError("duplicate source scope")
        scopes.add(key)
        active.append(source)
    if not active: return []
    cli.identity(profile["account_id"])
    batches = []
    for source in active:
        batch = {"source_id": source["id"], "status": "failed", "cursor": None, "items": []}
        try:
            current_scope = scope_key_fn(profile, source)
            old = previous.get("sources", {}).get(source["id"], {})
            batch["scope_key"] = current_scope
            batch["base_cursor"] = copy.deepcopy(old.get("cursor")) if old.get("scope_key") == current_scope else None
            if source.get("scope") not in (None, {}):
                raise ValueError("nonempty scope requires explicit domain-skill batch; automatic narrowing not supported")
            reader = source.get("reader", "agent")
            expected = {"comments": "comments", "im": "chat", "document": "document"}
            if reader in expected and source.get("kind") != expected[reader]:
                raise ValueError("reader kind mismatch")
            if reader == "comments": items, cursor = read_comments(profile, source, cli)
            elif reader == "im": items, cursor = read_im(source, cli)
            elif reader == "document": items, cursor = read_document(source, cli)
            else: raise ValueError("requires domain-skill Agent batch import")
            if reader == "comments": items = window_context(items, source)
            batch.update(status="complete", cursor=cursor, items=items)
        except Exception as error:
            # No raw payload/token/CLI stderr copied into the public coverage summary.
            safe = {"requires domain-skill Agent batch import", "reader kind mismatch",
                    "nonempty scope requires explicit domain-skill batch; automatic narrowing not supported",
                    "missing complete page contract", "missing or cyclic opaque cursor",
                    "page limit reached before exhaustion", "message changed during pagination; retry stable read",
                    "missing document content or revision", "comment collection incomplete",
                    "unknown message time cannot certify bounded coverage", "invalid source time window",
                    "source time must specify timezone", "document revision read has no authoritative historical time-window filter"}
            detail = str(error) if str(error) in safe or str(error).startswith("read command failed (exit ") else "source read incomplete; inspect private work directory"
            batch["error"] = type(error).__name__ + ": " + detail
        batches.append(batch)
    return batches


def main():
    import inbox
    ap = argparse.ArgumentParser()
    for name in ["profile", "snapshot", "report"]: ap.add_argument("--" + name, required=True)
    ap.add_argument("--batches")
    ap.add_argument("--work-dir", default=".tmp/lark-collection")
    args = ap.parse_args()
    paths = [args.profile, args.snapshot, args.report] + ([args.batches] if args.batches else [])
    inbox.ensure_distinct_paths(*paths)
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8-sig"))
    if args.batches:
        batches = json.loads(Path(args.batches).read_text(encoding="utf-8-sig"))
    else:
        old_snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8-sig")) if Path(args.snapshot).exists() else {}
        batches = collect(profile, CLI(args.work_dir), old_snapshot.get("next_state", {}), inbox.scope_key)
    if isinstance(batches, dict): batches = batches["batches"]
    result = inbox.ingest(profile, batches, args.snapshot, args.report)
    return 0 if result["coverage_complete"] else 2


if __name__ == "__main__": raise SystemExit(main())
