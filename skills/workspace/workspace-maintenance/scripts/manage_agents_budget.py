#!/usr/bin/env python3
"""Plan/apply one explicitly selected project budget; no global configuration discovery.

Policies describe the caller's confirmed maintenance scope, not an authorization service.
Only the top-level project_doc_max_bytes key is edited. Receipts may contain private
paths; backups contain the original configuration and belong in a private location.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import tomllib
import uuid

_spec = importlib.util.spec_from_file_location("_agents_budget_checker", Path(__file__).with_name("check_agents_budget.py"))
checker = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checker)
KEY = "project_doc_max_bytes"
POLICIES = ("preserve", "fill-missing", "raise-managed", "raise-explicit")


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _safe(path):
    for item in (path, *path.parents):
        try:
            info = item.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("linked_path_not_supported")
    if path.exists() and (not path.is_file() or path.stat().st_nlink != 1):
        raise ValueError("target_must_be_an_unlinked_regular_file")


def _read(path):
    _safe(path)
    try:
        before = path.stat()
    except FileNotFoundError:
        return b"", {"exists": False}
    data = path.read_bytes()
    after = path.stat()
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, stat.S_IMODE(s.st_mode))
    if identity(before) != identity(after) or len(data) != after.st_size:
        raise ValueError("configuration_changed_during_read")
    return data, dict(exists=True, sha256=_hash(data), dev=after.st_dev, ino=after.st_ino,
                      size=after.st_size, mtime_ns=after.st_mtime_ns, mode=stat.S_IMODE(after.st_mode))


def _parse(data):
    try:
        value = tomllib.loads(data.decode("utf-8-sig"))
    except (ValueError, UnicodeError):
        raise ValueError("invalid_TOML; source text omitted") from None
    if KEY in value and (type(value[KEY]) is not int or value[KEY] < 0):
        raise ValueError("invalid_nonnegative_top_level_budget")
    return value


def _statements(text):
    """Top-level statement starts, ignoring comments, strings and multiline values."""
    i, start, depth, quote, triple = 0, True, 0, None, False
    while i < len(text):
        c = text[i]
        if quote:
            if quote == '"' and c == "\\":
                i += 2
                continue
            ending = quote * (3 if triple else 1)
            if text.startswith(ending, i):
                count = len(ending)
                if triple:
                    while i + count < len(text) and text[i + count] == quote:
                        count += 1
                i += count
                quote = None
                continue
        elif c == "#":
            end = text.find("\n", i)
            if end == -1:
                break
            i = end
            continue
        else:
            if start and depth == 0 and c not in " \t\r\n":
                yield i
                start = False
            if c in "\"'":
                quote, triple = c, text.startswith(c * 3, i)
                i += 3 if triple else 1
                continue
            if c in "[{":
                depth += 1
            elif c in "]}":
                depth -= 1
            if c == "\n" and depth == 0:
                start = True
        i += 1


def _edit(data, new_value):
    parsed = _parse(data)
    bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
    text = data.decode("utf-8-sig")
    header, match = len(text), None
    for start in _statements(text):
        if text[start] == "[":
            header = start
            break
        # Keys are single-line; let tomllib resolve quoted/escaped/dotted names.
        line_end = text.find("\n", start)
        line_end = len(text) if line_end < 0 else line_end
        for eq in range(start, line_end):
            if text[eq] != "=":
                continue
            try:
                lhs = tomllib.loads(text[start:eq] + "=0")
            except ValueError:
                continue
            if lhs == {KEY: 0}:
                token = re.match(r"[ \t]*([+-]?(?:0[xX][0-9a-fA-F_]+|0[oO][0-7_]+|0[bB][01_]+|[0-9_]+))", text[eq + 1:line_end])
                if token is None:
                    raise ValueError("budget_token_not_located")
                match = (start, line_end, eq + 1 + token.start(1), eq + 1 + token.end(1))
            break
    if KEY in parsed and match is None:
        raise ValueError("top_level_budget_not_located")
    newline = "\r\n" if "\r\n" in text else "\n"
    if match:
        start, end, lo, hi = match
        if new_value is None:
            comment = text.find("#", hi, end)
            line_start = text.rfind("\n", 0, start) + 1
            text = text[:line_start] + (text[comment:end] + "\n" if comment >= 0 else "") + text[end + 1:]
        else:
            text = text[:lo] + str(new_value) + text[hi:]
    elif new_value is not None:
        line_start = text.rfind("\n", 0, header) + 1 if header < len(text) else header
        prefix = "" if line_start == 0 or text[:line_start].endswith("\n") else newline
        text = text[:line_start] + prefix + KEY + " = " + str(new_value) + newline + text[line_start:]
    result = bom + text.encode("utf-8")
    expected = dict(parsed)
    if new_value is None:
        expected.pop(KEY, None)
    else:
        expected[KEY] = new_value
    if _parse(result) != expected:
        raise ValueError("unrelated_configuration_semantics_changed")
    return result


def _measurement(root, options):
    result = checker.inspect_project(root, **options)
    if not result["complete"] or result["max_chain_bytes"] is None:
        raise ValueError("rule_measurement_incomplete")
    return {"max_chain_bytes": result["max_chain_bytes"], "context_count": len(result["contexts"]),
            "chain_signature": _hash(json.dumps(result["contexts"], sort_keys=True).encode())}


def _project_path(root, path):
    globals_ = {Path.home() / ".codex/config.toml"}
    if os.environ.get("CODEX_HOME"):
        globals_.add(Path(os.environ["CODEX_HOME"]) / "config.toml")
    if path != root / ".codex/config.toml" or path in {Path(os.path.abspath(p)) for p in globals_}:
        raise ValueError("only_the_selected_project_codex_config_may_be_written")


def plan_budget(root, *, config_path, policy="preserve", effective_budget_bytes=None,
                effective_budget_source=None, headroom_bytes=8192, quantum_bytes=32768,
                max_budget_bytes=None, managed_receipt=None, fallback_filenames=(),
                root_markers=(".git",), exclude_names=checker.DEFAULT_EXCLUDES):
    root = Path(root).resolve(strict=True)
    path = Path(os.path.abspath(config_path))
    _project_path(root, path)
    if policy not in POLICIES:
        raise ValueError("unknown_policy")
    for name, value, minimum in (("headroom", headroom_bytes, 0), ("quantum", quantum_bytes, 1),
                                 ("effective_budget", effective_budget_bytes, 0), ("max_budget", max_budget_bytes, 1)):
        if value is not None and (type(value) is not int or value < minimum):
            raise ValueError("invalid_" + name)
    if effective_budget_bytes is not None and not effective_budget_source:
        raise ValueError("effective_budget_requires_its_observed_source")
    options = {"fallback_filenames": list(fallback_filenames), "root_markers": list(root_markers),
               "exclude_names": list(exclude_names)}
    measurement = _measurement(root, options)
    data, fingerprint = _read(path)
    old = _parse(data).get(KEY)
    effective = old if old is not None else effective_budget_bytes
    required = measurement["max_chain_bytes"]
    action, reason, proposed = "unchanged", "budget_covers_actual_chain", old
    if effective == 0:
        action, reason = "preserve", "explicit_or_inherited_zero_preserved"
    elif required == 0 or effective is not None and effective >= required:
        pass
    elif effective is None:
        action, reason = "blocked", "effective_budget_unknown"
    elif policy == "preserve" or old is not None and policy == "fill-missing":
        action, reason = "preserve", "explicit_or_policy_value_preserved"
    else:
        owned = False
        if managed_receipt:
            receipt = json.loads(Path(managed_receipt).read_text(encoding="utf-8"))
            owned = (receipt.get("schema") == "agents-budget/v1" and receipt.get("status") == "applied"
                     and receipt.get("config_path") == str(path) and receipt.get("root") == str(root)
                     and receipt.get("after_sha256") == fingerprint.get("sha256")
                     and receipt.get("after_value") == old)
        if old is not None and policy == "raise-managed" and not owned:
            action, reason = "preserve", "managed_value_not_proven_or_manually_changed"
        elif max_budget_bytes is None:
            action, reason = "blocked", "explicit_policy_ceiling_required"
        else:
            proposed = ((required + headroom_bytes + quantum_bytes - 1) // quantum_bytes) * quantum_bytes
            if proposed > max_budget_bytes:
                action, reason, proposed = "blocked", "policy_ceiling_exceeded", old
            else:
                action, reason = "update", "measured_chain_exceeds_observed_budget"
    return {"schema": "agents-budget-plan/v1", "root": str(root), "config_path": str(path),
            "policy": policy, "effective_budget_bytes": effective_budget_bytes,
            "effective_budget_source": effective_budget_source, "headroom_bytes": headroom_bytes,
            "quantum_bytes": quantum_bytes, "max_budget_bytes": max_budget_bytes,
            "managed_receipt": str(managed_receipt) if managed_receipt else None,
            "measurement_options": options, "measurement": measurement,
            "before": fingerprint, "before_value": old, "proposed_value": proposed,
            "action": action, "reason": reason, "configuration_written": False,
            "runtime_loading_verified": False}


def _copy_permissions(source, destination):
    if not source.exists():
        return
    if os.name != "nt":
        info = source.stat()
        if (info.st_uid, info.st_gid) != (os.getuid(), os.getgid()):
            os.chown(destination, info.st_uid, info.st_gid)
        os.chmod(destination, stat.S_IMODE(info.st_mode))
        return
    # Preserve owner, group and DACL rather than inheriting a new temporary ACL.
    api = ctypes.WinDLL("advapi32", use_last_error=True)
    from ctypes import wintypes
    api.GetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    api.SetFileSecurityW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_void_p]
    api.GetSecurityDescriptorControl.argtypes = [ctypes.c_void_p, ctypes.POINTER(wintypes.WORD), ctypes.POINTER(wintypes.DWORD)]
    needed = ctypes.c_ulong()
    api.GetFileSecurityW(str(source), 7, None, 0, ctypes.byref(needed))
    buf = ctypes.create_string_buffer(needed.value)
    if not needed.value or not api.GetFileSecurityW(str(source), 7, buf, needed.value, ctypes.byref(needed)):
        raise OSError("cannot_read_configuration_permissions")
    control, revision = ctypes.c_ushort(), ctypes.c_ulong()
    if not api.GetSecurityDescriptorControl(buf, ctypes.byref(control), ctypes.byref(revision)):
        raise OSError("cannot_read_configuration_permission_inheritance")
    flags = 7 | (0x80000000 if control.value & 0x1000 else 0x20000000)
    if not api.SetFileSecurityW(str(destination), ctypes.c_ulong(flags), buf):
        raise OSError("cannot_preserve_configuration_permissions")
    os.chmod(destination, stat.S_IMODE(source.stat().st_mode))


def _atomic_config(path, data, expected):
    if _read(path)[1] != expected:
        raise ValueError("configuration_CAS_conflict")
    if expected.get("exists") and not expected["mode"] & stat.S_IWUSR:
        raise PermissionError("readonly_configuration_preserved")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".agents-budget-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        _copy_permissions(path, temporary)
        if _read(path)[1] != expected:
            raise ValueError("configuration_CAS_conflict")
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def _receipt(path, value, create=False):
    data = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    if create:
        with path.open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    else:
        old = _read(path)[1]
        _atomic_config(path, data, old)


def _receipt_location(root, path):
    _safe(path)
    if path.is_relative_to(root):
        first = path.relative_to(root).parts[0]
        if (first.rstrip(" .").lower() if os.name == "nt" else first) == ".workspace":
            raise ValueError("retired_project_workspace_is_not_a_receipt_destination")


def apply_budget(plan, *, receipt_path, authorization):
    if not isinstance(authorization, str) or not authorization.strip():
        raise ValueError("caller_must_supply_confirmed_maintenance_authorization")
    if plan.get("schema") != "agents-budget-plan/v1":
        raise ValueError("invalid_plan")
    path, receipt = Path(plan["config_path"]), Path(os.path.abspath(receipt_path))
    _receipt_location(Path(plan["root"]), receipt)
    if receipt == path or receipt.name in ("AGENTS.md", "AGENTS.override.md", *plan["measurement_options"]["fallback_filenames"]):
        raise ValueError("receipt_overlaps_configuration_or_rules")
    current, fingerprint = _read(path)
    if fingerprint != plan["before"]:
        raise ValueError("configuration_CAS_conflict")
    kwargs = {key: plan[key] for key in ("policy", "effective_budget_bytes", "effective_budget_source", "headroom_bytes", "quantum_bytes", "max_budget_bytes", "managed_receipt")}
    fresh = plan_budget(plan["root"], config_path=path, **kwargs, **plan["measurement_options"])
    if fresh != plan:
        raise ValueError("plan_or_rule_chain_changed; replan")
    if plan["action"] != "update":
        if receipt.exists():
            existing = json.loads(receipt.read_text(encoding="utf-8"))
            existing_path = existing.get("config_path", existing.get("plan", {}).get("config_path"))
            if existing.get("schema") != "agents-budget/v1" or existing_path != str(path):
                raise ValueError("existing_receipt_has_different_scope")
        else:
            _receipt(receipt, {"schema": "agents-budget/v1", "status": "unchanged", "plan": plan,
                               "authorization": authorization, "configuration_written": False}, True)
        return dict(plan, receipt_path=str(receipt), status="unchanged")
    if receipt.exists():
        raise FileExistsError("receipt_already_exists; use_a_new_explicit_receipt")
    changed = _edit(current, plan["proposed_value"])
    backup = receipt.with_name(receipt.name + "." + uuid.uuid4().hex + ".backup")
    receipt.parent.mkdir(parents=True, exist_ok=True)
    if fingerprint["exists"]:
        with backup.open("xb") as stream:
            stream.write(current)
            stream.flush()
            os.fsync(stream.fileno())
        _copy_permissions(path, backup)
    entry = {"schema": "agents-budget/v1", "status": "prepared", "root": plan["root"],
             "config_path": str(path), "authorization": authorization, "policy": plan["policy"],
             "plan": plan, "before_exists": fingerprint["exists"], "before_sha256": _hash(current),
             "before_value": plan["before_value"], "after_value": plan["proposed_value"],
             "after_sha256": _hash(changed), "backup_path": str(backup) if fingerprint["exists"] else None}
    _receipt(receipt, entry, True)
    try:
        _atomic_config(path, changed, fingerprint)
        actual, after = _read(path)
        if actual != changed:
            raise ValueError("configuration_postwrite_conflict")
        entry.update(status="applied", configuration_written=True, after=after)
        _receipt(receipt, entry)
    except BaseException:
        actual, after = _read(path)
        if actual == changed:
            if fingerprint["exists"]:
                _atomic_config(path, current, after)
            else:
                path.unlink()
            entry["status"] = "rolled_back"
        else:
            entry["status"] = "recovery_required" if actual != current else "not_applied"
        try:
            _receipt(receipt, entry)
        except OSError:
            pass  # The prepared receipt and original backup remain the recovery basis.
        raise
    return dict(plan, status="applied", configuration_written=True, receipt_path=str(receipt))


def restore_budget(receipt_path, *, authorization):
    if not isinstance(authorization, str) or not authorization.strip():
        raise ValueError("restore_requires_confirmed_authorization")
    receipt = Path(os.path.abspath(receipt_path))
    entry = json.loads(receipt.read_text(encoding="utf-8"))
    if entry.get("schema") != "agents-budget/v1" or entry.get("status") not in ("applied", "prepared", "recovery_required"):
        raise ValueError("receipt_does_not_describe_a_restorable_change")
    _receipt_location(Path(entry["root"]), receipt)
    path = Path(entry["config_path"])
    _project_path(Path(entry["root"]), path)
    current, before = _read(path)
    if _parse(current).get(KEY) != entry["after_value"]:
        raise ValueError("budget_manually_changed; restore_refused")
    backup = entry.get("backup_path")
    if entry["before_exists"] and (not backup or _hash(Path(backup).read_bytes()) != entry["before_sha256"]):
        raise ValueError("original_backup_missing_or_changed")
    restored = _edit(current, entry["before_value"])
    if not entry["before_exists"] and not restored.strip():
        if _read(path)[1] != before:
            raise ValueError("restore_CAS_conflict")
        path.unlink()
    else:
        _atomic_config(path, restored, before)
    entry.update(status="restored", restore_authorization=authorization,
                 restored_sha256=_hash(restored), configuration_written=True)
    _receipt(receipt, entry)
    return {"status": "restored", "config_path": str(path), "configuration_written": True}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root")
    p.add_argument("--config")
    p.add_argument("--policy", choices=POLICIES, default="preserve")
    p.add_argument("--effective-budget-bytes", type=int)
    p.add_argument("--effective-budget-source")
    p.add_argument("--headroom-bytes", type=int, default=8192)
    p.add_argument("--quantum-bytes", type=int, default=32768)
    p.add_argument("--max-budget-bytes", type=int)
    p.add_argument("--managed-receipt")
    p.add_argument("--fallback-filename", action="append", default=[])
    p.add_argument("--root-marker", action="append", default=None)
    p.add_argument("--no-root-markers", action="store_true")
    p.add_argument("--exclude-name", action="append", default=[])
    p.add_argument("--apply", action="store_true")
    p.add_argument("--receipt")
    p.add_argument("--authorization")
    p.add_argument("--restore", metavar="RECEIPT")
    a = p.parse_args(argv)
    try:
        if a.restore:
            result = restore_budget(a.restore, authorization=a.authorization)
        else:
            if not a.root or not a.config:
                raise ValueError("explicit_root_and_config_required")
            if a.root_marker and a.no_root_markers:
                raise ValueError("choose_markers_or_no_root_markers")
            result = plan_budget(a.root, config_path=a.config, policy=a.policy,
                                 effective_budget_bytes=a.effective_budget_bytes,
                                 effective_budget_source=a.effective_budget_source,
                                 headroom_bytes=a.headroom_bytes, quantum_bytes=a.quantum_bytes,
                                 max_budget_bytes=a.max_budget_bytes, managed_receipt=a.managed_receipt,
                                 fallback_filenames=a.fallback_filename,
                                 root_markers=() if a.no_root_markers else (a.root_marker or (".git",)),
                                 exclude_names=(*checker.DEFAULT_EXCLUDES, *a.exclude_name))
            if a.apply:
                if not a.receipt:
                    raise ValueError("apply_requires_an_explicit_receipt")
                result = apply_budget(result, receipt_path=a.receipt, authorization=a.authorization)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return int(result.get("action") in ("blocked", "preserve"))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(json.dumps({"status": "error", "error_type": type(exc).__name__, "reason": str(exc)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
