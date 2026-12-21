"""Read-only checkbox check for the explicitly adopted daily-continuation layout."""

import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def load(path, document_id):
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if data.get("ok") is not True or data.get("identity") != "user":
        raise ValueError("Expected a successful user-identity snapshot")
    doc = data["data"]["document"]
    if doc["document_id"] != document_id or type(doc["revision_id"]) is not int:
        raise ValueError("Document identity or revision mismatch")
    root = ET.fromstring("<root>" + doc["content"] + "</root>")
    if root.find("fragment") is not None:
        raise ValueError("A complete document snapshot is required")
    return doc["revision_id"], root


def own_text(node):
    return (node.text or "") + "".join(
        "".join(child.itertext()) + (child.tail or "")
        for child in node if child.tag != "checkbox"
    )


def current(root, day):
    nodes = list(root)
    todo = [i for i, node in enumerate(nodes)
            if node.tag == "h1" and "".join(node.itertext()).strip() == "TODO"]
    if len(todo) != 1:
        raise ValueError("Expected one top-level TODO section")
    index = todo[0] + 1
    if index >= len(nodes) or nodes[index].tag != "h2" or own_text(nodes[index]) != day:
        raise ValueError("Current date differs from the requested transition")
    entries = {}

    def visit(node, prefix):
        if node.tag != "checkbox":
            raise ValueError("Unsupported current checklist block")
        path = prefix + (own_text(node),)
        if path in entries:
            raise ValueError("Ambiguous duplicate checklist path")
        entries[path] = node
        for child in node.findall("checkbox"):
            visit(child, path)

    for node in nodes[index + 1:]:
        if node.tag.startswith("h") and node.tag[1:].isdigit():
            break
        if node.tag == "p" and not own_text(node).strip():
            continue
        visit(node, ())
    if not entries:
        raise ValueError("Empty current checklist")
    return entries


def own_has(node, tag):
    return any(child.tag == tag or child.find(".//" + tag) is not None
               for child in node if child.tag != "checkbox")


def check(before, after, old_day, new_day):
    if before[0] >= after[0] or old_day == new_day:
        raise ValueError("Expected a later readback revision and a new date")
    old, new = current(before[1], old_day), current(after[1], new_day)
    errors = []
    for path, node in old.items():
        target = new.get(path)
        label = " / ".join(path)
        if target is None:
            errors.append({"path": label, "issue": "missing_or_changed_item"})
            continue
        if node.get("done") == "true" and target.get("done") != "false":
            errors.append({"path": label, "issue": "old_day_checkmark_retained"})
        if node.findall("checkbox"):
            if any(n.get("done") != "false" for n in target.iter("checkbox")):
                errors.append({"path": label, "issue": "checked_classification_or_descendant"})
        elif node.get("done") == "true":
            if own_has(node, "b") and not own_has(target, "b"):
                errors.append({"path": label, "issue": "continuation_bold_missing"})
            if not own_has(node, "b") and not own_has(target, "del"):
                errors.append({"path": label, "issue": "noncontinuing_strikethrough_missing"})
    return {"passed": not errors, "checked_paths": len(old), "differences": errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("document-id", "before", "after", "old-day", "new-day"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    try:
        result = check(load(args.before, args.document_id), load(args.after, args.document_id),
                       args.old_day, args.new_day)
    except (ValueError, KeyError, TypeError, ET.ParseError) as error:
        print(json.dumps({"passed": False, "invalid_evidence": str(error)}))
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
