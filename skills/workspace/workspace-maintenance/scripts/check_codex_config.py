#!/usr/bin/env python3
"""Inspect selected Codex project configuration; never write or select permissions."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import tomllib


FIELDS = ("sandbox_mode", "approval_policy", "approvals_reviewer")


def inspect_config(root, *, expected=None, require_local=False, check_git=True):
    expected = dict(expected or {})
    if any(key not in FIELDS or not isinstance(value, str) or not value
           for key, value in expected.items()):
        raise ValueError("expected must contain selected nonempty permission strings only")
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("root must be a directory")
    path = root / ".codex/config.toml"
    result = {"root": str(root), "config_path": str(path), "observed": {}, "expected": expected,
              "issues": [], "complete": True, "file_written": False,
              "runtime_permissions_verified": False, "git": None}
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        result["issues"].append("project_config_missing")
        return result
    except OSError as exc:
        result["complete"] = False
        result["issues"].append(type(exc).__name__)
        return result
    try:
        parsed = tomllib.loads(data.decode("utf-8-sig"))
    except (ValueError, UnicodeError) as exc:
        # Do not echo arbitrary TOML, table names, credentials or a source line.
        result["complete"] = False
        result["issues"].append(type(exc).__name__)
        return result
    for key in FIELDS:
        if key in parsed:
            if isinstance(parsed[key], str):
                result["observed"][key] = parsed[key]
            else:
                result["issues"].append("invalid_top_level_type:" + key)
    for key, value in expected.items():
        if key not in result["observed"]:
            result["issues"].append("missing_top_level:" + key)
        elif result["observed"][key] != value:
            result["issues"].append("profile_difference:" + key)
    if check_git:
        def git(*args):
            return subprocess.run(["git", "-C", str(root), *args], capture_output=True)
        try:
            repo = git("rev-parse", "--is-inside-work-tree")
            if repo.returncode:
                if b"not a git repository" in repo.stderr.lower():
                    result["git"] = {"repository": False}
                else:
                    result["complete"] = False
                    result["issues"].append("git_context_unavailable")
            else:
                tracked = git("ls-files", "--error-unmatch", "--", ".codex/config.toml")
                ignored = git("check-ignore", "--quiet", "--no-index", "--", ".codex/config.toml")
                if tracked.returncode not in (0, 1) or ignored.returncode not in (0, 1):
                    result["complete"] = False
                    result["issues"].append("git_check_failed")
                result["git"] = {"repository": True, "tracked": tracked.returncode == 0,
                                 "ignored": ignored.returncode == 0}
                if require_local and tracked.returncode == 0:
                    result["issues"].append("personal_config_is_tracked")
                if require_local and ignored.returncode == 1:
                    result["issues"].append("personal_config_not_ignored")
        except OSError as exc:
            result["complete"] = False
            result["issues"].append("git:" + type(exc).__name__)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", required=True)
    parser.add_argument("--expected", action="append", default=[], metavar="KEY=VALUE",
                        help="Only keys explicitly chosen in the user's existing profile")
    parser.add_argument("--require-local", action="store_true", help="Require ignored and untracked in Git")
    args = parser.parse_args(argv)
    try:
        expected = {}
        for entry in args.expected:
            key, value = entry.split("=", 1)
            if key in expected:
                raise ValueError("duplicate expected key")
            expected[key] = value
        results = [inspect_config(root, expected=expected, require_local=args.require_local)
                   for root in args.root]
    except (OSError, ValueError) as exc:
        print(json.dumps({"complete": False, "error_type": type(exc).__name__}))
        return 2
    print(json.dumps({"projects": results}, ensure_ascii=False, indent=2))
    if any(not result["complete"] for result in results):
        return 2
    return int(any(result["issues"] for result in results))


if __name__ == "__main__":
    raise SystemExit(main())
