"""Read-only comment collector. No document-body, write, task or dispatch calls."""
import argparse
import copy
import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.parse import urlsplit, urlunsplit

from review_state import merge_pages


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    # Replace on the same volume; an interrupted write retains the old file.
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        temporary = handle.name
        json.dump(value, handle, ensure_ascii=False, indent=2)
    try:
        # Windows readers/antivirus can briefly deny rename while holding the target.
        # Retain the previous snapshot and retry only this transient atomic replacement.
        for attempt in range(6):
            try:
                os.replace(temporary, path)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep([.05, .1, .2, .4, .8][attempt])
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def scope_urls(scope):
    documents = scope.get("documents")
    if not isinstance(documents, list) or not documents:
        raise ValueError("scope.documents must be a nonempty list")
    urls = []
    for document in documents:
        url = document["url"]
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (parsed.scheme != "https" or parsed.username or parsed.password
                or parsed.port not in (None, 443)
                or not any(host.endswith("." + domain) for domain in
                           ("feishu.cn", "larksuite.com"))
                or len(parsed.path.strip("/").split("/")) != 2
                or parsed.path.strip("/").split("/")[0] not in
                ("docx", "wiki", "doc", "docs", "sheets", "slides", "base", "file", "page")):
            raise ValueError("invalid document URL in explicit scope")
        normalized = urlunsplit(("https", parsed.netloc.lower(), parsed.path.rstrip("/"), "", ""))
        if normalized not in urls:
            urls.append(normalized)
    return urls


class FixtureAdapter:
    def __init__(self, data):
        self.data = data
        self.calls = []

    def page(self, url, comment_id=None, cursor="", solved="false"):
        self.calls.append((url, comment_id, cursor))
        key = comment_id if comment_id is not None else "comments"
        result = self.data[url][key][cursor]
        if "error" in result:
            raise RuntimeError(result["error"])
        return result


class LarkAdapter:
    def __init__(self, page_size=100):
        self.page_size = page_size

    def verify_identity(self, account_id):
        result = subprocess.run([os.environ.get("LARK_CLI_BIN", "lark-cli"), "whoami", "--as", "user"],
                                capture_output=True, encoding="utf-8", timeout=90, check=False)
        if result.returncode:
            raise RuntimeError(f"lark-cli whoami exited {result.returncode}; user identity was not verified")
        identity = json.loads(result.stdout)
        if identity.get("identity") != "user" or identity.get("available") is not True:
            raise ValueError("current CLI user identity is unavailable")
        if (identity.get("onBehalfOf") or {}).get("openId") != account_id:
            raise ValueError("configured account does not match current CLI user")

    def page(self, url, comment_id=None, cursor="", solved="false"):
        command = [os.environ.get("LARK_CLI_BIN", "lark-cli"), "drive", "+list-replies" if comment_id else "+list-comments",
                   "--url", url, "--as", "user", "--page-size", str(self.page_size)]
        if comment_id:
            command += ["--comment-id", comment_id]
        else:
            command += ["--solved-status", solved, "--comment-scope", "all", "--need-relation"]
        if cursor:
            command += ["--page-token", cursor]
        result = subprocess.run(command, capture_output=True, encoding="utf-8",
                                timeout=90, check=False)
        if result.returncode:
            # Do not copy arbitrary CLI output (possibly sensitive) into results.
            try:
                failure = json.loads(getattr(result, "stderr", "")).get("error", {})
            except (ValueError, AttributeError):
                failure = {}
            safe_details = {key: failure[key] for key in ("type", "subtype", "code") if key in failure}
            raise RuntimeError(f"lark-cli exited {result.returncode}: {json.dumps(safe_details)}")
        envelope = json.loads(result.stdout)
        if envelope.get("ok") is not True or envelope.get("identity") != "user":
            raise ValueError("unexpected CLI success envelope or identity")
        return envelope["data"]


def pages(adapter, url, comment_id=None, solved="false", max_pages=100, audit=None):
    cursor = ""
    seen = set()
    captured = []
    for _ in range(max_pages):
        page = adapter.page(url, comment_id, cursor, solved)
        if not isinstance(page.get("items"), list) or type(page.get("has_more")) is not bool:
            raise ValueError("invalid page: items/has_more missing or invalid")
        if not page.get("file_token") or not page.get("file_type"):
            raise ValueError("page missing canonical document identity")
        if page.get("comment_id") != comment_id:
            raise ValueError("reply page belongs to another comment")
        captured.append({"request_cursor": cursor,
                         "response": {"ok": True, "identity": "user", "data": page}})
        if not page["has_more"]:
            merged = merge_pages(captured)
            if audit is not None:
                audit.extend(captured)
            yield merged
            return
        cursor = page.get("page_token")
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise ValueError("missing or repeated pagination cursor")
        seen.add(cursor)
    raise ValueError("page limit reached; collection incomplete")


def rows_for_document(adapter, url, solved, max_pages, audit=None):
    rows = {}
    identity = None
    for page in pages(adapter, url, solved=solved, max_pages=max_pages, audit=audit):
        document_id = page["file_type"] + ":" + page["file_token"]
        if identity is not None and identity != document_id:
            raise ValueError("document identity changed during pagination")
        identity = document_id
        for card in page["items"]:
            comment_id = card["comment_id"]
            if not isinstance(card.get("is_solved"), bool):
                raise ValueError("comment missing source solved state")
            # Fetch every thread independently: inline replies are not a snapshot
            # guarantee, including cards whose root predates an incremental window.
            inline = {r["reply_id"]: r for r in card.get("reply_list", {}).get("replies", [])}
            replies = []
            for reply_page in pages(adapter, url, comment_id, max_pages=max_pages, audit=audit):
                if reply_page["file_type"] + ":" + reply_page["file_token"] != identity:
                    raise ValueError("reply page belongs to another document")
                replies.extend(reply_page["items"])
            if not replies:
                raise ValueError("comment has no root reply; reread required")
            fetched = {r["reply_id"]: r for r in replies}
            if any(fetched.get(key) != value for key, value in inline.items()):
                raise ValueError("thread changed between card and reply reads")
            relation = card.get("relation") or {}
            location = relation.get("relation", {})
            if isinstance(location, str):
                try:
                    location = json.loads(location)
                except ValueError:
                    location = {}
            if not isinstance(location, dict):
                location = {}
            positions = [location.get("positionInfo"), relation.get("positionInfo")]
            positions.extend(value.get("positionInfo") for key, value in location.items()
                             if key.endswith("-" + page["file_token"]) and isinstance(value, dict))
            block_ids = {position["blockID"] for position in positions
                         if isinstance(position, dict) and isinstance(position.get("blockID"), str)
                         and position["blockID"]}
            block_id = next(iter(block_ids)) if len(block_ids) == 1 else None
            deleted = relation.get("content_deleted")
            anchor = "deleted" if deleted is True else "valid" if deleted is False else "unknown"
            for reply in replies:
                if not isinstance(reply.get("user_id"), str) or not reply["user_id"].strip():
                    raise ValueError("missing reply author")
                created, updated = reply.get("create_time"), reply.get("update_time")
                if (created is None or updated is None or isinstance(created, bool)
                        or isinstance(updated, bool) or int(created) > int(updated)):
                    raise ValueError("missing or invalid reply timestamps")
                elements = (reply.get("content") or {}).get("elements") or []
                mentions = [e["person"]["user_id"] for e in elements
                            if e.get("type") == "person" and (e.get("person") or {}).get("user_id")]
                text = "".join((e.get("text_run") or {}).get("text", "") for e in elements)
                row = {"document_id": identity, "url": url, "comment_id": comment_id,
                       "reply_id": reply["reply_id"], "author_id": reply["user_id"],
                       "created_at": int(created),
                       "updated_at": int(updated), "text": text,
                       "content_elements": elements, "extra": reply.get("extra") or {},
                       "mentions": mentions, "is_solved": card["is_solved"],
                       "anchor_state": anchor, "quote": card.get("quote", ""),
                       "relation": relation, "is_whole": card.get("is_whole"),
                       "root_author_id": card.get("user_id"),
                       "root_reply_id": replies[0]["reply_id"] if replies else None,
                       "block_id": block_id}
                rows[(identity, comment_id, row["reply_id"])] = row
    return list(rows.values())


def record_id(row):
    return json.dumps([row["document_id"], row["comment_id"], row["reply_id"]], separators=(",", ":"))


def changes(previous, rows, solved):
    before = {record_id(r): r for r in previous.get("rows", [])}
    after = {record_id(r): r for r in rows}
    comparable = previous.get("solved_filter") == solved
    return {"comparable": comparable,
            "added": [r for key, r in after.items() if key not in before],
            "changed": [{"before": before[key], "after": r} for key, r in after.items()
                        if key in before and before[key] != r],
            # Absence is only an observation. It never means completed/withdrawn.
            "not_returned": [r for key, r in before.items() if key not in after] if comparable else []}


def collect(scope, state, adapter, solved="false", max_pages=100, retry_failed=False):
    if state.get("version") != 1 or not isinstance(state.get("documents"), dict):
        raise ValueError("unsupported persisted state")
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    urls = scope_urls(scope)
    account = scope.get("account_id")
    if not isinstance(account, str) or not account.strip():
        raise ValueError("scope.account_id must identify the authorized CLI user")
    if state.get("account_id") not in (None, account) or (state["documents"] and not state.get("account_id")):
        raise ValueError("persisted state belongs to another or unbound account; use a new state file")
    window = {key: scope.get(key) for key in ("since", "until")}
    if any(value is not None and (type(value) is not int or value < 0) for value in window.values()):
        raise ValueError("since/until must be nonnegative Unix seconds")
    if window["since"] is not None and window["until"] is not None and window["since"] > window["until"]:
        raise ValueError("invalid time window")
    prior_run = state.get("last_run", {})
    if retry_failed and (prior_run.get("scope") != urls or prior_run.get("solved_filter") != solved
                         or prior_run.get("window") != window):
        raise ValueError("retry requires the same account, documents, state filter and time window")
    if hasattr(adapter, "verify_identity"):
        adapter.verify_identity(account)
    state = copy.deepcopy(state)
    state["account_id"] = account
    statuses = {}
    for url in urls:
        previous = state["documents"].get(url)
        if retry_failed and prior_run.get("statuses", {}).get(url, {}).get("complete"):
            statuses[url] = dict(prior_run["statuses"][url], reused=True)
            continue
        try:
            audit = []
            rows = rows_for_document(adapter, url, solved, max_pages, audit)
            state["documents"][url] = {"rows": rows, "collected_at": now, "solved_filter": solved,
                                        "pages": audit, "changes": changes(previous or {}, rows, solved)}
            statuses[url] = {"complete": True, "stale": False, "rows": len(rows), "collected_at": now,
                             "pages": len(audit), "reused": False}
        except (KeyError, TypeError, ValueError, RuntimeError, OSError, subprocess.TimeoutExpired) as error:
            # Commit only complete documents; partial reads never overwrite the last good snapshot.
            statuses[url] = {"complete": False, "stale": previous is not None,
                             "rows": len(previous["rows"]) if previous else 0,
                             "error": str(error) if isinstance(error, (ValueError, RuntimeError)) else type(error).__name__}
    state["last_run"] = {"at": now, "scope": urls, "statuses": statuses,
                         "complete": all(s["complete"] for s in statuses.values()),
                         "solved_filter": solved, "window": window,
                         "consistency": "complete pagination; not an atomic server snapshot"}
    return state


def search(state, text="", author=None, mention=None, unresolved=False, since=None, until=None):
    found = {}
    for url in state["last_run"]["scope"]:
        status = state["last_run"]["statuses"][url]
        snapshot = state["documents"].get(url, {})
        for row in snapshot.get("rows", []):
            if (text.casefold() not in row["text"].casefold()
                    or (author and row["author_id"] != author)
                    or (mention and mention not in row["mentions"])
                    or (unresolved and row["is_solved"])
                    or (since is not None and row["updated_at"] < since)
                    or (until is not None and row["updated_at"] > until)):
                continue
            key = (row["document_id"], row["comment_id"], row["reply_id"])
            candidate = dict(row, stale=status["stale"], snapshot_filter=snapshot.get("solved_filter"))
            if key not in found or (found[key]["stale"] and not candidate["stale"]) or (
                    found[key]["stale"] == candidate["stale"] and candidate["updated_at"] > found[key]["updated_at"]):
                found[key] = candidate
    return sorted(found.values(), key=lambda row: (-row["updated_at"], row["reply_id"]))


def export(state, rows, output):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    selected = {(r["document_id"], r["comment_id"]) for r in rows}
    context = [r for r in search(state) if (r["document_id"], r["comment_id"]) in selected]
    deltas = {url: state["documents"][url].get("changes", {}) for url, status in
              state["last_run"]["statuses"].items() if status["complete"] and not status.get("reused")}
    write_json(output / "results.json", {"collection": state["last_run"], "count": len(rows), "items": rows,
                                         "thread_context": context, "changes": deltas})
    lines = ["# 评论收集结果", "", f"数据来源：{state['last_run'].get('source', 'unknown')}。", "",
             f"采集完整：{state['last_run']['complete']}；筛选命中：{len(rows)}", "",
             "## 文档读取状态", ""]
    for url, status in state["last_run"]["statuses"].items():
        lines += [f"- {url}：complete={status['complete']}，stale={status['stale']}，rows={status['rows']}"]
    for row in rows:
        lines += ["", f"## {row['comment_id']} / {row['reply_id']}", "",
                  f"来源：{row['url']}  作者：{row['author_id']}  旧数据：{row['stale']}", "",
                  f"锚点：{row['anchor_state']}  提及：{', '.join(row['mentions']) or '无'}", ""]
        # Quote literal source text. A blockquote alone still renders Markdown images.
        fence = "```"
        while fence in row["text"]:
            fence += "`"
        lines += ["> " + fence + "text"]
        lines += ["> " + line for line in row["text"].splitlines()]
        lines += ["> " + fence]
    (output / "results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    collect_parser = commands.add_parser("collect")
    collect_parser.add_argument("--scope", required=True)
    collect_parser.add_argument("--state", required=True)
    source = collect_parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--fixture")
    source.add_argument("--live", action="store_true")
    collect_parser.add_argument("--include-resolved", action="store_true")
    collect_parser.add_argument("--max-pages", type=int, default=100)
    collect_parser.add_argument("--retry-failed", action="store_true", help="resume the same run's failed documents only")
    collect_parser.add_argument("--page-size", type=int, default=100, choices=range(1, 101), metavar="1-100")
    query = commands.add_parser("search")
    query.add_argument("--state", required=True)
    query.add_argument("--text", default="")
    query.add_argument("--author")
    query.add_argument("--mention")
    query.add_argument("--unresolved", action="store_true")
    query.add_argument("--since", type=int, help="updated_at lower bound, Unix seconds")
    query.add_argument("--until", type=int, help="updated_at upper bound, Unix seconds")
    for subparser in (collect_parser, query):
        subparser.add_argument("--output", required=True)
    args = parser.parse_args()
    protected = [Path(args.state).resolve()]
    if args.command == "collect":
        protected.append(Path(args.scope).resolve())
        if args.fixture:
            protected.append(Path(args.fixture).resolve())
    outputs = [(Path(args.output) / name).resolve() for name in ("results.json", "results.md")]
    if len(set(protected)) != len(protected) or set(outputs).intersection(protected):
        parser.error("state, scope, fixture and result files must have distinct paths")
    state = read_json(args.state) if Path(args.state).exists() else {"version": 1, "documents": {}}
    if args.command == "collect":
        if args.max_pages < 1:
            parser.error("max-pages must be positive")
        scope = read_json(args.scope)
        adapter = FixtureAdapter(read_json(args.fixture)) if args.fixture else LarkAdapter(args.page_size)
        state = collect(scope, state, adapter,
                        "all" if args.include_resolved else "false", args.max_pages, args.retry_failed)
        state["last_run"]["source"] = "synthetic" if args.fixture else "live-cli"
        rows = search(state, since=scope.get("since"), until=scope.get("until"))
    else:
        rows = search(state, args.text, args.author, args.mention, args.unresolved, args.since, args.until)
    export(state, rows, args.output)
    if args.command == "collect":
        # A successful position is accepted only after the result was saved.
        write_json(args.state, state)
    print(json.dumps({"count": len(rows), "complete": state["last_run"]["complete"],
                      "output": str(Path(args.output).resolve())}, ensure_ascii=False))
    return 0 if state["last_run"]["complete"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
