#!/usr/bin/env python3
"""Read-only rule inventory and per-directory chain sizing; no config writer."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import stat
from typing import Iterable


DEFAULT_EXCLUDES = (".git", ".tmp", ".shared", ".venv", "venv", "node_modules", "__pycache__")
SOURCE_MODEL = "openai/codex@60f833706f78dd3b923817d27484e6c6b1d79684"
# Rust str::trim uses Unicode White_Space. Python's default strip additionally
# removes U+001C..U+001F, which would undercount real project instructions.
RUST_WHITE_SPACE = "\u0009\u000a\u000b\u000c\u000d\u0020\u0085\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009\u200a\u2028\u2029\u202f\u205f\u3000"


def _filenames(values: Iterable[str]) -> tuple[str, ...]:
    names = []
    for value in values:
        if not isinstance(value, str) or not value or value in (".", "..") or any(c in value for c in "/\\:\0"):
            raise ValueError("Expected simple filenames, not paths")
        if os.path.normcase(value) not in [os.path.normcase(name) for name in names]:
            names.append(value)
    return tuple(names)


def _linked(metadata: os.stat_result) -> bool:
    return stat.S_ISLNK(metadata.st_mode) or bool(
        getattr(metadata, "st_file_attributes", 0) & 0x400
    )


class _Inspection:
    def __init__(self, root: Path, budget: int | None, fallbacks, markers):
        if budget is not None and (not isinstance(budget, int) or isinstance(budget, bool) or budget < 0):
            raise ValueError("budget_bytes must be nonnegative or None")
        self.root = root.resolve(strict=True)
        if not self.root.is_dir():
            raise ValueError("root must be a directory")
        self.budget = budget
        self.names = _filenames(("AGENTS.override.md", "AGENTS.md", *fallbacks))
        self.markers = _filenames(markers)
        self.cache: dict[Path, list[dict]] = {}
        self.errors: list[dict] = []
        self.exclusions: list[dict] = []

    def error(self, path: Path, reason: str):
        self.errors.append({"path": str(path), "reason": reason})

    def rules(self, directory: Path) -> list[dict]:
        if directory in self.cache:
            return self.cache[directory]
        entries = []
        for name in self.names:
            path = directory / name
            try:
                before = path.lstat()
            except FileNotFoundError:
                continue
            except OSError as exc:
                entries.append({"path": str(path), "bytes": None, "error": str(exc)})
                self.error(path, str(exc))
                continue
            if _linked(before):
                # Codex allows symlinks. Do not read an unapproved external target;
                # report incomplete measurement instead of falsely passing it.
                entries.append({"path": str(path), "bytes": None, "error": "linked rule not read"})
                self.error(path, "linked rule not read")
                continue
            if not stat.S_ISREG(before.st_mode):
                continue
            try:
                data = path.read_bytes()
                after = path.stat()
                if (before.st_size, before.st_mtime_ns, before.st_ino) != (
                    after.st_size, after.st_mtime_ns, after.st_ino
                ) or len(data) != after.st_size:
                    raise ValueError("rule changed during measurement; retry")
                content = data.decode("utf-8")
                entries.append({"path": str(path), "bytes": len(data), "has_content": bool(content.strip(RUST_WHITE_SPACE))})
            except (OSError, ValueError) as exc:
                entries.append({"path": str(path), "bytes": None, "error": str(exc)})
                self.error(path, str(exc))
        for index, entry in enumerate(entries):
            # An empty override still masks AGENTS.md, as in the fixed source.
            entry["selected_in_directory"] = index == 0
        self.cache[directory] = entries
        return entries

    def chain(self, cwd: Path) -> dict:
        cwd = cwd.resolve(strict=True)
        if not cwd.is_dir() or not cwd.is_relative_to(self.root):
            raise ValueError("cwd must be a directory inside root")
        upward = []
        directory = cwd
        chain_root = cwd
        while True:
            upward.append(directory)
            found_marker = False
            for marker in self.markers:
                try:
                    (directory / marker).stat()
                    found_marker = True
                except FileNotFoundError:
                    pass
                except OSError as exc:
                    self.error(directory / marker, str(exc))
            if found_marker:
                chain_root = directory
                break
            if directory == self.root or not self.markers:
                upward = [cwd]  # No root marker: Codex checks only the cwd.
                break
            directory = directory.parent
        selected = []
        known = True
        total = 0
        for directory in reversed(upward):
            entries = self.rules(directory)
            if not entries:
                continue
            entry = entries[0]
            selected.append(entry["path"])
            if entry["bytes"] is None:
                known = False
            elif entry["has_content"]:
                total += entry["bytes"]
        return {
            "cwd": str(cwd), "project_root": str(chain_root), "selected_files": selected,
            "chain_bytes": total if known else None,
            "chain_kib": round(total / 1024, 3) if known else None,
            "within_budget": (total <= self.budget) if known and self.budget is not None else None,
        }

    def report(self, contexts: list[dict], mode: str) -> dict:
        files = [entry for directory in sorted(self.cache) for entry in self.cache[directory]]
        sizes = [x["chain_bytes"] for x in contexts if x["chain_bytes"] is not None]
        return {
            "schema_version": 1, "mode": mode, "scope_root": str(self.root),
            "source_model": SOURCE_MODEL, "budget_bytes": self.budget,
            "budget_source": "caller supplied; not resolved client configuration",
            "root_markers": self.markers, "candidate_filenames": self.names,
            "rule_files": files, "contexts": contexts,
            "inventory_bytes": sum(x["bytes"] or 0 for x in files),
            "max_chain_bytes": max(sizes, default=0) if not self.errors else None,
            "complete": not self.errors, "errors": self.errors,
            "excluded": self.exclusions, "configuration_written": False,
            "runtime_loading_verified": False,
        }


def inspect_chain(root, cwd, *, budget_bytes=None, fallback_filenames=(), root_markers=(".git",)) -> dict:
    """Size one execution chain. Only callers choose the root/configuration scope."""
    inspection = _Inspection(Path(root), budget_bytes, fallback_filenames, root_markers)
    return inspection.report([inspection.chain(Path(cwd))], "chain")


def inspect_project(root, *, budget_bytes=None, fallback_filenames=(), root_markers=(".git",),
                    exclude_names=DEFAULT_EXCLUDES) -> dict:
    """Inventory all rule levels, then size each distinct rule-bearing context."""
    inspection = _Inspection(Path(root), budget_bytes, fallback_filenames, root_markers)
    exclusions = {".git", *_filenames(exclude_names)}
    if exclusions.intersection(inspection.names):
        raise ValueError("Cannot exclude a candidate rule filename")
    contexts = []
    for directory, dirs, _ in os.walk(
        inspection.root, followlinks=False,
        onerror=lambda exc: inspection.error(Path(exc.filename or inspection.root), str(exc)),
    ):
        directory = Path(directory)
        retained = []
        for name in sorted(dirs):
            path = directory / name
            if name in exclusions:
                inspection.exclusions.append({"path": str(path), "reason": "excluded directory name"})
                continue
            try:
                if _linked(path.lstat()):
                    inspection.exclusions.append({"path": str(path), "reason": "linked directory not traversed"})
                    continue
            except OSError as exc:
                inspection.error(path, str(exc))
                continue
            retained.append(name)
        dirs[:] = retained
        if inspection.rules(directory) or directory == inspection.root:
            contexts.append(inspection.chain(directory))
    # Sibling branches are separate contexts. inventory_bytes is never the budget requirement.
    return inspection.report(contexts, "tree")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", action="append", required=True, help="Explicit project scope; repeat for a batch")
    parser.add_argument("--cwd", help="Check one chain, instead of all levels; requires one --root")
    parser.add_argument("--budget-bytes", type=int, help="Explicit observed budget; omitted means size only")
    parser.add_argument("--fallback-filename", action="append", default=[])
    parser.add_argument("--root-marker", action="append", default=None)
    parser.add_argument("--no-root-markers", action="store_true")
    parser.add_argument("--exclude-name", action="append", default=[])
    parser.add_argument("--no-default-excludes", action="store_true")
    parser.add_argument("--summary", action="store_true", help="Counts and worst-chain summary; omit the full inventory")
    args = parser.parse_args(argv)
    if args.cwd and len(args.root) != 1:
        parser.error("--cwd requires exactly one --root")
    if args.no_root_markers and args.root_marker:
        parser.error("choose --root-marker or --no-root-markers")
    markers = () if args.no_root_markers else (args.root_marker or (".git",))
    kwargs = {"budget_bytes": args.budget_bytes, "fallback_filenames": args.fallback_filename,
              "root_markers": markers}
    try:
        if args.cwd:
            projects = [inspect_chain(args.root[0], args.cwd, **kwargs)]
        else:
            excluded = (() if args.no_default_excludes else DEFAULT_EXCLUDES) + tuple(args.exclude_name)
            projects = [inspect_project(root, exclude_names=excluded, **kwargs) for root in args.root]
    except (OSError, ValueError) as exc:
        print(json.dumps({"complete": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    output = projects
    if args.summary:
        output = [{
            "scope_root": p["scope_root"], "budget_bytes": p["budget_bytes"],
            "max_chain_bytes": p["max_chain_bytes"], "complete": p["complete"],
            "rule_file_count": len(p["rule_files"]), "context_count": len(p["contexts"]),
            "over_budget_count": sum(c["within_budget"] is False for c in p["contexts"]),
            "excluded_count": len(p["excluded"]), "error_count": len(p["errors"]),
            "first_error": next(iter(p["errors"]), None),
            "configuration_written": False, "runtime_loading_verified": False,
            "details_omitted": True,
        } for p in projects]
    print(json.dumps({"projects": output}, ensure_ascii=False, indent=2))
    if any(not project["complete"] for project in projects):
        return 2
    return int(any(context["within_budget"] is False
                   for project in projects for context in project["contexts"]))


if __name__ == "__main__":
    raise SystemExit(main())
