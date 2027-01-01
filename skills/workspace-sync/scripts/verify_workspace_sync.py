"""Read-only verification of explicitly supplied workspace-sync evidence (stdlib only)."""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET


def native(path):
    path = Path(path).absolute()
    if os.name == "nt" and not str(path).startswith("\\\\?\\"):
        return Path("\\\\?\\UNC\\" + str(path)[2:]) if str(path).startswith("\\\\") else Path("\\\\?\\" + str(path))
    return path


def load_json(path):
    return json.loads(native(path).read_bytes())


def fingerprint(path):
    stat = native(path).stat()
    return stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino


class FileHashes:
    """Cache repeated paths, while rejecting changes during and after validation."""
    def __init__(self):
        self.cache = {}
        self.bytes = 0

    def sha256(self, path):
        path = str(Path(path).absolute())
        before = fingerprint(path)
        if path in self.cache:
            old, digest = self.cache[path]
            if old != before:
                raise ValueError("file changed during verification: " + path)
            return digest
        digest = hashlib.sha256()
        with native(path).open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
                self.bytes += len(chunk)
        if before != fingerprint(path):
            raise ValueError("file changed while hashing: " + path)
        value = digest.hexdigest()
        self.cache[path] = before, value
        return value

    def read_bytes(self, path):
        """Pin exactly the bytes being parsed, without a second file read."""
        path = str(Path(path).absolute())
        before = fingerprint(path)
        data = native(path).read_bytes()
        self.bytes += len(data)
        entry = before, hashlib.sha256(data).hexdigest()
        if before != fingerprint(path) or self.cache.setdefault(path, entry) != entry:
            raise ValueError("file changed while reading: " + path)
        return data, entry[1]

    def finish(self):
        for path, (before, _) in self.cache.items():
            if before != fingerprint(path):
                raise ValueError("file changed after hashing: " + path)


def resource_rows(value):
    if isinstance(value, dict):
        value = [dict(path=path, sha256=item) if isinstance(item, str)
                 else dict(item, path=item.get("path", path)) if isinstance(item, dict)
                 else item for path, item in value.items()]
    if not isinstance(value, list):
        raise ValueError("resources must be a list or path/hash dictionary")
    for item in value:
        if not isinstance(item, dict) or not item.get("path") or not item.get("sha256"):
            raise ValueError("unrecognized resource shape: " + repr(item)[:200])
        yield item


def run_git(checkout, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(name, None)
    result = subprocess.run(["git", "--no-optional-locks", "--literal-pathspecs",
                             "-c", "core.fsmonitor=false", "-C", str(checkout), *args],
                            env=env, capture_output=True, check=False)
    if result.returncode:
        raise ValueError("git " + " ".join(args[:2]) + ": " + result.stderr.decode("utf-8", "replace")[:500])
    return result.stdout


def prepare(request, reference=None, rename_receipt=None):
    """Freeze an explicit manifest. No search, live sync or authority inference."""
    result = dict(request)
    paths = [request["source_state"], *request["receipt_files"]]
    paths.extend(row["path"] for row in request["observations"])
    if rename_receipt:
        if rename_receipt not in [row["path"] for row in request.get("external_proofs", [])]:
            raise ValueError("rename receipt must be a declared proof")
        result["rename_receipt"] = rename_receipt
    pins = {}
    for path in paths:
        full = Path(path).absolute()
        if ".workspace" in full.parts or ".workspace" in full.resolve().parts:
            raise ValueError("retired directory input forbidden")
        key = str(full)
        if reference is not None:
            pins[key] = reference["input_sha256"][key]
        else:
            with native(full).open("rb") as stream:
                pins[key] = hashlib.file_digest(stream, "sha256").hexdigest()
    if "input_pins" in result and result["input_pins"] != pins:
        raise ValueError("existing pins differ; review the source manifest")
    result["input_pins"] = pins
    return result


def verify_git(request, latest, read, local, hashes, issue):
    git_bytes = 0
    git_rows, target_rows, moves = [], [], []
    git = request.get("git")
    if git:
        try:
            checkout = Path(git["checkout"])
            head = run_git(checkout, "rev-parse", "HEAD").decode().strip()
            for commit in [git["head"], git["base"], *git.get("commits", [])]:
                if len(commit) not in (40, 64) or any(c not in "0123456789abcdef" for c in commit):
                    raise ValueError("full Git commit IDs required")
            run_git(checkout, "merge-base", "--is-ancestor", git["base"], head)
            if head != git["head"]:
                raise ValueError("checkout HEAD differs from fixed expected head")
            if run_git(checkout, "status", "--porcelain"):
                raise ValueError("isolated checkout is not clean")
            if git.get("remote_check"):
                raise ValueError("offline verification only; verify the remote separately")
            for commit in git.get("commits", []):
                run_git(checkout, "merge-base", "--is-ancestor", commit, head)
            changed = set(run_git(checkout, "diff", "--name-only", "--no-renames", "-z", git["base"], head).decode("utf-8").split("\0")) - {""}
            if changed != set(git["payload_paths"]):
                raise ValueError("Git exact payload set differs: " + repr(sorted(changed ^ set(git["payload_paths"]))))
            by_path = {row["path"]: row for row in git["rows"]}
            if len(by_path) != len(git["rows"]):
                raise ValueError("duplicate Git readback path")
            if not set(by_path).issubset(changed):
                raise ValueError("Git readback outside declared change set")
            for row in git["rows"]:
                target = run_git(checkout, "show", head + ":" + row["path"])
                git_bytes += len(target)
                target_sha = hashlib.sha256(target).hexdigest()
                oid = run_git(checkout, "rev-parse", head + ":" + row["path"]).decode().strip()
                if target_sha != row["target_sha256"] or oid != row["blob_oid"]:
                    raise ValueError("Git target hash/blob mismatch: " + row["path"])
                target_rows.append(dict(path=row["path"], target_sha256=target_sha, blob_oid=oid))
                try:
                    raw, source_sha = hashes.read_bytes(local(row["path"]))
                    if source_sha != row["source_sha256"]:
                        raise ValueError("Git source hash mismatch: " + row["path"])
                    git_bytes += len(raw)
                    source_normal, target_normal = raw, target
                    if git.get("allow_eol"):
                        source_normal, target_normal = source_normal.replace(b"\r\n", b"\n"), target_normal.replace(b"\r\n", b"\n")
                    if git.get("allow_trailing_newlines"):
                        source_normal, target_normal = source_normal.rstrip(b"\n"), target_normal.rstrip(b"\n")
                    if source_normal != target_normal:
                        raise ValueError("Git payload content differs: " + row["path"])
                    git_rows.append(dict(path=row["path"], source_sha256=source_sha, target_sha256=target_sha, blob_oid=oid, byte_equal=raw == target))
                except (OSError, ValueError) as exc:
                    issue("git_source", path=row["path"], error=str(exc))
            for path in git.get("absent_paths", []):
                if run_git(checkout, "ls-tree", "-z", head, "--", path):
                    raise ValueError("old path still present: " + path)
                if path not in changed or not run_git(checkout, "ls-tree", "-z", git["base"], "--", path):
                    raise ValueError("old path not proved at base: " + path)
            if request.get("rename_receipt"):
                receipt = read(request["rename_receipt"])
                for commit in (receipt["base"], receipt["head"]):
                    if commit not in git["commits"]:
                        raise ValueError("rename outside fixed history")
                for move in receipt["renames"]:
                    key, old, new = move["key"], move["old_path"], move["path"]
                    proof = read(move["source_proof"])
                    if (old not in git["absent_paths"] or new not in by_path or key not in latest
                            or proof.get("moved") is not True or proof.get("previous_local_path") != old
                            or proof.get("key") != key or proof.get("local_path") != new
                            or latest[key].get("local_path") != new
                            or proof.get("local_sha256") != move["sha256"]
                            or by_path[new]["source_sha256"] != move["sha256"]):
                        raise ValueError("rename identity or path mismatch: " + key)
                    moves.append(dict(key=key, old=old, new=new, sha256=move["sha256"]))
                if sorted(item["old"] for item in moves) != sorted(git["absent_paths"]):
                    raise ValueError("incomplete rename proof")
            if native(checkout / ".workspace").exists():
                raise ValueError("retired directory exists in checkout")
        except (OSError, ValueError) as exc:
            issue("git_verification", error=str(exc))
    return git_bytes, git_rows, target_rows, moves


def verify(request):
    started = time.perf_counter()
    workspace = Path(request["workspace"]).resolve()
    hashes = FileHashes()
    errors, preserved, advances, file_rows = [], [], [], []
    inputs = {}
    pins = request.get("input_pins", {})
    resources = []
    json_bytes = 0
    external_paths = {}
    for entry in request.get("external_resource_paths", []):
        if not entry.get("reason") or not entry.get("proof"):
            raise ValueError("external resource requires an exact path, reason and proof")
        external_paths[str(Path(entry["path"]).resolve())] = entry

    def reject_retired(path):
        if ".workspace" in Path(path).parts or ".workspace" in Path(path).resolve().parts:
            raise ValueError("retired directory input forbidden: " + str(path))

    def read(path):
        path = Path(path).absolute()
        reject_retired(path)
        nonlocal json_bytes
        data, inputs[str(path)] = hashes.read_bytes(path)
        json_bytes += len(data)
        if str(path) in pins and inputs[str(path)] != pins[str(path)]:
            issue("fixed_input_changed", path=str(path), expected=pins[str(path)], actual=inputs[str(path)])
        return json.loads(data)

    def local(path, resource=False):
        value = Path(path)
        value = value.resolve() if value.is_absolute() else (workspace / value).resolve()
        reject_retired(value)
        if not value.is_relative_to(workspace):
            if not resource or str(value) not in external_paths:
                raise ValueError("payload outside workspace: " + str(value))
            entry = external_paths[str(value)]
            reject_retired(entry["proof"])
            hashes.sha256(entry["proof"])
            return value
        if ".workspace" in value.relative_to(workspace).parts:
            raise ValueError("retired directory payload forbidden")
        return value

    def issue(kind, **values):
        errors.append(dict(kind=kind, **values))

    def evidence(path):
        if not path:
            raise ValueError("explicit proof file required")
        reject_retired(path)
        hashes.sha256(path)

    state = read(request["source_state"])
    objects = state["objects"]
    scan = state.get("scan")
    if scan is None or not isinstance(objects, dict):
        raise ValueError("a fixed scan and object map are required")
    current = {key for key, row in objects.items() if key.startswith("docx:") and row.get("seen_scan") == scan}
    excluded = {}
    for row in request.get("exclusions", []):
        if not row.get("reason"):
            raise ValueError("exclusion requires reason")
        excluded[row["key"]] = row["reason"]
    expected = current - set(excluded)
    extras = {row["key"] for row in request.get("extra_allowed", []) if row.get("reason")}
    observations = {row["key"]: row for row in request["observations"]}
    if len(observations) != len(request["observations"]):
        issue("duplicate_observation_id")
    observed = set(observations)
    if not expected and not observed:
        issue("no_document_scope")
    for key in sorted(expected - observed):
        issue("missing_observation", key=key)
    for key in sorted(observed - expected - extras):
        issue("unexpected_observation", key=key)
    observation_meta = {}
    for key, row in observations.items():
        try:
            if key in excluded:
                raise ValueError("excluded object must not be read")
            data = read(row["path"])
            if row.get("sha256") and inputs[str(Path(row["path"]).absolute())] != row["sha256"]:
                raise ValueError("observation sha256 mismatch")
            document = data.get("data", {}).get("document", {})
            if data.get("ok") is not True or data.get("identity") != "user":
                raise ValueError("observation not a successful user response")
            if document.get("document_id") != key.split(":", 1)[1]:
                raise ValueError("observation token mismatch")
            if not isinstance(document.get("content"), str) or document.get("revision_id") in (None, ""):
                raise ValueError("full XML content/revision missing")
            ET.fromstring("<root>" + document["content"] + "</root>")
            observation_meta[key] = dict(revision=document["revision_id"], sha256=inputs[str(Path(row["path"]).absolute())])
        except (OSError, ValueError, ET.ParseError) as exc:
            issue("invalid_observation", key=key, error=str(exc))

    latest = {}
    for path in request["receipt_files"]:
        rows = read(path)
        if not isinstance(rows, list):
            raise ValueError("receipt input must be an object-row list: " + str(path))
        for row in rows:
            latest[row["key"]] = row
    for key in sorted((expected | observed) - set(latest)):
        issue("missing_receipt", key=key)
    exceptions = {row["key"]: row for row in request.get("exceptions", [])}
    for key, row in latest.items():
        if key not in objects and key not in extras:
            issue("unexplained_receipt_scope", key=key)
        if key in observation_meta:
            meta = observation_meta[key]
            if str(row.get("source_revision")) != str(meta["revision"]):
                issue("receipt_observation_revision_mismatch", key=key, receipt=row.get("source_revision"), observation=meta["revision"])
            expected_xml = row.get("origin_layout", {}).get("remote-xml.json")
            if expected_xml and expected_xml != meta["sha256"]:
                issue("receipt_observation_hash_mismatch", key=key)
    documents = {str(local(row["local_path"])): row for row in latest.values() if row.get("local_path") and row.get("local_sha256")}
    resource_paths = set()
    for key, row in latest.items():
        try:
            status = row.get("status", "unknown")
            if status not in {"reused", "downloaded", "authoring-preserved", "local-newer-preserved", "local-changed-preserved", "pending-verification"}:
                raise ValueError("unknown receipt status: " + str(status))
            path, wanted = row.get("local_path"), row.get("local_sha256")
            if not path or not wanted:
                raise ValueError("receipt missing local_path/local_sha256")
            actual = hashes.sha256(local(path))
            result = dict(key=key, path=path, status=status, expected=wanted, actual=actual,
                          hash_equal=actual == wanted, source_equivalence="not_assessed")
            keep = status in {"authoring-preserved", "local-newer-preserved", "local-changed-preserved", "pending-verification"}
            exception = exceptions.get(key)
            if keep or actual != wanted:
                if not exception or not exception.get("reason") or exception.get("kind") not in {"author", "newer", "active", "partial"}:
                    raise ValueError("unexplained preserved state/hash mismatch")
                evidence(exception.get("proof"))
                if actual != wanted and exception["kind"] != "active":
                    raise ValueError("hash mismatch is not an explicitly active local writer")
                preserved.append(dict(result, exception=exception))
            file_rows.append(result)
            for resource in resource_rows(row.get("resources", [])):
                resource_path = local(resource["path"], resource=True)
                resource_paths.add(str(resource_path))
                resource_actual = hashes.sha256(resource_path)
                resources.append(dict(key=key, path=resource["path"], expected=resource["sha256"], actual=resource_actual))
                if resource_actual != resource["sha256"]:
                    newer = documents.get(str(resource_path))
                    if newer and newer["local_sha256"] == resource_actual:
                        evidence(newer.get("evidence"))
                        advances.append(dict(path=resource["path"], old_sha256=resource["sha256"],
                                             current_sha256=resource_actual, proof=newer["evidence"]))
                    else:
                        issue("resource_hash_mismatch", key=key, path=resource["path"], expected=resource["sha256"], actual=resource_actual)
        except (OSError, ValueError) as exc:
            issue("invalid_payload", key=key, error=str(exc))

    git_bytes, git_rows, target_rows, moves = verify_git(request, latest, read, local, hashes, issue)
    if "input_pins" in request:
        required = [request["source_state"], *request["receipt_files"]]
        required.extend(item["path"] for item in request["observations"])
        for path in sorted({str(Path(path).absolute()) for path in required} - set(pins)):
            issue("missing_input_pin", path=path)
    for key in sorted(set(pins) - set(inputs)):
        issue("pinned_input_not_read", path=key)
    if native(workspace / ".workspace").exists():
        issue("retired_directory_exists")
    for proof in request.get("external_proofs", []):
        try:
            evidence(proof["path"])
        except (OSError, ValueError) as exc:
            issue("external_proof_unreadable", error=str(exc))
    try:
        hashes.finish()
    except (OSError, ValueError) as exc:
        issue("input_changed", error=str(exc))
    return dict(passed=not errors, elapsed_seconds=round(time.perf_counter() - started, 4),
                counts=dict(current_docx=len(current), excluded=len(excluded), expected_docx=len(expected),
                            observations=len(observed), receipts=len(latest), payloads=len(file_rows),
                            resource_paths=len(resource_paths), hash_files=len(hashes.cache), hash_bytes=hashes.bytes, git_payloads=len(git_rows), git_targets=len(target_rows),
                            json_parse_bytes=json_bytes, git_compare_bytes=git_bytes, renames=len(moves)),
                statuses=dict(collections.Counter(row.get("status") for row in latest.values())),
                errors=errors, preserved=preserved, controlled_dependency_advances=advances,
                input_sha256=inputs, files=file_rows, git_files=git_rows, git_targets=target_rows, resources=resources,
                observations=observation_meta, renames=moves, scan=scan,
                external_proofs=request.get("external_proofs", []),
                external_resource_paths=request.get("external_resource_paths", []),
                limits=["XML proves complete user observation, not semantic equivalence of rendered Markdown.",
                        "External proofs are readable evidence references, not rerun validations.",
                        "No downloads, baseline writes, Git writes or synchronization performed."])


def markdown(report):
    lines = ["# 工作区同步验证", "", "结果：" + ("通过（含明确保留项）" if report["passed"] else "存在未解释缺口"), "",
             f"耗时 {report['elapsed_seconds']} 秒；哈希 {report['counts']['hash_files']} 文件 / {report['counts']['hash_bytes']} 字节。", "",
             "计数：`" + json.dumps(report["counts"], ensure_ascii=False) + "`", "",
             f"保留项 {len(report['preserved'])}；受控依赖前移 {len(report['controlled_dependency_advances'])}；错误 {len(report['errors'])}。", ""]
    lines.append("差异分组：" + json.dumps(collections.Counter(i["kind"] for i in report["errors"]), ensure_ascii=False))
    for row in report["errors"][:5]:
        lines.append("- " + json.dumps(row, ensure_ascii=False))
    lines += ["", "完整逐项结果、保留依据和输入摘要见同次 JSON。", "", *["- " + item for item in report["limits"]]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True)
    parser.add_argument("--prepare-out")
    parser.add_argument("--reference-report")
    parser.add_argument("--rename-receipt")
    parser.add_argument("--json-out")
    parser.add_argument("--markdown-out")
    args = parser.parse_args(argv)
    if args.prepare_out:
        if args.json_out or args.markdown_out:
            parser.error("prepare and verify are separate")
        outputs = [Path(args.prepare_out).resolve()]
    else:
        if not args.json_out or not args.markdown_out or args.reference_report or args.rename_receipt:
            parser.error("verification requires both report outputs; prepare options not applicable")
        outputs = [Path(args.json_out).resolve(), Path(args.markdown_out).resolve()]
    if len(set(outputs)) != len(outputs) or any(path.exists() or ".workspace" in path.parts for path in outputs):
        parser.error("outputs must be distinct, new explicit paths outside retired directories")
    raw = native(args.request).read_bytes()
    request = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if args.prepare_out:
        reference = load_json(args.reference_report) if args.reference_report else None
        if reference is not None and reference.get("request_sha256") != digest:
            parser.error("reference does not match the original request")
        prepared = prepare(request, reference, args.rename_receipt)
        prepared["original_request_sha256"] = digest
        outputs[0].parent.mkdir(parents=True, exist_ok=True)
        with native(outputs[0]).open("x", encoding="utf-8") as stream:
            json.dump(prepared, stream, ensure_ascii=False, indent=2)
        return 0
    if not request.get("input_pins"):
        parser.error("prepare a pinned manifest using --prepare-out first")
    try:
        report = verify(request)
    except (KeyError, TypeError, ValueError, OSError, AttributeError, IndexError) as exc:
        parser.error(f"invalid or unreadable evidence: {exc}")
    report["request_sha256"] = digest
    report["original_request_sha256"] = request.get("original_request_sha256")
    # Never overwrite an input or production file; create only the two explicit outputs.
    for path in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
    with native(outputs[0]).open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    with native(outputs[1]).open("x", encoding="utf-8") as stream:
        stream.write(markdown(report))
    print(json.dumps({key: report[key] for key in ("passed", "elapsed_seconds", "counts")}, ensure_ascii=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
