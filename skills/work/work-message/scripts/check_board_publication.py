"""Check Feishu board DocxXML and comment snapshots without network or writes."""

import argparse
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def load_json(path):
    return json.loads(path.read_bytes())


def read_snapshot(directory, filename):
    path = (directory / filename).resolve()
    if not path.is_relative_to(directory):
        raise ValueError(f"Snapshot path is outside the input directory: {filename}")
    payload = load_json(path)
    if payload.get("ok") is not True:
        raise ValueError(f"Snapshot did not return a successful read: {filename}")
    return payload["data"]


def normalized_text(element):
    return " ".join("".join(element.itertext()).split())


def message_ref(message):
    if message is None:
        return None
    return {
        "id": message.get("id"),
        "number": message.get("seq-marker", "").strip(),
        "preview": normalized_text(message)[:64],
    }


class Board:
    def __init__(self, directory, filename):
        self.filename = filename
        self.document = read_snapshot(directory, filename)["document"]
        self.document_id = self.document["document_id"]
        self.revision = self.document["revision_id"]
        root = ET.fromstring(f"<snapshot>{self.document['content']}</snapshot>")
        if len(root) == 1 and root[0].tag == "fragment":
            root = root[0]
        self.scope = {
            "fragment": root.tag == "fragment",
            **{key: root.get(key) for key in ("mode", "requested-start", "requested-end", "keyword")},
        }
        self.messages = []
        self.images = {}
        self.anchor_owners = {}
        group = {}
        seen_headings = set()
        preceding = None
        for block in root:
            if block.tag in HEADINGS:
                group = {tag: title for tag, title in group.items() if tag < block.tag}
                group[block.tag] = normalized_text(block)
                path = tuple(group.items())
                if path in seen_headings:
                    raise ValueError(f"Duplicate heading path in {filename}: {dict(path)}")
                seen_headings.add(path)
                preceding = None
            elif block.tag == "ol":
                for message in block:
                    if message.tag != "li" or not message.get("id"):
                        raise ValueError(f"Expected native list entries with stable IDs: {filename}")
                    self.messages.append((group, message))
                    for descendant in message.iter():
                        anchor = descendant.get("id")
                        if anchor:
                            if anchor in self.anchor_owners:
                                raise ValueError(f"Duplicate block ID in {filename}: {anchor}")
                            self.anchor_owners[anchor] = (group, message)
                    self.add_images(message, group, message, "inside_message")
                    preceding = message
            else:
                self.add_images(block, group, preceding, "following_message")

    def add_images(self, block, group, message, mode):
        for image in block.iter("img"):
            image_id = image.get("id")
            if not image_id or image_id in self.images:
                raise ValueError(f"Expected unique image block IDs: {self.filename}")
            self.images[image_id] = {
                "id": image_id,
                "name": image.get("name"),
                "src": image.get("src"),
                "group": group,
                "placement": mode,
                "message": message_ref(message),
            }

    def require_same_scope(self, other):
        if (self.document_id, self.scope) != (other.document_id, other.scope):
            raise ValueError(f"Board or captured section differs: {self.filename} / {other.filename}")
        if self.revision > other.revision:
            raise ValueError(f"Snapshot revision goes backwards: {self.filename} / {other.filename}")

    def comment_marker(self, comment_id, anchor, message):
        markers = self.document.get("reference_map", {}).get("comments", {})
        for ref, value in markers.items():
            node = ET.fromstring(value["data"])
            if node.get("comment-id") != comment_id or node.get("block-id") != anchor:
                continue
            for child in message.iter():
                if ref in re.split(r"[\s,]+", child.get("comment-refs", "")):
                    return True
        return False


def result(check, passed, **details):
    return {"check": check, "passed": passed, **details}


def compare_images(spec, board):
    before, after = board(spec["before"]), board(spec["after"])
    before.require_same_scope(after)
    replacements = spec.get("replacements", {})
    if set(replacements) - before.images.keys():
        raise ValueError("An explicit replacement must identify an image in the before snapshot")
    target_ids = [replacements.get(image_id, image_id) for image_id in before.images]
    if len(target_ids) != len(set(target_ids)):
        raise ValueError("Two old images may not be mapped to the same new block")

    details = []
    for old_id, old in before.images.items():
        new_id = replacements.get(old_id, old_id)
        new = after.images.get(new_id)
        changes = []
        if new_id != old_id and old_id in after.images:
            changes.append("original_image_still_present")
        if new is None:
            changes.append("image_missing")
        else:
            if old["group"] != new["group"]:
                changes.append("group_changed")
            old_message = old["message"]["id"] if old["message"] else None
            new_message = new["message"]["id"] if new["message"] else None
            if not old_message or not new_message:
                changes.append("adjacent_message_unobserved")
            elif old_message != new_message:
                changes.append("adjacent_message_changed")
            if old["src"] != new["src"] and old_id not in replacements:
                changes.append("linked_image_changed")
        status = "matched"
        if old_id in replacements:
            status = "mapped_replacement"
        if changes:
            status = "mismatch"
        details.append(result(old_id, not changes, status=status, changes=changes, before=old, after=new))
    if not details:
        raise ValueError(f"No old images to check: {before.filename}")
    return result(spec["name"], all(row["passed"] for row in details),
                  snapshots=[before.filename, after.filename],
                  revisions=[before.revision, after.revision], images=details)


def matches_rule(message, rule):
    if not {"contains", "citation"} & rule.keys():
        raise ValueError(f"An item rule needs a text or native-citation selector: {rule['name']}")
    if "contains" in rule and rule["contains"].casefold() not in normalized_text(message).casefold():
        return False
    if "citation" in rule:
        expected = {**rule["citation"], "type": "doc"}
        return any(all(cite.get(key) == value for key, value in expected.items())
                   for cite in message.iter("cite"))
    return True


def entry_signature(node):
    """Compare ordered DocxXML structure, text and links without generated block IDs."""
    tag = "b" if node.tag == "strong" else node.tag
    keys = {"a": ("href",), "cite": ("type", "doc-id", "token", "file-type", "title")}
    link = tuple(node.get(key) for key in keys.get(tag, ()))
    children = tuple((entry_signature(child), child.tail) for child in node)
    return tag, link, node.text, children


def check_entry(item, matches):
    expected = ET.fromstring(item["expected_entry"])
    if (expected.tag != "li" or len(item["expected_groups"]) != 1
            or not matches_rule(expected, item) or expected.find(".//excerpt") is not None):
        raise ValueError(f"Expected one complete matching list entry for {item['name']}")
    unique = len(matches) == 1
    actual_group = matches[0][0] if unique else None
    actual = matches[0][1] if unique else None
    structure_matches = bool(actual is not None and entry_signature(actual) == entry_signature(expected))
    passed = unique and actual_group == item["expected_groups"][0] and structure_matches
    def references(node):
        if node is None:
            return []
        found = []
        for element in node.iter():
            if element.tag == "a":
                found.append({"kind": "url", "target": element.get("href"), "label": normalized_text(element)})
            elif element.tag == "cite":
                found.append({"kind": "document", **{
                    key: element.get(key)
                    for key in ("type", "doc-id", "token", "file-type", "title")
                }})
        return found
    return result("entry_xml", passed, item=item["name"], match_count=len(matches),
                  expected_group=item["expected_groups"][0], actual_group=actual_group,
                  structure_matches=structure_matches,
                  expected_text=normalized_text(expected),
                  actual_text=normalized_text(actual) if actual is not None else None,
                  expected_references=references(expected), actual_references=references(actual))


def check_board(spec, board):
    snapshot = board(spec["snapshot"])
    board(spec["board_baseline"]).require_same_scope(snapshot)
    checks = []
    for group in spec["numbered_groups"]:
        actual = [message.get("seq-marker", "").strip()
                  for location, message in snapshot.messages if location == group]
        expected = [f"{index}." for index in range(1, len(actual) + 1)]
        checks.append(result("numbering", bool(actual) and actual == expected,
                             group=group, expected=expected, actual=actual))
    for item in spec["items"]:
        matches = [(group, message) for group, message in snapshot.messages
                   if matches_rule(message, item)]
        expected = item["expected_groups"]
        actual = [group for group, _ in matches]
        # Repeated paths are significant, so duplicated and misplaced entries both fail.
        expected_paths = sorted(json.dumps(group, sort_keys=True) for group in expected)
        actual_paths = sorted(json.dumps(group, sort_keys=True) for group in actual)
        checks.append(result(item["name"], actual_paths == expected_paths,
                             expected_groups=expected,
                             matches=[{"group": group, "message": message_ref(message)}
                                      for group, message in matches]))
        if "expected_entry" in item:
            checks.append(check_entry(item, matches))
    if not checks:
        raise ValueError(f"No board checks configured: {spec['name']}")
    return result(spec["name"], all(row["passed"] for row in checks),
                  snapshot=snapshot.filename, revision=snapshot.revision, checks=checks)


def read_comment_pages(directory, filenames, board, focused):
    if not filenames:
        raise ValueError("At least one comment snapshot is required")
    comments = {}
    for index, filename in enumerate(filenames):
        page = read_snapshot(directory, filename)
        if page["file_token"] != board.document_id:
            raise ValueError(f"Comment snapshot belongs to a different board: {filename}")
        expects_more = index < len(filenames) - 1
        if not focused and page.get("has_more") is not expects_more:
            raise ValueError(f"Full-set comparison needs ordered pages through has_more=false: {filename}")
        if page["count"] != len(page["items"]):
            raise ValueError(f"Comment count differs from supplied entries: {filename}")
        for item in page["items"]:
            comment_id = item["comment_id"]
            if comment_id in comments:
                raise ValueError(f"Duplicate comment across snapshots: {comment_id}")
            comments[comment_id] = item
    return comments


def comment_observation(board, item):
    if item is None:
        return {"exists": False}
    if not isinstance(item["is_solved"], bool):
        raise ValueError(f"Expected a Boolean solved state: {item['comment_id']}")
    anchor = item["extra"]["content_anchor_id"]
    relation = item["relation"]
    positions = json.loads(relation["relation"])
    position_ids = sorted({position["positionInfo"]["blockID"] for position in positions.values()
                           if position.get("positionInfo", {}).get("blockID")})
    owner = board.anchor_owners.get(anchor)
    observation = {
        "exists": True,
        "anchor": anchor,
        "relation_blocks": position_ids,
        "content_deleted": relation["content_deleted"],
        "solved": item["is_solved"],
        "visible_owner": None,
        "visible_comment_marker": None,
    }
    if owner is not None:
        group, message = owner
        observation["visible_owner"] = {"group": group, **message_ref(message)}
        observation["visible_comment_marker"] = board.comment_marker(item["comment_id"], anchor, message)
    return observation


def compare_comment(comment_id, before, after, expected_status, focused):
    exists = before["exists"] and after["exists"]
    anchor_same = None
    same_visible_entry = None
    solved_matches = None
    if exists:
        anchor_fields = ("anchor", "relation_blocks", "content_deleted")
        anchor_same = all(before[key] == after[key] for key in anchor_fields)
        old_owner, new_owner = before["visible_owner"], after["visible_owner"]
        if old_owner is not None or new_owner is not None or focused:
            same_visible_entry = bool(old_owner and new_owner and
                                      (old_owner["id"], old_owner["group"]) ==
                                      (new_owner["id"], new_owner["group"]))
        observed_status = [before["solved"], after["solved"]]
        solved_matches = (observed_status == expected_status if expected_status is not None
                          else observed_status[0] == observed_status[1])
    marker_matches = None
    if exists and not after["solved"] and (focused or before["visible_comment_marker"]):
        marker_matches = after["visible_comment_marker"] is True
    if exists and focused and (after["content_deleted"] or after["anchor"] not in after["relation_blocks"]):
        anchor_same = False
    passed = bool(exists and anchor_same and same_visible_entry is not False and
                  solved_matches and marker_matches is not False)
    return result(comment_id, passed, before=before, after=after,
                  same_anchor=anchor_same, same_visible_entry=same_visible_entry,
                  solved_matches=solved_matches, expected_status=expected_status,
                  active_marker_matches=marker_matches)


def check_comments(spec, board, directory):
    first, last = board(spec["before"]["snapshot"]), board(spec["after"]["snapshot"])
    first.require_same_scope(last)
    focus = spec.get("focus", [])
    expected = spec.get("expected_solved", {})
    if set(expected) - set(focus):
        raise ValueError("An expected solved-state change must name a focused comment")
    before = read_comment_pages(directory, spec["before"]["pages"], first, bool(focus))
    after = read_comment_pages(directory, spec["after"]["pages"], last, bool(focus))
    ids = focus or sorted(before.keys() | after.keys())
    checked = 0
    failures = 0
    detail = []
    for comment_id in ids:
        old = comment_observation(first, before.get(comment_id))
        new = comment_observation(last, after.get(comment_id))
        check = compare_comment(comment_id, old, new, expected.get(comment_id), bool(focus))
        checked += check["same_visible_entry"] is True
        failures += not check["passed"]
        if focus or not check["passed"] or check["same_visible_entry"] is not None:
            detail.append(check)
    return result(spec["name"], failures == 0, scope="selected_comments" if focus else "supplied_pages",
                  snapshots=[first.filename, last.filename],
                  revisions=[first.revision, last.revision], before_count=len(before),
                  after_count=len(after), compared=len(ids), visible_entry_checks=checked,
                  failures=failures, details=detail)


def run(directory, manifest, scenario):
    spec = load_json(manifest)[scenario]
    boards = {}

    def board(filename):
        if filename not in boards:
            boards[filename] = Board(directory, filename)
        return boards[filename]

    checks = [compare_images(check, board) for check in spec.get("images", [])]
    checks.extend(check_board(check, board) for check in spec.get("boards", []))
    checks.extend(check_comments(check, board, directory) for check in spec.get("comments", []))
    if not checks:
        raise ValueError("No checks configured for the selected scenario")
    return {"scenario": scenario, "passed": all(check["passed"] for check in checks), "checks": checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_directory", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("scenario")
    args = parser.parse_args()
    try:
        output = run(args.snapshot_directory.resolve(), args.manifest, args.scenario)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ET.ParseError) as error:
        print(f"Invalid evidence or manifest: {error}", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if output["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
