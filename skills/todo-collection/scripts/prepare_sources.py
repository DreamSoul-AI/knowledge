"""Reconcile explicitly configured, reviewed message snapshots without fetching them."""
import argparse
import copy
import json
from pathlib import Path

from reconcile import reconcile, timestamp

CHANNELS = {
    "im": ("conversation", {"messages", "replies"}),
    "work_message": ("message", {"body", "comments", "replies"}),
    "document_comment": ("message", {"comments", "replies"}),
    "notification": ("conversation", {"notifications"}),
}


def source_id(config):
    """A changed account, object, or time range cannot consume an old cursor."""
    return json.dumps([config["channel"], config["account_id"], config["object_id"],
                       config["since"], config["until"]], ensure_ascii=False, separators=(",", ":"))


def prepare(data):
    if data.get("schema") != "todo-message-snapshots/v1":
        raise ValueError("unknown_snapshot_schema")
    configs, reads = data["configured_sources"], data.get("reads", {})
    ids, sources, metadata, channels = set(), [], {}, {}
    for config in configs:
        channel = config.get("channel")
        if channel not in CHANNELS:
            raise ValueError("unknown_channel")
        for field in ("account_id", "object_id", "since", "until", "scope_basis"):
            if not isinstance(config.get(field), str) or not config[field].strip():
                raise ValueError("missing_configured_scope")
        if timestamp(config["since"]) > timestamp(config["until"]):
            raise ValueError("invalid_scope_range")
        sid = source_id(config)
        if sid in ids:
            raise ValueError("duplicate_configured_scope")
        ids.add(sid)
        if type(config.get("authorized")) is not bool:
            raise ValueError("missing_scope_authorization")
        kind, required = CHANNELS[channel]
        source = {"id": sid, "kind": kind, "authorized": config["authorized"], "pages": []}
        channels[sid] = {"channel": channel, "account_id": config["account_id"],
                         "object_id": config["object_id"], "since": config["since"], "until": config["until"]}
        read = reads.get(sid, {}) if config["authorized"] else {}
        if read.get("error"):
            source["error"] = read["error"]
        for raw_page in read.get("pages", []):
            page = {k: copy.deepcopy(v) for k, v in raw_page.items() if k != "records"}
            page["items"] = []
            page_records = []
            try:
                if not required.issubset(raw_page.get("components", [])):
                    raise ValueError("missing_channel_components")
                # The reconcile engine sees its legacy component names only
                # after the channel-specific completeness checks above pass.
                page["components"] = ["messages"] if kind == "conversation" else ["body", "comments", "replies"]
                for record in raw_page.get("records", []):
                    for field in ("id", "source_ref", "created_at", "modified_at"):
                        if not isinstance(record.get(field), str) or not record[field].strip():
                            raise ValueError("missing_message_metadata")
                    sender_status = record.get("sender_status", "known")
                    if sender_status == "unknown":
                        # Only an explicitly reviewed native system event may lack an author.
                        if (channel != "im" or "sender_id" not in record or record["sender_id"] is not None
                                or record.get("message_type") != "system"
                                or "obligation" not in record or record["obligation"] is not None
                                or record.get("status") != "available"):
                            raise ValueError("invalid_unknown_system_sender")
                    elif sender_status != "known" or not isinstance(record.get("sender_id"), str) or not record["sender_id"].strip():
                        raise ValueError("missing_message_metadata")
                    created, modified = timestamp(record["created_at"]), timestamp(record["modified_at"])
                    if modified < created or modified > timestamp(page["observed_at"]):
                        raise ValueError("invalid_message_times")
                    # Changed old messages are valid, provided their modification
                    # lies in the explicitly configured incremental window.
                    if not timestamp(config["since"]) <= modified <= timestamp(config["until"]):
                        raise ValueError("message_outside_scope")
                    status = record.get("status", "available")
                    if status not in ("available", "deleted", "inaccessible"):
                        raise ValueError("unknown_message_status")
                    if status == "inaccessible":
                        raise ValueError("original_inaccessible")
                    if channel == "notification":
                        if record.get("obligation") is not None:
                            raise ValueError("notification_is_not_original")
                        if not record.get("resolved_original_ref"):
                            raise ValueError("notification_original_unresolved")
                    reviewed = record.get("obligation")
                    if reviewed is None:
                        if status == "deleted":
                            raise ValueError("deleted_without_obligation_resolution")
                        if not isinstance(record.get("exclusion_basis"), str) or not record["exclusion_basis"].strip():
                            raise ValueError("missing_extraction_disposition")
                    else:
                        if record.get("signal") not in ("explicit_assignment", "self_commitment", "reviewed_obligation"):
                            raise ValueError("unreviewed_obligation_signal")
                        if not isinstance(record.get("responsibility_basis"), str) or not record["responsibility_basis"].strip():
                            raise ValueError("missing_responsibility_basis")
                        if status == "deleted" and not reviewed.get("withdrawn"):
                            raise ValueError("deletion_is_not_completion")
                        item = copy.deepcopy(reviewed)
                        item["record_id"], item["source_ref"] = record["id"], record["source_ref"]
                        page["items"].append(item)
                    page_records.append({k: copy.deepcopy(record[k]) for k in
                                         ("id", "sender_id", "sender_status", "message_type", "source_ref", "created_at", "modified_at", "reply_to", "status", "signal", "responsibility_basis", "exclusion_basis", "resolved_original_ref") if k in record})
            except (KeyError, ValueError, TypeError) as exc:
                page["error"] = str(exc)
            source["pages"].append(page)
            # Publish this metadata only if the engine actually commits the page.
            metadata.setdefault(sid, []).append((page, page_records))
        sources.append(source)
    result = reconcile({"schema": "todo-collection/v1", "now": data["now"],
                        "max_age_seconds": data.get("max_age_seconds", 86400),
                        "sources": sources, "state": data.get("state", {"cursors": {}, "candidates": {}}),
                        "hub": data.get("hub", []), "selection": data.get("selection", [])})
    previous = data.get("state", {})
    saved_metadata = copy.deepcopy(previous.get("message_metadata", {}))
    authorized_ids = {s["id"] for s in sources if s["authorized"]}
    saved_metadata = {sid: rows for sid, rows in saved_metadata.items() if sid in authorized_ids}
    for row in result["coverage"]:
        row.update(channels[row["source_id"]])
        sid = row["source_id"]
        for page, page_records in metadata.get(sid, [])[:row["committed_pages"]]:
            for record in page_records:
                saved_metadata.setdefault(sid, {})[record["id"]] = record
    result["next_state"]["message_metadata"] = saved_metadata
    result["message_records"] = [{"source_id": sid, **record} for sid, rows in saved_metadata.items() for record in rows.values()]
    result["configured_source_count"] = len(configs)
    result["ignored_unconfigured_read_count"] = len(set(reads) - ids)
    result["scope"] = "reviewed_snapshots_only"
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() == args.input.resolve():
        raise ValueError("output_must_not_overwrite_input")
    result = prepare(json.loads(args.input.read_text(encoding="utf-8-sig")))
    # Reuse the reconciliation CLI's atomic-output implementation.
    import os
    import tempfile
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=args.output.name + ".", dir=args.output.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        os.replace(temporary, args.output)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


if __name__ == "__main__":
    main()
