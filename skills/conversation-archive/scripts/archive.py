"""Archive one Codex session; adapted from the project's verified offline scripts."""

import argparse
import importlib.util
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_review(review_skill=None):
    skill = Path(review_skill) if review_skill else Path(__file__).resolve().parents[2] / "conversation-review"
    path = skill / "scripts" / "records.py"
    if not path.is_file():
        raise RuntimeError("Missing conversation-review dependency. Install its complete directory "
                           "beside conversation-archive or pass --review-skill <directory>.")
    spec = importlib.util.spec_from_file_location("codex_review_records", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def extract(data, session_id, through_id=None):
    # Retain the previous Python entry for existing callers, with a single parser.
    return load_review().extract(data, session_id, through_id)


def collect_timing(data, events, utc_offset):
    return load_review().collect_timing(data, events, utc_offset)


def __getattr__(name):
    # Compatibility for the previous helper imports; implementations live in review.
    if name in {"public_output", "known_goal_context", "display_timezone",
                "message_time", "duration_text", "CONTEXT_KINDS", "TOOL_TYPES"}:
        return getattr(load_review(), name)
    raise AttributeError(name)


def check_increment(old, new):
    """Same-ID changes or lost/reordered history must not overwrite a valid archive."""
    if len(new) < len(old) or old != new[:len(old)]:
        raise ValueError("Archived records changed, disappeared or reordered; retain previous version")
    return len(new) - len(old)


def quoted(text):
    # Escape Markdown inside operation quotes; the inverse is checked before publishing.
    escaped = re.sub(r"([\\`*_{}\[\]()#+.!>|~=-])", r"\\\1", text)
    return "\n".join("> " + line for line in escaped.split("\n"))


def unquoted(value):
    return re.sub(r"\\([\\`*_{}\[\]()#+.!>|~=-])", r"\1",
                  "\n".join(line[2:] for line in value.split("\n")))


def fence(text):
    marker = "`" * max(3, 1 + max((len(x) for x in re.findall(r"`+", text)), default=0))
    return marker + "text\n", "\n" + marker + "\n"


def conflicts(text):
    marker = None
    previous = ""
    for line in text.splitlines():
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if opening:
            run, tail = opening.groups()
            if marker is None:
                marker = run
            elif run[0] == marker[0] and len(run) >= len(marker) and not tail.strip():
                marker = None
            previous = ""
            continue
        if marker:
            continue
        if line.strip() in {"<send_user_message_question_reply>", "</send_user_message_question_reply>"}:
            return True
        if re.match(r"^ {0,3}#{1,4}(?:\s|$)", line):
            return True
        if previous.strip() and re.fullmatch(r" {0,3}(?:=+|-+)\s*", line):
            return True
        previous = line
    return marker is not None


_REPLY_FENCE = re.compile(r" {0,3}(\x60{3,}|~{3,})(.*)")
_REPLY_LIST_FENCE = re.compile(r"((?: {0,3}(?:[-+*]|\d{1,9}[.)])[ \t]+)+)(\x60{3,}|~{3,})(.*)")
_REPLY_ATX = re.compile(r"( {0,3})#{1,6}(?:[ \t]+|$)(.*)")
_REPLY_HEADING_RENDERER = "reply_headings_v1"


def reply_fence_lines(lines):
    """Mark fenced code, including fences starting immediately after a list marker."""
    protected = []
    marker, list_indent = "", 0
    for line in lines:
        body = line.rstrip("\r\n")
        expanded = body.expandtabs(4)
        indent = len(expanded) - len(expanded.lstrip(" "))
        if marker and list_indent and expanded.strip(" ") and indent < list_indent:
            # Leaving a list closes the contained code block.
            marker, list_indent = "", 0
        if marker:
            end = _REPLY_FENCE.fullmatch(expanded[list_indent:])
            if end and end[1][0] == marker[0] and len(end[1]) >= len(marker) and not end[2].strip(" "):
                marker, list_indent = "", 0
            protected.append(True)
            continue
        opening = _REPLY_FENCE.fullmatch(expanded)
        listed = _REPLY_LIST_FENCE.fullmatch(expanded) if not opening else None
        if opening:
            run, info = opening.groups()
        elif listed:
            prefix, run, info = listed.groups()
        else:
            protected.append(False)
            continue
        # Backticks in a backtick fence's info string invalidate the opener.
        if run[0] == chr(96) and chr(96) in info:
            protected.append(False)
            continue
        marker, list_indent = run, len(prefix) if listed else 0
        protected.append(True)
    return protected, bool(marker)


def render_reply_headings(original):
    lines = re.findall(r"[^\r\n]+(?:\r\n|\r|\n)?|\r\n|\r|\n", original)
    protected, unclosed = reply_fence_lines(lines)
    if unclosed:
        return original, [], True
    pieces, edits, outline, position = [], [], [], 0
    for index, line in enumerate(lines):
        body = line.rstrip("\r\n")
        ending = line[len(body):]
        heading = None if protected[index] else _REPLY_ATX.fullmatch(body)
        value = line
        if heading:
            label = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", heading[2]).strip(" \t")
            separator = ending or "\n"
            if label:
                marker = "__" if label.startswith("*") or label.endswith("*") else "**"
                value = heading[1] + marker + label + marker + ending
                if index and lines[index - 1].strip(" \t\r\n"):
                    value = separator + value
                if index + 1 < len(lines) and lines[index + 1].strip(" \t\r\n"):
                    value += separator
            else:
                value = ending
            edits.append({"start": position, "end": position + len(value), "source_line": line,
                          "display_sha256": digest(value.encode("utf-8"))})
        pieces.append(value)
        # Ignore protected code for the outline conflict check without changing its display.
        outline.append((ending or "\n") if protected[index] else value)
        position += len(value)
    if conflicts("".join(outline)):
        return original, [], True
    return "".join(pieces), edits, False


def restore_reply_headings(display, edits):
    pieces, position = [], 0
    for edit in edits:
        start, end = edit["start"], edit["end"]
        if (not position <= start <= end <= len(display)
                or digest(display[start:end].encode("utf-8")) != edit["display_sha256"]):
            raise ValueError("Displayed reply heading altered")
        pieces.extend((display[position:start], edit["source_line"]))
        position = end
    pieces.append(display[position:])
    return "".join(pieces)


def command_results(output):
    """Reuse the sample's structured-result detection; never parse embedded logs recursively."""
    results = []

    def visit(value):
        if isinstance(value, dict):
            if {"chunk_id", "exit_code", "output"} <= value.keys():
                results.append({"exit_code": value["exit_code"], "output": value["output"]})
            else:
                for child in value.values():
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    decoder = json.JSONDecoder()
    for part in output:
        text = part.get("text", "").lstrip()
        while text.startswith(("{", "[")):
            try:
                value, end = decoder.raw_decode(text)
            except json.JSONDecodeError:
                break
            visit(value)
            text = text[end:].lstrip()
    return results


def render(events, summary, session, title, timing=None):
    if not summary.startswith("# 一、流程摘要\n") or re.search(r"(?m)^# 二、沟通记录", summary):
        raise ValueError("Summary must contain only the first section")
    document = summary.rstrip() + "\n\n"
    if timing is not None:
        document += timing["note"] + "\n\n"
    document += "# 二、沟通记录\n\n"
    spans, agent_open, operations_open, fenced = [], False, False, []
    for event in events:
        kind = event["kind"]
        heading_edits = []
        unclassified_reply = kind == "commentary" and event.get("native_phase") == "unclassified"
        is_reply = kind == "final_answer" or unclassified_reply
        is_operation = kind in {"commentary", "tool_call", "tool_output"} and not is_reply
        if kind in {"user", "attachment_context"}:
            document += "## 用户\n\n"
            if timing is not None and kind == "user":
                document += "*" + timing["messages"][event["id"]]["display"] + "*\n\n"
            agent_open = operations_open = False
        elif not agent_open:
            document += "### Agent\n\n"
            agent_open = True
        if is_operation:
            if not operations_open:
                document += "#### 推理与操作记录\n\n"
                operations_open = True
            if kind.startswith("tool_"):
                label = "工具调用" if kind == "tool_call" else "工具返回"
                detail = label + " " + event["id"]
                if kind == "tool_call":
                    detail += "：" + str(event.get("namespace") or "") + "." + str(event.get("name"))
                else:
                    text = "".join(p.get("text", "") for p in event["output"])
                    results = command_results(event["output"])
                    if results:
                        detail += "；退出码：" + "、".join(str(r["exit_code"]) for r in results)
                    if "truncated" in text.lower():
                        detail += "；原返回含截断标记，缺失内容未补写"
                    for result in results:
                        if result["exit_code"] not in (0, None) and result["output"]:
                            document += quoted("非零退出的实际输出：\n" + result["output"]) + "\n\n"
                document += quoted(detail) + "\n\n"
                continue
            text, transformation = quoted(event["text"]), "escaped_quote"
        else:
            operations_open = False
            if is_reply:
                document += ("#### 公开回复（阶段未标记）\n\n" if unclassified_reply else "#### 正式回复\n\n")
                if timing is not None and (not unclassified_reply or event["id"] in timing["messages"]):
                    document += "*" + timing["messages"][event["id"]]["display"] + "*\n\n"
            elif kind == "relay":
                document += ("**转达消息开始（Agent 转达，非用户直接发言）**\n\n"
                             f"来源会话 ID：`{event['source_thread_id']}`；来源工具：`{event['source_tool']}`。\n\n")
            elif kind == "attachment_context":
                document += "### 附件与上下文\n\n平台提供的附件包装，非用户直接发言。\n\n"
            text, transformation = event["text"], "none"
            if is_reply:
                text, heading_edits, must_fence = render_reply_headings(text)
                if heading_edits:
                    transformation = _REPLY_HEADING_RENDERER
            else:
                must_fence = kind == "attachment_context" or conflicts(text)
            if must_fence:
                opening, closing = fence(text)
                document += opening
                fenced.append(event["id"])
            else:
                closing = ""
        start = len(document)
        document += text
        spans.append({"id": event["id"], "kind": kind, "start": start, "end": len(document),
                      "sha256": digest(event["text"].encode("utf-8")), "transformation": transformation})
        if heading_edits:
            spans[-1]["heading_edits"] = heading_edits
        if not is_operation:
            document += closing
        document += "\n\n"
        if kind == "relay":
            document += "**转达消息结束**\n\n"
    originals = {e["id"]: e["text"] for e in events if "text" in e}
    if len(spans) != len(originals):
        raise ValueError("Not every original message was rendered")
    for span in spans:
        value = document[span["start"]:span["end"]]
        if span["transformation"] == "escaped_quote":
            value = unquoted(value)
        elif span["transformation"] == _REPLY_HEADING_RENDERER:
            value = restore_reply_headings(value, span["heading_edits"])
        if value != originals[span["id"]]:
            raise ValueError("Original text altered: " + span["id"])
    return document, spans, fenced


def default_summary():
    return load_review().archive_summary_template()


def run(source, session, title, output, rules, through_id=None, summary=None, utc_offset="+08:00", review_skill=None,
        source_format="codex", full_source=None):
    if not re.fullmatch(r"[\w\u4e00-\u9fff ()（）.-]+", title) or title in {".", ".."}:
        raise ValueError("Title must be a safe local filename")
    rules_bytes = rules.read_bytes()
    if "#### 推理与操作记录" not in rules_bytes.decode("utf-8-sig"):
        raise ValueError("Rules do not contain the supported H4 operation layout")
    records = load_review(review_skill)
    if source_format == "codex" and full_source is None:
        prepared = records.prepare(source, session, through_id, utc_offset)
    else:
        prepared = records.prepare(source, session, through_id, utc_offset,
                                   source_format=source_format, full_source=full_source)
    events, exclusions, warnings = prepared["events"], prepared["exclusions"], prepared["warnings"]
    timing = prepared["timing"]
    output.mkdir(parents=True, exist_ok=True)
    pointer = output / "current.json"
    previous = None
    if pointer.exists():
        previous = read_json(pointer)
        version_name = previous["version"]
        if not re.fullmatch(r"[a-f0-9]{64}", version_name):
            raise ValueError("Invalid archive version path")
        old_dir = output / "versions" / version_name
        for name, sha in previous["files"].items():
            if Path(name).name != name or digest((old_dir / name).read_bytes()) != sha:
                raise ValueError("Previously generated artifact changed; preserve manual edits")
        old = read_json(old_dir / "archive.json")
        if old["session_id"] != session:
            raise ValueError("Output directory belongs to another session")
        added = check_increment(old["events"], events)
    else:
        added = len(events)
    summary_text = summary.read_text(encoding="utf-8-sig") if summary else records.archive_summary_template()
    document, spans, fenced = render(events, summary_text, session, title, timing)
    archive = {"session_id": session, "events": events}
    archive_bytes = encode(archive)
    timing_bytes = encode(timing)
    version_bytes = archive_bytes + document.encode("utf-8") + timing_bytes + rules_bytes + title.encode("utf-8")
    reply_heading_version = _REPLY_HEADING_RENDERER if any("heading_edits" in span for span in spans) else None
    if reply_heading_version:
        version_bytes += b"\0" + reply_heading_version.encode("ascii")
    version = digest(version_bytes)
    target = output / "versions" / version
    filename = "AI 沟通流程 " + title + ".md"
    counts = dict(Counter(e["kind"] for e in events))
    if previous and previous["version"] == version:
        return {"added": 0, "changed": False, "counts": counts, "document": str(target / filename)}
    verification = {"session_id": session, "source_sha256": prepared["source_sha256"], "cutoff_id": events[-1]["id"],
                    "rules_sha256": digest(rules_bytes), "counts": counts, "added": added,
                    "previous_version": previous["version"] if previous else None,
                    "original_message_checks": len(spans), "all_original_text_exact": True,
                    "message_spans": spans, "fenced_original_messages": fenced,
                    "exclusions": exclusions, "warnings": warnings,
                    "summary_provided": bool(summary), "default_fold_in_markdown": False,
                    "timing_messages": len(timing["messages"]), "utc_offset": utc_offset,
                    "timing_native_durations": sum("duration_ms" in m for m in timing["messages"].values()),
                    "limits": ["Only available source records checked; no fresh UI export comparison",
                               "Non-text attachments not copied", "Truncated source output not reconstructed",
                               "Unknown Codex record formats stop processing", "No cloud sync or scheduling"]}
    if reply_heading_version:
        verification["reply_heading_render_version"] = reply_heading_version
    files = {"archive.json": archive_bytes, filename: document.encode("utf-8"),
             "timing.json": timing_bytes,
             "tools.json": encode([e for e in events if e["kind"].startswith("tool_")]),
             "verification.json": encode(verification)}
    if source_format == "antigravity":
        verification.update(source_format=source_format, source_cutoff_step=prepared["through_id"],
                            full_source_sha256=prepared["full_source_sha256"],
                            restored_fields=prepared["restored_fields"], identity_basis=prepared["identity_basis"])
        verification["limits"] = ["Only verified public projection preserved; GENERIC/system/thinking excluded",
                                  "Only declared truncated fields restored from uniquely matched full records",
                                  "Planner reply phase unclassified; no final status or native duration inferred",
                                  "Non-text attachments not copied; no cloud sync or scheduling"]
        files["verification.json"] = encode(verification)
    target.mkdir(parents=True, exist_ok=True)
    for name, value in list(files.items()):
        path = target / name
        if path.exists():
            existing = path.read_bytes()
            if existing != value:
                if name != "verification.json":
                    raise ValueError("Version collision or edited uncommitted artifact")
                old_report, new_report = json.loads(existing), json.loads(value)
                for field in ["source_sha256", "added", "previous_version"]:
                    old_report.pop(field, None)
                    new_report.pop(field, None)
                if old_report != new_report:
                    raise ValueError("Existing version verification changed")
            files[name] = existing
        else:
            path.write_bytes(value)
    commit = {"session_id": session, "version": version, "document": filename,
              "files": {name: digest(value) for name, value in files.items()}}
    # Immutable versions retain the previous committed archive if a write fails.
    with tempfile.NamedTemporaryFile(dir=output, delete=False) as temporary:
        temporary.write(encode(commit))
        temporary_name = temporary.name
    try:
        os.replace(temporary_name, pointer)
    finally:
        Path(temporary_name).unlink(missing_ok=True)
    return {"added": added, "changed": True, "counts": counts, "document": str(target / filename)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ["source", "session", "title", "output"]:
        parser.add_argument("--" + argument, required=True, type=Path if argument in {"source", "output"} else str)
    parser.add_argument("--rules", type=Path,
                        default=Path(__file__).resolve().parents[1] / "references" / "archive-standard.md",
                        help="Workspace standard; defaults to the bundled archive standard")
    parser.add_argument("--review-skill", type=Path, help="Installed conversation-review directory; defaults to sibling skill")
    parser.add_argument("--source-format", choices=["codex", "antigravity"], default="codex")
    parser.add_argument("--full-source", type=Path, help="Matching Antigravity transcript_full.jsonl; defaults to its sibling")
    parser.add_argument("--through-id")
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--utc-offset", default="+08:00", help="Display offset, default Beijing +08:00")
    args = parser.parse_args()
    print(json.dumps(run(**vars(args)), ensure_ascii=True))


if __name__ == "__main__":
    main()
