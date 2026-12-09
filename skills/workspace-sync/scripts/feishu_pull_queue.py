"""Discover Feishu originals and keep a resumable, download-only work queue."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
from tempfile import NamedTemporaryFile


ROUTES = {
    "docx": ("document-sync", ".md"),
    "file": ("drive-download", ""),
    "doc": ("drive-export", ".docx"),
    "sheet": ("drive-export", ".xlsx"),
    "bitable": ("drive-export", ".base"),
    "slides": ("drive-export", ".pptx"),
}
FINISHED = {"downloaded", "reused"}
OUTCOMES = FINISHED | {"denied", "unsupported", "conflict", "pending-verification", "failed"}
PRIVATE_DIRECTORIES = {".git", ".agents", ".codex", ".workspace", ".tmp"}
LOCAL_CONFIG_NAMES = {"agents.md", "agents.override.md", "repo.md", "user.md", ".gitignore", ".gitattributes", ".gitmodules"}
IDENTITY = re.compile(r"[A-Za-z0-9_-]+")
UNSAFE_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
WINDOWS_RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\.|$)", re.I)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def component(name):
    if (not isinstance(name, str) or not name or name in (".", "..") or name[-1] in " ."
            or UNSAFE_NAME.search(name) or WINDOWS_RESERVED.match(name)):
        raise ValueError("unsafe local name")
    return name


def path_inside(workspace, value, empty=False):
    if not isinstance(value, str) or (not value and not empty):
        raise ValueError("local path must be relative to the configured workspace")
    parts = tuple(component(part) for part in value.split("/") if value)
    if any(part.casefold() in PRIVATE_DIRECTORIES for part in parts):
        raise ValueError("target is inside a private or runtime directory")
    if parts and parts[-1].casefold() in LOCAL_CONFIG_NAMES:
        raise ValueError("target is a repository or Agent configuration file")
    destination = workspace / PurePosixPath(*parts)
    if destination.resolve() != destination:
        raise ValueError("target path includes a link or redirected directory")
    return destination


def stable_key(kind, token):
    if not isinstance(kind, str) or not isinstance(token, str) or not all(
        IDENTITY.fullmatch(value) for value in (kind, token)
    ):
        raise ValueError("invalid Drive type or token")
    return f"{kind}:{token}"


def register_names(state, mappings):
    """Accept explicit, exact original-name bindings; never sanitize names globally."""
    current = state.get("windows_names", {})
    if not isinstance(current, dict) or not isinstance(mappings, dict):
        raise ValueError("name mappings must be an object keyed by Drive type:token")
    merged = dict(current)
    for key, binding in mappings.items():
        if key in merged and merged[key] != binding:
            raise ValueError("name mapping differs from the registered original")
        merged[key] = binding
    for key, binding in merged.items():
        if not isinstance(key, str) or ":" not in key:
            raise ValueError("name mapping needs a Drive type:token")
        stable_key(*key.split(":", 1))
        if not isinstance(binding, dict) or set(binding) - {"parent", "cloud_name", "local_name"}:
            raise ValueError("invalid original-name binding")
        cloud_name = binding.get("cloud_name")
        if not isinstance(cloud_name, str) or not cloud_name or cloud_name in (".", ".."):
            raise ValueError("name mapping needs one exact cloud name")
        local_name = component(binding.get("local_name"))
        if local_name.casefold() in PRIVATE_DIRECTORIES | LOCAL_CONFIG_NAMES:
            raise ValueError("name mapping targets a private or configuration name")
        if binding.get("parent") is not None:
            stable_key("folder", binding["parent"])
    if merged:
        state["windows_names"] = merged


def empty_state(scope):
    return {"schema": 1, "scope": scope, "scan": 0, "folders": {}, "objects": {}, "issues": {}}


@contextmanager
def checkpoint(path, scope, write):
    lock = path.with_name(path.name + ".lock")
    if write:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            lock.mkdir()
        except FileExistsError as error:
            raise ValueError("queue checkpoint is locked by another writer") from error
    try:
        state = read_json(path) if path.is_file() else empty_state(scope)
        if state.get("schema") != 1 or state.get("scope") != scope:
            raise ValueError("checkpoint does not belong to this cloud root and workspace mapping")
        yield state
    finally:
        if write:
            lock.rmdir()


def save(path, state):
    raw = (json.dumps(state, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if path.is_file() and path.read_bytes() == raw:
        return
    pending = None
    try:
        with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
            handle.write(raw)
            pending = Path(handle.name)
        os.replace(pending, path)
    finally:
        if pending is not None and pending.exists():
            pending.unlink()


def folder_entry(path):
    return {"path": path, "cursor": None, "seen_cursors": [], "status": "pending"}


def start_pass(state):
    state["scan"] += 1
    state["folders"] = {state["scope"]["root"]: folder_entry(state["scope"]["prefix"])}
    state["issues"] = {}


def drive_page(executable, token, cursor):
    params = {"folder_token": token, "page_size": 200}
    if cursor is not None:
        params["page_token"] = cursor
    command = [executable, "drive", "files", "list", "--as", "user", "--format", "json",
               "--params", json.dumps(params, ensure_ascii=True)]
    try:
        result = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace",
                                timeout=25, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        payload = json.loads((result.stdout if result.returncode == 0 else result.stderr).lstrip("\ufeff"))
    except subprocess.TimeoutExpired as error:
        raise ValueError("timeout") from error
    except (OSError, ValueError) as error:
        raise ValueError("drive-list-unavailable") from error
    if not isinstance(payload, dict):
        raise ValueError("unverified-drive-response")
    if result.returncode != 0 or payload.get("ok") is not True or payload.get("identity") != "user":
        details = payload.get("error") or {}
        reasons = [str(details.get(field, "")) for field in ("type", "subtype", "code")]
        raise ValueError("/".join(value for value in reasons if value) or "unverified-drive-response")
    return payload.get("data")


def excluded(state, key, path):
    for entry in state["scope"].get("exclusions", []):
        if entry == key or path == entry or path.startswith(entry + "/"):
            return True
    return False


def add_page(state, token, page):
    folder = state["folders"][token]
    if not isinstance(page, dict) or not isinstance(page.get("files"), list):
        raise ValueError("missing Drive files list")
    more = page.get("has_more", False)
    next_cursor = page.get("next_page_token")
    if not isinstance(more, bool) or (more and (
        not isinstance(next_cursor, str) or not next_cursor or next_cursor == folder["cursor"]
        or next_cursor in folder["seen_cursors"]
    )):
        raise ValueError("missing or repeated Drive page cursor")
    for index, raw in enumerate(page["files"]):
        key = f"{token}:{folder['cursor']}:{index}"
        try:
            kind, child = raw["type"], raw["token"]
            key = stable_key(kind, child)
            if raw.get("parent_token") not in (None, "", token):
                raise ValueError("Drive response belongs to a different parent")
            binding = state.get("windows_names", {}).get(key)
            if binding is not None:
                if (raw["name"] != binding["cloud_name"]
                        or binding.get("parent") not in (None, token)):
                    raise ValueError("cloud identity or name differs from the registered mapping")
                name = component(binding["local_name"])
            else:
                name = component(raw["name"])
        except (TypeError, KeyError, ValueError) as error:
            state["issues"][key] = {"parent": token, "reason": str(error)}
            continue
        path = (PurePosixPath(folder["path"]) / name).as_posix()
        previous_issue = state["issues"].get(key, {})
        if (binding is not None and previous_issue.get("parent") == token
                and previous_issue.get("reason") == "unsafe local name"):
            state["issues"].pop(key)
        if excluded(state, key, path):
            state["issues"][key] = {"parent": token, "reason": "excluded by configured scope", "excluded": True}
            continue
        if kind == "folder":
            collisions = [other for other, entry in state["folders"].items()
                          if other != child and entry["path"].casefold() == path.casefold()]
            if collisions:
                for original in [child, *collisions]:
                    state["issues"][stable_key("folder", original)] = {
                        "parent": token, "reason": "multiple folders map to the same local path"}
                continue
            if name.casefold() in PRIVATE_DIRECTORIES:
                state["issues"][key] = {"parent": token, "reason": "private or runtime directory name"}
            elif child not in state["folders"]:
                state["folders"][child] = folder_entry(path)
            elif state["folders"][child]["path"] != path:
                state["issues"][key] = {"parent": token, "reason": "folder appeared at multiple paths"}
            continue
        previous = state["objects"].get(key, {})
        if previous.get("seen_scan") == state["scan"] and previous["cloud_path"] != path:
            state["issues"][key] = {"parent": token, "reason": "original appeared at multiple paths"}
        entry = {"type": kind, "token": child, "parent": token, "cloud_path": path,
                 "url": raw.get("url"), "modified_time_hint": raw.get("modified_time"),
                 "seen_scan": state["scan"], "last_result": previous.get("last_result"),
                 "last_success": previous.get("last_success")}
        if kind == "shortcut":
            target = raw.get("shortcut_info") or {}
            entry["target"] = {"type": target.get("target_type"), "token": target.get("target_token")}
        state["objects"][key] = entry
    if more:
        folder["seen_cursors"].append(folder["cursor"])
        folder["cursor"] = next_cursor
    else:
        folder["status"] = "listed"
    folder.pop("error", None)
    folder.pop("failed_attempts", None)


def discover(state, get_page, max_pages, next_pass=False, save_page=lambda: None):
    folders = state["folders"]
    unfinished = any(
        folder["status"] == "pending"
        or (folder["status"] == "blocked" and folder["cursor"] is not None and folder["failed_attempts"] < 2)
        for folder in folders.values()
    )
    if not state["scan"] or (next_pass and not unfinished):
        start_pass(state)
    failed_here = set()
    for _ in range(max_pages):
        token = next((key for key, value in state["folders"].items()
                      if value["status"] != "listed" and key not in failed_here
                      and stable_key("folder", key) not in state["issues"]), None)
        if token is None:
            break
        folder = state["folders"][token]
        try:
            add_page(state, token, get_page(token, folder["cursor"]))
        except ValueError as error:
            folder.update(status="blocked", error=str(error), failed_attempts=folder.get("failed_attempts", 0) + 1)
            failed_here.add(token)
        else:
            if folder["status"] != "listed":
                folder["status"] = "pending"
        save_page()


def queue(state, workspace, pair_paths, limit):
    candidates, issues, reserved, outcomes = {}, dict(state["issues"]), {}, {}
    for key, path in pair_paths.items():
        try:
            absolute = path_inside(workspace, path)
        except ValueError as error:
            issues[key] = {"reason": str(error), "path": path}
            continue
        reserved.setdefault(str(absolute).casefold(), set()).add(key)
    folders = state["folders"]
    complete = bool(folders) and all(f["status"] == "listed" for f in folders.values())
    for key, entry in state["objects"].items():
        if entry["seen_scan"] != state["scan"]:
            if complete and key not in issues:
                issues[key] = {"reason": "original absent this scan; retain local"}
            continue
        last = entry["last_result"] or {}
        if last.get("scan") == state["scan"]:
            outcomes[key] = last
        kind = entry["type"]
        if kind == "shortcut":
            target = entry["target"]
            target_key = f"{target['type']}:{target['token']}"
            if state["objects"].get(target_key, {}).get("seen_scan") != state["scan"]:
                issues[key] = {"reason": "shortcut without a verified original in scope", "target": target}
            continue
        if kind not in ROUTES:
            issues[key] = {"reason": "no confirmed faithful download route", "type": kind}
            continue
        ambiguous_parent = any(
            stable_key("folder", token) in state["issues"]
            and entry["cloud_path"].startswith(folder["path"] + "/")
            for token, folder in state["folders"].items()
        )
        if ambiguous_parent:
            issues[key] = {"reason": "parent folder has an unresolved path conflict"}
            continue
        route, suffix = ROUTES[kind]
        proposed = entry["cloud_path"]
        if suffix and not proposed.lower().endswith(suffix):
            proposed += suffix
        try:
            local_path = pair_paths.get(key) or last.get("verified_path") or proposed
            absolute = path_inside(workspace, local_path)
        except ValueError as error:
            issues[key] = {"reason": str(error), "path": local_path}
            continue
        reserved.setdefault(str(absolute).casefold(), set()).add(key)
        if folders[entry["parent"]]["status"] != "listed" or last.get("scan") == state["scan"]:
            continue
        if absolute.exists() and (not absolute.is_file() or not (pair_paths.get(key) or last.get("verified_path"))):
            issues[key] = {"reason": "target exists without a verified file pairing", "path": local_path}
            continue
        candidates[key] = {**entry, "key": key, "scan": state["scan"], "local_path": local_path,
                           "paired": bool(pair_paths.get(key) or last.get("verified_path")), "route": route}
    for keys in reserved.values():
        if len(keys) > 1:
            for key in keys:
                issues[key] = {"reason": "multiple originals map to the same local path", "keys": sorted(keys)}
                candidates.pop(key, None)
    for key in state["issues"]:
        candidates.pop(key, None)
    ordered = sorted(candidates.values(), key=lambda item: (
        (item["last_result"] or {}).get("scan", 0), item["cloud_path"], item["key"]
    ))
    gaps = any(not issue.get("excluded") for issue in state["issues"].values())
    return {"scan": state["scan"], "discovery_complete": complete and not gaps,
            "folders_pending": sum(f["status"] == "pending" for f in folders.values()),
            "folders_blocked": {key: value for key, value in folders.items() if value["status"] == "blocked"},
            "ready_total": len(ordered), "ready": ordered[:limit], "issues": issues, "outcomes": outcomes}


def record(state, workspace, pair_paths, result):
    key, scan, status = result["key"], result["scan"], result["status"]
    if status not in OUTCOMES or scan != state["scan"] or key not in state["objects"]:
        raise ValueError("transfer outcome does not match the current queue item")
    entry = state["objects"][key]
    if (entry["seen_scan"] != scan or entry["type"] not in ROUTES
            or state["folders"][entry["parent"]]["status"] != "listed" or key in state["issues"]):
        raise ValueError("outcome is not for a current original with a verified route and parent")
    local_path = result["local_path"]
    absolute = path_inside(workspace, local_path)
    last = entry["last_result"] or {}
    proposed = entry["cloud_path"]
    suffix = ROUTES[entry["type"]][1]
    if suffix and not proposed.lower().endswith(suffix):
        proposed += suffix
    expected = pair_paths.get(key) or last.get("verified_path") or proposed
    if local_path != expected:
        raise ValueError("outcome target differs from the queued or verified pairing")
    evidence = result["evidence"]
    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError("outcome requires a readback receipt or a specific reason")
    verified_path = last.get("verified_path")
    file_digest = result.get("local_sha256")
    if status in FINISHED:
        if not absolute.is_file() or result.get("source_revision") in (None, "") or not Path(evidence).is_file():
            raise ValueError("success requires a local file, an observed source revision and a receipt")
        digest = hashlib.sha256()
        with absolute.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != file_digest:
            raise ValueError("local file differs from the transfer readback")
        verified_path = local_path
    outcome = {"scan": scan, "status": status, "verified_path": verified_path,
               "evidence": evidence, "source_revision": result.get("source_revision"),
               "local_sha256": file_digest}
    if status in FINISHED:
        entry["last_success"] = outcome
    elif not entry.get("last_success") and last.get("status") in FINISHED:
        entry["last_success"] = last
    entry["last_result"] = outcome


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--root-token", required=True)
    parser.add_argument("--local-prefix", default="")
    parser.add_argument("--pairs", type=Path, help="Verified originals as {type:token: workspace/relative/path}")
    parser.add_argument("--name-map", type=Path, help="Explicit {type:token: {cloud_name, local_name, optional parent}} bindings")
    parser.add_argument("--exclude", action="append", default=[], help="Relative path or Drive type:token; repeat as needed")
    actions = parser.add_subparsers(dest="action", required=True)
    scan = actions.add_parser("scan")
    scan.add_argument("--lark-cli", required=True, help="Path to the existing lark-cli executable")
    scan.add_argument("--pages", type=int, default=20)
    scan.add_argument("--limit", type=int, default=20)
    scan.add_argument("--next-pass", action="store_true")
    scan.add_argument("--persist", action="store_true", help="Write discovery state during authorized updates")
    show = actions.add_parser("queue")
    show.add_argument("--limit", type=int, default=20)
    mark = actions.add_parser("record")
    mark.add_argument("result", type=Path)
    args = parser.parse_args()
    try:
        workspace = args.workspace.resolve(strict=True)
        if not workspace.is_dir():
            raise ValueError("configured workspace is not a directory")
        stable_key("folder", args.root_token)
        path_inside(workspace, args.local_prefix, empty=True)
        for exclusion in args.exclude:
            if ":" in exclusion:
                stable_key(*exclusion.split(":", 1))
            else:
                path_inside(workspace, exclusion)
        scope = {"root": args.root_token, "workspace": str(workspace), "prefix": args.local_prefix,
                 "exclusions": sorted(set(args.exclude))}
        pairs = read_json(args.pairs) if args.pairs else {}
        if not isinstance(pairs, dict):
            raise ValueError("expected a verified file-pair map")
        write = args.action == "record" or (args.action == "scan" and args.persist)
        with checkpoint(args.state, scope, write) as state:
            register_names(state, read_json(args.name_map) if args.name_map else {})
            if args.action == "record":
                record(state, workspace, pairs, read_json(args.result))
                save(args.state, state)
                output = {"status": "recorded", "scan": state["scan"]}
            else:
                if args.limit < 1:
                    raise ValueError("limit must be positive")
                if args.action == "scan":
                    if args.pages < 1:
                        raise ValueError("pages must be positive")
                    discover(state, lambda token, cursor: drive_page(args.lark_cli, token, cursor),
                             args.pages, args.next_pass, lambda: save(args.state, state) if write else None)
                output = queue(state, workspace, pairs, args.limit)
        print(json.dumps(output, ensure_ascii=True))
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({"status": "failed", "reason": str(error)}, ensure_ascii=True))
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
