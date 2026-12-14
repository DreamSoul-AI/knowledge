"""Compare approved and prepared Feishu requests for all boards without sending."""
import argparse
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET


def unique_object(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"Duplicate JSON key: {name}")
        result[name] = value
    return result


def read_json(path):
    with path.open(encoding="utf-8-sig") as source:
        return json.load(source, object_pairs_hook=unique_object)


def require_text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid {name}")
    return value


def request_fields(operation):
    if operation.get("method", "").upper() not in {"POST", "PATCH", "PUT", "DELETE"}:
        raise ValueError("Expected one Feishu write operation")
    endpoint = urlsplit(require_text(operation.get("url"), "request URL"))
    if ((endpoint.scheme, bool(endpoint.netloc)) not in {("", False), ("https", True)}
            or not endpoint.path.startswith("/open-apis/")):
        raise ValueError("Expected a Feishu API route or HTTPS URL")
    body = operation["body"].copy()
    if body.get("format") != "xml":
        raise ValueError("Expected a DocxXML write request")
    content = require_text(body.pop("content", None), "DocxXML content")
    return operation["method"].upper(), endpoint.geturl(), body, entries(content)


def entries(content):
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
    root = ET.fromstring("<root>" + content + "</root>", parser=parser)
    if not len(root) or (root.text or "").strip() or any((node.tail or "").strip() for node in root):
        raise ValueError("Expected complete DocxXML blocks")
    return [element_signature(node) for node in root]


def element_signature(node):
    return (node.tag, node.attrib, node.text,
            [(element_signature(child), child.tail) for child in node])


def read_board_requests(manifest, require_user_account=False):
    data = read_json(manifest)
    if not isinstance(data, dict) or not data:
        raise ValueError("Expected a mapping of board names to request files")
    requests = {}
    for board, source in data.items():
        require_text(board, "board name")
        saved = read_json(manifest.parent / require_text(source, "request filename"))
        if saved.get("ok") is not True or saved.get("dry_run") is not True:
            raise ValueError(f"{board}: expected a successful saved dry run")
        identity = require_text(saved.get("identity"), "request identity")
        account = None
        if require_user_account:
            context = saved["data"].get("context")
            if identity != "user" or not isinstance(context, dict):
                raise ValueError(f"{board}: user account evidence is missing")
            account = tuple(require_text(context.get(name), f"{board}: {name}") for name in ("app_id", "user_open_id"))
        operations = saved["data"]["api"]
        if not isinstance(operations, list) or len(operations) != 1:
            raise ValueError(f"{board}: expected one operation per board")
        requests[board] = (identity, account, *request_fields(operations[0]))
    return requests


def compare(approved, prepared):
    differences = []
    for board in sorted(approved.keys() | prepared.keys()):
        if board not in approved or board not in prepared:
            differences.append({"board": board, "issue": "missing board" if board in approved else "unexpected board"})
            continue
        old_identity, old_account, old_method, old_url, old_body, old_entries = approved[board]
        new_identity, new_account, new_method, new_url, new_body, new_entries = prepared[board]
        if (old_identity, old_method, old_url) != (new_identity, new_method, new_url):
            differences.append({"board": board, "issue": "request identity, method, or destination changed"})
        if old_account != new_account:
            differences.append({"board": board, "issue": "app ID or user account changed"})
        if old_body != new_body:
            fields = sorted(key for key in old_body.keys() | new_body.keys()
                            if key not in old_body or key not in new_body or old_body[key] != new_body[key])
            differences.append({"board": board, "issue": "request fields changed", "fields": fields})
        if len(old_entries) != len(new_entries):
            differences.append({"board": board, "issue": "block count changed",
                                "expected": len(old_entries), "actual": len(new_entries)})
        for number, (old, new) in enumerate(zip(old_entries, new_entries), 1):
            if old != new:
                differences.append({"board": board, "issue": "block text, structure, links, or style changed",
                                    "block": number})
    return differences


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("approved", type=Path)
    parser.add_argument("prepared", type=Path)
    parser.add_argument("--require-user-account", action="store_true", help="require independent app and user evidence")
    options = parser.parse_args()
    try:
        approved = read_board_requests(options.approved, options.require_user_account)
        prepared = read_board_requests(options.prepared, options.require_user_account)
        differences = compare(approved, prepared)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as error:
        print(f"Invalid request evidence: {error}", file=sys.stderr)
        return 2
    print(json.dumps({"passed": not differences, "differences": differences}, ensure_ascii=False))
    return 1 if differences else 0


if __name__ == "__main__":
    raise SystemExit(main())
