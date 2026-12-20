"""Export an explicit, frozen Codex source manifest for Agent work-summary review."""

import argparse
from collections import Counter
from datetime import datetime
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys

KINDS = {"user", "final_answer", "commentary", "relay"}
LABELS = {"user": "用户", "final_answer": "正式回复", "commentary": "公开进度", "relay": "转达"}
SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def default_review_skill():
    # Installed skills remain flat; source checkouts may group work-summary.
    script = Path(__file__).resolve()
    flat = script.parents[2] / "conversation-review"
    if (flat / "scripts/records.py").is_file():
        return flat
    if script.parents[2].name == "work" and script.parents[3].name == "skills":
        return script.parents[3] / "conversation-review"
    return flat


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def write_atomic(path, data):
    temporary = path.with_name(path.name + ".pending")
    with temporary.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def moment(value):
    if not isinstance(value, str):
        raise ValueError("Timestamp must be an ISO-8601 string with a UTC offset")
    stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("Timestamp lacks a UTC offset")
    return stamp


def in_window(stamp, window):
    start, end = moment(window["start"]), moment(window["end"])
    return (start < stamp <= end if window["boundary"] == "(start,end]"
            else start <= stamp < end)


def load_adapter(directory):
    path = directory / "scripts" / "records.py"
    if not path.is_file():
        raise ValueError("Install the complete conversation-review package or pass --review-skill")
    spec = importlib.util.spec_from_file_location("work_summary_public_records", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, digest(path.read_bytes())


def validate(plan, adapter):
    if plan.get("schema") != "work-summary-sources-v1":
        raise ValueError("Expected schema work-summary-sources-v1")
    window = plan["window"]
    if moment(window["start"]) >= moment(window["end"]):
        raise ValueError("Window start must precede end")
    adapter.display_timezone(window["utc_offset"])
    if window["boundary"] not in {"(start,end]", "[start,end)"}:
        raise ValueError("Specify an explicit supported window boundary")
    kinds = plan.get("message_kinds", ["user", "final_answer"])
    if not kinds or len(kinds) != len(set(kinds)) or not set(kinds) <= KINDS:
        raise ValueError("Select only supported public message kinds")
    sources = plan["sources"]
    if not isinstance(sources, list) or not sources:
        raise ValueError("Supply a nonempty explicit source list")
    identifiers = []
    for row in sources:
        if not SAFE_ID.fullmatch(row["id"]) or not SAFE_ID.fullmatch(row["session_id"]):
            raise ValueError("Source and session IDs must be safe stable identifiers")
        if row["id"].lower() == "index" or row["id"].endswith(".") or row["id"].split(".")[0].upper() in {
                "CON", "PRN", "AUX", "NUL", *{f"COM{i}" for i in range(1, 10)},
                *{f"LPT{i}" for i in range(1, 10)}}:
            raise ValueError("Source ID is not a portable filename")
        if row.get("format", "codex") != "codex":
            raise ValueError("This batch adapter currently supports Codex JSONL only")
        if not isinstance(row["path"], str) or not row["path"]:
            raise ValueError("Every source needs an exact file path; no directory scan")
        freeze = row["freeze"]
        if type(freeze["max_bytes"]) is not int or freeze["max_bytes"] <= 0:
            raise ValueError("freeze.max_bytes must be a positive byte limit")
        if not SHA256.fullmatch(freeze["sha256"]):
            raise ValueError("freeze.sha256 must identify exactly the frozen byte prefix")
        if "through_id" in freeze and (not isinstance(freeze["through_id"], str) or not freeze["through_id"]):
            raise ValueError("through_id must be a nonempty record ID when supplied")
        mode = row.get("identity", {}).get("kind", "direct")
        if mode not in {"direct", "child", "alias"}:
            raise ValueError("Unknown identity mapping kind")
        if mode != "alias" and row["id"] != row["session_id"]:
            raise ValueError("A differing logical ID needs an explicit verified alias mapping")
        identifiers.append(row["id"])
    if len(identifiers) != len({identifier.casefold() for identifier in identifiers}):
        raise ValueError("Source IDs collide under portable case-insensitive filename rules")
    return kinds


def mapping_proof(row, base):
    identity = row.get("identity", {"kind": "direct"})
    if identity["kind"] == "direct":
        return identity
    proof = identity["proof"]
    raw = (base / proof["path"]).read_bytes()
    if digest(raw) != proof["sha256"]:
        raise ValueError("Mapping evidence hash changed")
    document = json.loads(raw)
    expected = {"kind": identity["kind"], "source_id": row["id"], "session_id": row["session_id"]}
    if identity["kind"] == "child":
        expected.update(parent_id=identity["parent_id"], include_inherited_public=True)
        if identity.get("include_inherited_public") is not True:
            raise ValueError("Explicitly confirm the inherited public-record scope for a child")
    matches = [item for item in document.get("mappings", [])
               if all(item.get(key) == value for key, value in expected.items())]
    if document.get("schema") != "verified-session-mappings-v1" or len(matches) != 1:
        raise ValueError("No unique verified mapping for this exact source/session scope")
    if not matches[0].get("evidence_ref"):
        raise ValueError("Mapping needs a traceable verification reference")
    return identity


def frozen_lines(path, freeze):
    remaining = freeze["max_bytes"]
    with path.open("rb") as handle:
        if os.fstat(handle.fileno()).st_size < remaining:
            raise ValueError("Source is shorter than the frozen prefix")
        number = 0
        while remaining:
            raw = handle.readline(remaining)
            if not raw:
                raise ValueError("Source was truncated while reading the frozen prefix")
            remaining -= len(raw)
            number += 1
            yield number, raw


def verify_prefix(path, freeze):
    sha = hashlib.sha256()
    for _, raw in frozen_lines(path, freeze):
        sha.update(raw)
    if sha.hexdigest() != freeze["sha256"]:
        raise ValueError("Frozen source prefix hash changed")


def capture(path, row, window, identity):
    """Bound and locate records; public-message semantics remain in records.extract."""
    sha, projection, origins = hashlib.sha256(), [], []
    warnings, raw_counts, meta_ids = [], Counter(), []
    unknown_times = 0
    cutoff = row["freeze"].get("through_id")
    found = False
    for number, raw in frozen_lines(path, row["freeze"]):
        sha.update(raw)
        if found:
            continue
        if not raw.endswith(b"\n"):
            warnings.append("Frozen prefix ends with an incomplete line; that line was not parsed")
            continue
        record = json.loads(raw)
        payload = record.get("payload") or {}
        if number == 1 and record.get("type") != "session_meta":
            raise ValueError("The frozen source must start with session_meta")
        if record.get("type") == "session_meta":
            identifier = payload.get("id", payload.get("session_id"))
            meta_ids.append(identifier)
            expected = row["session_id"] if len(meta_ids) == 1 else identity.get("parent_id")
            if identity["kind"] != "child":
                expected = row["session_id"]
            if identifier != expected or (identity["kind"] == "child" and len(meta_ids) > 2):
                raise ValueError("Source session identity does not match the verified mapping")
            if len(meta_ids) == 1:
                if identity["kind"] == "child" and any(
                        payload.get(field) != identity["parent_id"]
                        for field in ("parent_thread_id", "forked_from_id")):
                    raise ValueError("Child metadata does not prove the requested parent relationship")
                projection.append(encoded({"type": "session_meta", "payload": {"id": row["session_id"]}}).replace(b"\n", b" ").rstrip() + b"\n")
                origins.append(number)
            continue
        if not meta_ids:
            raise ValueError("Missing source session metadata")
        try:
            stamp = moment(record.get("timestamp"))
        except (TypeError, ValueError, OverflowError):
            unknown_times += 1
        else:
            if in_window(stamp, window):
                projection.append(raw)
                origins.append(number)
                if record.get("type") == "response_item" and payload.get("type") == "message":
                    if payload.get("role") == "user":
                        raw_counts["user"] += 1
                    elif payload.get("role") == "assistant" and payload.get("phase") == "final_answer":
                        raw_counts["formal"] += 1
        if cutoff and record.get("type") == "response_item" and payload.get("id") == cutoff:
            found = True
    if sha.hexdigest() != row["freeze"]["sha256"]:
        raise ValueError("Frozen source prefix hash changed")
    if not meta_ids or (identity["kind"] == "child" and len(meta_ids) != 2):
        raise ValueError("Expected source identity headers were not obtained")
    if cutoff and not found:
        raise ValueError("Requested cutoff was not found in complete frozen records")
    if unknown_times:
        warnings.append(f"{unknown_times} records have no usable timestamp; not assigned to a window")
    return b"".join(projection), origins, warnings, dict(raw_counts), unknown_times


def render(row, events, timing, window, kinds):
    title = row.get("title", row["id"]).replace("\n", " ").replace("\r", " ")
    lines = [f"# {title}", "", f"来源：`{row['id']}`；实际会话：`{row['session_id']}`。",
             f"窗口：{window['start']} → {window['end']} {window['boundary']}；显示时区 UTC{window['utc_offset']}。",
             "仅导出清单选定的公开消息；隐藏推理、工具载荷和窗口外正文不写入。", ""]
    index = []
    for event in events:
        if event["kind"] not in kinds or event["text"] == "":
            continue
        stamp = event["recorded_timestamp"]
        time = moment(stamp).astimezone(timing["zone"]).isoformat()
        native = timing.get("messages", {}).get(event["id"], {})
        lines.extend([f"### {LABELS[event['kind']]} · `{event['id']}`", "",
                      f"时间：{time}；原行：{event['source_line']}；耗时：" +
                      (f"{native['duration_ms']} ms" if "duration_ms" in native else "未记录") + "。", ""])
        start = len(lines) + 1
        lines.extend("> " + line for line in event["text"].split("\n"))
        end = len(lines)
        lines.append("")
        index.append({"id": event["id"], "kind": event["kind"], "timestamp": stamp,
                      "source_line": event["source_line"], "text_sha256": digest(event["text"].encode()),
                      "markdown_text_start_line": start, "markdown_text_end_line": end,
                      "duration_ms": native.get("duration_ms")})
    return ("\n".join(lines) + "\n").encode("utf-8"), index


def export_one(row, base, plan, kinds, adapter, output, fingerprint, resume):
    identity = mapping_proof(row, base)
    path = (base / row["path"]).resolve()
    receipt_path = output / (row["id"] + ".json")
    markdown_path = output / (row["id"] + ".md")
    previous = None
    if receipt_path.exists():
        previous = json.loads(receipt_path.read_bytes())
        if (not isinstance(previous, dict) or previous.get("schema") != "work-summary-source-export-v1"
                or previous.get("id") != row["id"] or previous.get("session_id") != row["session_id"]
                or previous.get("markdown") != markdown_path.name
                or not isinstance(previous.get("fingerprint"), str)
                or not SHA256.fullmatch(previous["fingerprint"])
                or not isinstance(previous.get("markdown_sha256"), str)
                or not SHA256.fullmatch(previous["markdown_sha256"])):
            raise ValueError("Unowned source receipt exists; preserve it and choose a separate output directory")
    if previous and markdown_path.exists() and digest(markdown_path.read_bytes()) != previous.get("markdown_sha256"):
        raise ValueError("Exported Markdown was modified; preserve it and use a new output directory")
    if resume and previous and previous.get("fingerprint") == fingerprint:
        verify_prefix(path, row["freeze"])
        if markdown_path.is_file() and digest(markdown_path.read_bytes()) == previous.get("markdown_sha256"):
            return dict(previous, reused=True)
    if markdown_path.exists() and previous is None:
        raise ValueError("Unowned output file already exists; choose a separate output directory")
    data, origins, warnings, raw_counts, unknown = capture(path, row, plan["window"], identity)
    # Empty windows still validate identity and frozen bytes, without inventing a public record.
    if len(origins) == 1:
        events, exclusions, parser_warnings = [], {}, []
    else:
        try:
            events, exclusions, parser_warnings = adapter.extract(data, row["session_id"])
        except ValueError as error:
            if str(error) != "No public records selected":
                raise
            events, exclusions, parser_warnings = [], {}, []
    timing, timing_error = {"messages": {}}, None
    if events:
        try:
            timing, timing_warnings = adapter.collect_timing(data, events, plan["window"]["utc_offset"])
            warnings.extend(timing_warnings)
        except ValueError as error:
            timing_error = str(error)
            warnings.append("Native timing validation failed; durations remain unknown")
    for event in events:
        event["source_line"] = origins[event["source_line"] - 1]
    timing["zone"] = adapter.display_timezone(plan["window"]["utc_offset"])
    markdown, messages = render(row, events, timing, plan["window"], kinds)
    warnings.extend(parser_warnings)
    result = {"schema": "work-summary-source-export-v1", "id": row["id"],
              "session_id": row["session_id"], "fingerprint": fingerprint,
              "status": "partial" if warnings else "exported" if messages else "empty_window",
              "source": row["path"], "identity": identity, "freeze": row["freeze"],
              "projection_sha256": digest(data), "markdown": markdown_path.name,
              "markdown_sha256": digest(markdown), "messages": messages, "warnings": warnings,
              "raw_window_role_counts": raw_counts, "timestamp_unknown": unknown,
              "empty_public_records": [{"id": e["id"], "kind": e["kind"],
                                        "timestamp": e["recorded_timestamp"], "source_line": e["source_line"]}
                                       for e in events if e["kind"] in kinds and e["text"] == ""],
              "exclusions": exclusions, "timing_error": timing_error}
    write_atomic(markdown_path, markdown)
    write_atomic(receipt_path, encoded(result))
    return dict(result, reused=False)


def run(manifest, output, review_skill, resume=True):
    plan_raw = manifest.read_bytes()
    plan = json.loads(plan_raw)
    adapter, adapter_sha = load_adapter(review_skill)
    kinds = validate(plan, adapter)
    inputs = {manifest.resolve(), (review_skill / "scripts/records.py").resolve()}
    inputs.update((manifest.parent / row["path"]).resolve() for row in plan["sources"])
    inputs.update((manifest.parent / row["identity"]["proof"]["path"]).resolve()
                  for row in plan["sources"] if row.get("identity", {}).get("kind", "direct") != "direct")
    names = {"index.json", "index.md", ".batch.lock"}
    names.update(row["id"] + suffix for row in plan["sources"] for suffix in (".md", ".json"))
    outputs = {(output / name).resolve() for name in names | {name + ".pending" for name in names}}
    if inputs & outputs:
        raise ValueError("Output would overwrite an input; choose a separate export directory")
    if (output / "index.json").exists():
        prior = json.loads((output / "index.json").read_bytes())
        if prior.get("schema") != "work-summary-export-v1":
            raise ValueError("Output index belongs to another document; choose a separate directory")
    elif (output / "index.md").exists():
        raise ValueError("Unowned output index exists; choose a separate directory")
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".batch.lock"
    descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        os.close(descriptor)
        context = {"plan_sha256": digest(plan_raw), "adapter_sha256": adapter_sha,
                   "exporter_sha256": digest(Path(__file__).read_bytes())}
        results = []
        for row in plan["sources"]:
            try:
                result = export_one(row, manifest.parent, plan, kinds, adapter, output,
                                    digest(encoded({"context": context, "source": row})), resume)
            except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
                result = {"id": row["id"], "session_id": row["session_id"], "status": "unread",
                          "error_type": type(error).__name__, "reason": str(error)}
            results.append(result)
            write_atomic(output / "index.json", encoded({"schema": "work-summary-export-v1", **context,
                         "window": plan["window"], "message_kinds": kinds, "sources": results,
                         "pending_ids": [r["id"] for r in plan["sources"][len(results):]],
                         "semantic_coverage": "not_evaluated"}))
        index = json.loads((output / "index.json").read_bytes())
        index["all_sources_clear"] = all(r["status"] in {"exported", "empty_window"} for r in results)
        write_atomic(output / "index.json", encoded(index))
        lines = ["# 工作总结取材索引", "", "这是公开材料导出结果；重要性、事项归并及语义覆盖仍由 Agent 核验。", ""]
        for result in results:
            location = f"[{result['id']}]({result['markdown']})" if "markdown" in result else result["id"]
            lines.append(f"- {location}：{result['status']}；{len(result.get('messages', []))} 条消息。")
        write_atomic(output / "index.md", ("\n".join(lines) + "\n").encode())
        return index
    finally:
        lock.unlink()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--manifest", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    cli.add_argument("--review-skill", type=Path,
                     default=default_review_skill())
    cli.add_argument("--no-resume", action="store_true")
    args = cli.parse_args()
    try:
        index = run(args.manifest.resolve(), args.output.resolve(), args.review_skill.resolve(), not args.no_resume)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "invalid_request", "reason": str(error)}, ensure_ascii=True))
        return 1
    print(json.dumps({"sources": len(index["sources"]),
                      "statuses": dict(Counter(r["status"] for r in index["sources"])),
                      "messages": sum(len(r.get("messages", [])) for r in index["sources"]),
                      "semantic_coverage": "not_evaluated"}, ensure_ascii=True))
    return 0 if index["all_sources_clear"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
