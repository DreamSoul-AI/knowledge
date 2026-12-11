"""Bounded Antigravity transcript adapter; never exports hidden thinking/context."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re

IDENTITY = ("step_index", "created_at", "type", "source", "status")
SOURCES = {"USER_INPUT": "USER_EXPLICIT", "PLANNER_RESPONSE": "MODEL",
           "GENERIC": "MODEL", "SYSTEM_MESSAGE": "SYSTEM"}
PRIVATE = {"thinking", "reasoning"}


def clean(value, excluded):
    if isinstance(value, dict):
        result = {}
        for key, child in value.items():
            if key in PRIVATE:
                excluded["hidden_fields"] += 1
            else:
                result[key] = clean(child, excluded)
        return result
    if isinstance(value, list):
        return [clean(child, excluded) for child in value]
    return value


def records(data, through):
    """No source values are included in errors, including malformed JSON errors."""
    result, partial, last = [], False, -1
    for number, line in enumerate(data.splitlines(keepends=True), 1):
        if not line.endswith(b"\n"):
            partial = True
            break
        try:
            row = json.loads(line)
        except (ValueError, UnicodeError):
            raise ValueError("Invalid complete Antigravity JSONL record") from None
        if not isinstance(row, dict) or type(row.get("step_index")) is not int:
            raise ValueError("Antigravity record lacks an integer step_index")
        step = row["step_index"]
        if step < 0 or step <= last:
            raise ValueError("Repeated or reordered Antigravity step_index")
        last = step
        if through is not None and step > through:
            break
        result.append((number, row))
        if step == through:
            break
    return result, partial


def check_location(path, session, filename):
    resolved = Path(path).resolve(strict=True)
    if (resolved.name != filename or resolved.parent.name != "logs"
            or resolved.parent.parent.name != ".system_generated"
            or resolved.parent.parent.parent.name != session):
        raise ValueError("Antigravity source path does not identify the requested conversation")
    return resolved


def same_json(left, right):
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return set(left) == set(right) and all(same_json(left[k], right[k]) for k in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(same_json(a, b) for a, b in zip(left, right))
    return left == right


def comparable_args(short, full):
    if not isinstance(short, dict) or not isinstance(full, dict) or set(short) != set(full):
        return False
    for key, value in short.items():
        if key in PRIVATE:
            continue
        if same_json(value, full[key]):
            continue
        if not isinstance(value, str):
            return False
        try:
            if not same_json(json.loads(value), full[key]):
                return False
        except ValueError:
            return False
    return True


def match(short, full, truncated):
    if any(short.get(k) != full.get(k) for k in IDENTITY):
        raise ValueError("Antigravity full record identity does not match")
    if full.get("truncated_fields"):
        raise ValueError("Antigravity full record is still truncated")
    if "content" not in truncated and short.get("content") != full.get("content"):
        raise ValueError("Untruncated Antigravity content differs between sources")
    a, b = short.get("tool_calls", []), full.get("tool_calls", [])
    if not isinstance(a, list) or not isinstance(b, list) or len(a) != len(b):
        raise ValueError("Antigravity tool list cannot be matched uniquely")
    for left, right in zip(a, b):
        if not isinstance(left, dict) or not isinstance(right, dict) or left.get("name") != right.get("name"):
            raise ValueError("Antigravity tool identity does not match")
        if "tool_calls" not in truncated and not comparable_args(left.get("args"), right.get("args")):
            raise ValueError("Untruncated Antigravity arguments differ between sources")


def requests(text):
    if not isinstance(text, str):
        raise ValueError("Antigravity user content must be text")
    # Only the observed outer wrappers are removed; inner request text is exact.
    pattern = re.compile(r"<USER_REQUEST>(.*?)</USER_REQUEST>", re.S)
    found, cursor, bodies = [], 0, []
    for item in pattern.finditer(text):
        found.append(item)
        bodies.append(text[cursor:item.start()])
        cursor = item.end()
    bodies.append(text[cursor:])
    if not found:
        raise ValueError("Antigravity user request wrapper is missing")
    outside = "".join(bodies)
    for tag in ("ADDITIONAL_METADATA", "USER_SETTINGS_CHANGE"):
        outside = re.sub(r"<" + tag + r">.*?</" + tag + r">", "", outside, flags=re.S)
    if outside.strip() or any("<USER_REQUEST>" in item.group(1) for item in found):
        raise ValueError("Unknown or ambiguous Antigravity user wrapper")
    return [item.group(1) for item in found]


def prepare(source, session, through_id, utc_offset, *, display_timezone, message_time, full_source=None):
    if not re.fullmatch(r"[A-Za-z0-9-]+", session):
        raise ValueError("Invalid Antigravity conversation ID")
    if through_id is not None and not re.fullmatch(r"0|[1-9]\d*", str(through_id)):
        raise ValueError("Antigravity --through-id must be a step_index")
    through = int(through_id) if through_id is not None else None
    path = check_location(source, session, "transcript.jsonl")
    data = path.read_bytes()
    rows, partial = records(data, through)
    if through is not None and not any(row["step_index"] == through for _, row in rows):
        raise ValueError("Antigravity requested step_index not found in complete records")
    full_path = Path(full_source) if full_source is not None else path.with_name("transcript_full.jsonl")
    full_data, full_by_step = None, {}
    if full_source is not None or full_path.exists():
        full_path = check_location(full_path, session, "transcript_full.jsonl")
        if full_path.parent != path.parent:
            raise ValueError("Antigravity transcript pair belongs to different source directories")
        full_data = full_path.read_bytes()
        # Check companion identity uniqueness across its complete lines before
        # selecting the bounded public projection; never retain its raw fields.
        full_rows, _ = records(full_data, None)
        full_by_step = {row["step_index"]: row for _, row in full_rows}
    events, warnings, excluded, restored = [], [], Counter(), Counter()
    if partial:
        warnings.append("Antigravity partial final line omitted; reread later")
    cutoff = None
    for line, original in rows:
        step, kind = original["step_index"], original.get("type")
        if kind not in SOURCES or original.get("source") != SOURCES[kind]:
            raise ValueError("Unknown Antigravity record type or source")
        if not isinstance(original.get("created_at"), str) or not original["created_at"]:
            raise ValueError("Antigravity record lacks a usable identity timestamp")
        if original.get("status") not in {"DONE", "RUNNING"}:
            raise ValueError("Unknown Antigravity record status")
        truncated = original.get("truncated_fields", [])
        if (not isinstance(truncated, list) or any(not isinstance(k, str) for k in truncated)
                or len(truncated) != len(set(truncated))
                or set(truncated) - {"content", "tool_calls", "thinking", "reasoning"}):
            raise ValueError("Unknown Antigravity truncated_fields contract")
        # System and unclassified model-input contexts have no proven public role.
        # Do not copy, reconstruct, classify as replies, or log their values.
        if kind in {"SYSTEM_MESSAGE", "GENERIC"}:
            excluded["system_context" if kind == "SYSTEM_MESSAGE" else "unclassified_context"] += 1
            cutoff = step
            continue
        if original["status"] != "DONE":
            warnings.append("Unfinished Antigravity public step and subsequent records deferred")
            break
        public_truncated = set(truncated) - PRIVATE
        if any(field not in original for field in public_truncated):
            raise ValueError("Declared truncated field missing from short record")
        counterpart = full_by_step.get(step)
        if full_data is not None:
            if counterpart is None:
                raise ValueError("Matching Antigravity full record is missing")
            match(original, counterpart, public_truncated)
        elif public_truncated:
            raise ValueError("Truncated Antigravity public fields require a matching full source")
        row = {k: v for k, v in original.items() if k not in PRIVATE}
        excluded["hidden_fields"] += sum(k in original for k in PRIVATE)
        for field in public_truncated:
            if field not in counterpart:
                raise ValueError("Declared truncated field absent from matching full record")
            row[field] = counterpart[field]
            restored[field] += 1
        prefix = {"source_line": line, "source_step_index": step,
                  "recorded_timestamp": row.get("created_at"), "id_origin": "step_index+slot"}
        media = row.get("media", [])
        if media:
            warnings.append("Antigravity non-text media originals not copied")
        if kind == "USER_INPUT":
            for position, body in enumerate(requests(row.get("content")), 1):
                events.append(dict(prefix, id=f"ag:{step}:user:{position}", kind="user", text=body,
                                   nontext=["media"] if media else []))
            excluded["user_metadata_wrappers"] += 1
        elif "tool_calls" in row:
            if "content" in row:
                raise ValueError("Ambiguous Antigravity reply/tool ordering")
            calls = row["tool_calls"]
            if not isinstance(calls, list) or not calls:
                raise ValueError("Antigravity tool call list is empty or invalid")
            for position, call in enumerate(calls, 1):
                if (not isinstance(call, dict) or not isinstance(call.get("name"), str)
                        or not isinstance(call.get("args"), dict)):
                    raise ValueError("Unsupported Antigravity tool-call shape")
                events.append(dict(prefix, id=f"ag:{step}:tool:{position}", kind="tool_call",
                                   tool_type="antigravity_tool_call", call_id=None,
                                   name=call["name"], input=clean(call["args"], excluded)))
        elif isinstance(row.get("content"), str):
            events.append(dict(prefix, id=f"ag:{step}:reply", kind="commentary",
                               native_phase="unclassified", text=row["content"], nontext=["media"] if media else []))
        else:
            raise ValueError("Antigravity planner record has no public content")
        cutoff = step
    if not events:
        raise ValueError("No verified public Antigravity records selected")
    if through is not None and cutoff != through:
        raise ValueError("Requested Antigravity cutoff was not reached in completed records")
    if excluded["unclassified_context"]:
        warnings.append("GENERIC contexts omitted: public visibility/tool-result pairing not verified; not a complete source export")
    if any(e.get("native_phase") == "unclassified" for e in events):
        warnings.append("Planner content phase is unclassified; no final-answer status inferred")
    zone, messages = display_timezone(utc_offset), {}
    for event in events:
        if event["kind"] not in {"user", "commentary"}:
            continue
        display = message_time(event["recorded_timestamp"], zone)
        if display is None:
            warnings.append("Antigravity message time missing/invalid; not inferred")
        messages[event["id"]] = {"turn_id": None, "source_line": event["source_line"],
                                  "source_step_index": event["source_step_index"], "kind": event["kind"],
                                  "recorded_timestamp": event["recorded_timestamp"], "display": display or "时间未记录"}
    # Hash only the public projection for pagination stability; source hashes are
    # separate opaque provenance and never include raw fields in the output.
    projection = json.dumps({"events": events, "cutoff": cutoff}, ensure_ascii=False, sort_keys=True).encode()
    timing = {"utc_offset": utc_offset, "cutoff_id": str(cutoff),
              "source_prefix_sha256": hashlib.sha256(projection).hexdigest(),
              "note": f"消息时间采用 UTC{utc_offset}；来自 Antigravity created_at，未记录的轮次耗时不推算。",
              "messages": messages, "tasks": {}}
    return {"session_id": session, "source_format": "antigravity", "source_sha256": hashlib.sha256(data).hexdigest(),
            "full_source_sha256": hashlib.sha256(full_data).hexdigest() if full_data is not None else None,
            "through_id": str(cutoff), "events": events, "exclusions": dict(excluded),
            "warnings": list(dict.fromkeys(warnings)), "timing": timing,
            "restored_fields": dict(restored), "identity_basis": "conversation directory + unique step_index/created_at/type/source/status"}
