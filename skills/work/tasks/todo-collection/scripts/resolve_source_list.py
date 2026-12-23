"""Resolve explicit per-user references locally; never discover or read resources."""
import argparse
import json
from pathlib import Path


def normalize(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("invalid_reference")
    return " ".join(value.split()).casefold()


def resolve(data):
    if data.get("schema") != "todo-source-list/v1":
        raise ValueError("unknown_source_list_schema")
    sources, names = {}, {}
    def bind(label, ids):
        key = normalize(label)
        names.setdefault(key, set()).update(ids)
    for source in data.get("sources", []):
        sid = source["id"]
        if not isinstance(sid, str) or not sid.strip() or sid in sources:
            raise ValueError("invalid_or_duplicate_source_id")
        if not isinstance(source.get("enabled"), bool):
            raise ValueError("missing_enabled_decision")
        if not isinstance(source.get("locator"), dict):
            raise ValueError("missing_source_locator")
        if source.get("access_mode") not in ("metadata_only", "reviewed_read"):
            raise ValueError("invalid_access_mode")
        if source.get("enabled") and not source.get("scope_basis", "").strip():
            raise ValueError("missing_scope_basis")
        sources[sid] = source
        aliases = source.get("aliases", [])
        if not isinstance(aliases, list):
            raise ValueError("invalid_aliases")
        bind(sid, [sid])
        for alias in aliases:
            bind(alias, [sid])
    for entry in data.get("semantic_refs", []):
        ids = entry.get("source_ids")
        if not isinstance(ids, list) or not ids or any(s not in sources for s in ids):
            raise ValueError("unknown_index_target")
        bind(entry["label"], ids)
    decisions = []
    for reference in data.get("references", []):
        matches = sorted(names.get(normalize(reference), set()))
        if not matches:
            decisions.append({"reference": reference, "status": "unknown", "source_ids": []})
        elif len(matches) > 1:
            decisions.append({"reference": reference, "status": "ambiguous", "source_ids": matches})
        else:
            sid = matches[0]
            decisions.append({"reference": reference, "status": "resolved" if sources[sid]["enabled"] else "disabled", "source_ids": [sid]})
    selected = sorted({d["source_ids"][0] for d in decisions if d["status"] == "resolved"})
    return {"schema": "todo-source-resolution/v1", "decisions": decisions,
            "selected_sources": [sources[s] for s in selected], "executable": False,
            "fetch_performed": False, "index_ref": data.get("index_ref"),
            "note": "Configuration resolution is not identity authentication, read completion or write authorization."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = resolve(json.loads(Path(args.input).read_text(encoding="utf-8")))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
