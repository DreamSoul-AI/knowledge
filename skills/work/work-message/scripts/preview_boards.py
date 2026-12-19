"""Generate review drafts offline and optionally match two independent saved request sets."""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import date
from html import escape
from pathlib import Path

import check_board_preflight as guard
from markdown_it import MarkdownIt

PARSER = MarkdownIt()
DOC_URL = re.compile(
    r"https://(?:[A-Za-z0-9-]+\.)*(?:feishu\.cn|larksuite\.com)/docx/([A-Za-z0-9]+)(?:[?#].*)?$"
)

VERSION = 1
KEY = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
STATES = {"done", "in-progress", "pending", "blocked", "unverified"}
MAX_MARKDOWN_NUMBER = 999_999_999  # CommonMark allows at most nine digits.


def require(condition, message):
    if not condition:
        raise ValueError(message)


def is_line(value):
    return isinstance(value, str) and bool(value.strip()) and value.splitlines() == [value]


def bulletin_children(children, label):
    """Normalize version 1 bullets, optionally with one nested level."""
    require(isinstance(children, list), f"{label}: expected a list of bullets")
    bullets = []
    for entry in children:
        if is_line(entry):
            bullets.append((entry, []))
            continue
        require(
            isinstance(entry, dict)
            and set(entry) == {"text", "children"}
            and is_line(entry["text"])
            and isinstance(entry["children"], list)
            and bool(entry["children"])
            and all(is_line(line) for line in entry["children"]),
            f"{label}: nested bullets need a single-line parent and nonempty single-line children",
        )
        bullets.append((entry["text"], entry["children"]))
    return bullets


def valid_key(value):
    return isinstance(value, str) and KEY.fullmatch(value) is not None


def header(data, role):
    require(isinstance(data, dict) and data.get("version") == VERSION, f"unsupported {role} version")
    require(type(data["version"]) is int, f"invalid {role} version")
    return date.fromisoformat(data["date"])


def item_index(summary):
    catalog = {}
    require(isinstance(summary["items"], list), "summary items must be a list")
    for entry in summary["items"]:
        require(isinstance(entry, dict), "invalid summary item")
        k = entry["id"]
        require(valid_key(k) and k not in catalog, f"invalid or repeated item ID {k}")
        require(entry["state"] in STATES, f"{k}: invalid state")
        require(entry["visibility"] in {"shareable", "internal"}, f"{k}: invalid visibility")
        require(is_line(entry["text"]), f"{k}: expected single-line entries")
        bulletin_children(entry.get("children", []), k)
        require(
            isinstance(entry["sources"], list)
            and entry["sources"]
            and all(is_line(s) for s in entry["sources"]),
            f"{k}: missing traceable sources",
        )
        catalog[k] = entry
    return catalog


def render_board(board, catalog, title):
    board_id = board["id"]
    require(valid_key(board_id) and is_line(board["label"]), "invalid board ID or label")
    chunks = []
    uses = {}
    review = []
    for section in board["sections"]:
        group, author = section["group"], section.get("author")
        require(
            is_line(group) and (author is None or is_line(author)), f"{board_id}: invalid section label"
        )
        lines = []
        require(isinstance(section["items"], list), f"{board_id}: section items must be a list")
        require(set(section) <= {"group", "author", "items", "start_number"}, "unexpected section field")
        start = section.get("start_number", 1)
        require(
            type(start) is int and 1 <= start <= MAX_MARKDOWN_NUMBER,
            f"{board_id}: start_number must be an integer from 1 to {MAX_MARKDOWN_NUMBER}",
        )
        require(
            start + len(section["items"]) - 1 <= MAX_MARKDOWN_NUMBER,
            f"{board_id}: section numbering exceeds the CommonMark limit",
        )
        for number, pick in enumerate(section["items"], start):
            require(isinstance(pick, (str, dict)), f"{board_id}: invalid route item")
            k = pick if isinstance(pick, str) else pick["item"]
            require(k in catalog and k not in uses, f"{board_id}: unknown or repeated item {k}")
            item = catalog[k]
            require(item["visibility"] == "shareable", f"{board_id}: internal item {k}")
            why = ""
            if isinstance(pick, dict):
                require(
                    set(pick) <= {"item", "text", "children", "reason"}, f"{k}: unknown override field"
                )
                why = pick.get("reason", "")
                require(is_line(why), f"{board_id}: an exception for {k} needs a reason")
            text = pick.get("text", item["text"]) if isinstance(pick, dict) else item["text"]
            children = (
                pick.get("children", item.get("children", []))
                if isinstance(pick, dict)
                else item.get("children", [])
            )
            require(is_line(text), f"{board_id}: invalid preview text for {k}")
            bullets = bulletin_children(children, f"{board_id}/{k}")
            marker = f"{number}. "
            lines.append(marker + text)
            for parent, descendants in bullets:
                indent = " " * len(marker)
                lines.append(f"{indent}- {parent}")
                lines.extend(f"{indent}  - {child}" for child in descendants)
            uses[k] = {"group": group, "children": sum(1 + len(descendants) for _, descendants in bullets)}
            review.append(
                {
                    "item": k,
                    "group": group,
                    "state": item["state"],
                    "sources": item["sources"],
                    "reason": why,
                }
            )
        if lines:
            group_heading = f"### {group}" + (f"\n\n#### {author}" if author else "")
            chunks.append(group_heading + "\n\n" + "\n".join(lines))
    require(bool(chunks), f"{board_id}: nothing explicitly routed")
    return f"## {title}\n\n" + "\n\n".join(chunks) + "\n", uses, review


def build(summary, route):
    day = header(summary, "summary")
    require(day == header(route, "routing"), "routing and summary dates differ")
    catalog = item_index(summary)
    title = f"{day.year}年{day.month}月{day.day}日"
    drafts, review, coverage = {}, {}, {}
    require(isinstance(route["boards"], list) and route["boards"], "empty routing")
    for board in route["boards"]:
        board_id = board["id"]
        require(board_id not in drafts, f"duplicate board {board_id}")
        draft, uses, rows = render_board(board, catalog, title)
        drafts[board_id] = draft
        review[board_id] = {
            "label": board["label"],
            "entries": rows,
            "count": len(uses),
            "subitems": sum(u["children"] for u in uses.values()),
        }
        for item in uses:
            coverage.setdefault(item, []).append(board_id)
    held = [
        {"id": k, "state": v["state"], "visibility": v["visibility"]}
        for k, v in catalog.items()
        if k not in coverage
    ]
    return drafts, {
        "date": day.isoformat(),
        "boards": review,
        "coverage": coverage,
        "held_in_summary": held,
    }


def rich(line, titles):
    out = []
    tags = []
    tokens = PARSER.parseInline(line)[0].children
    index = 0
    while index < len(tokens):
        token = tokens[index]
        kind = token.type
        if kind == "text":
            out.append(escape(token.content))
        elif kind in ("strong_open", "strong_close"):
            tag = "b"
            if kind == "strong_open":
                out.append("<b>")
                tags.append(tag)
            else:
                require(tags.pop() == tag, "unbalanced emphasis")
                out.append("</b>")
        elif kind == "link_open":
            url = token.attrGet("href")
            if match := DOC_URL.fullmatch(url):
                doc_id = match[1]
                end = index + 1
                while tokens[end].type != "link_close":
                    end += 1
                require(
                    all(x.type == "text" for x in tokens[index + 1 : end]),
                    "wrap bold around the document link",
                )
                require(is_line(titles.get(doc_id)), "missing document title")
                title = escape(titles[doc_id], quote=True)
                out.append(
                    f'<cite type="doc" doc-id="{doc_id}" file-type="docx" title="{title}"></cite>'
                )
                index = end
            else:
                link = escape(url, quote=True)
                out.append(f'<a href="{link}">')
                tags.append("a")
        elif kind == "link_close":
            require(tags.pop() == "a", "unbalanced link")
            out.append("</a>")
        else:
            raise ValueError(f"Unexpected inline token {kind}")
        index += 1
    require(not tags, "unclosed markup")
    rendered = "".join(out)
    rendered = re.sub(r"([^>\s（【，。；、])((?:<b>)?<cite\b)", r"\1 \2", rendered)
    rendered = re.sub(r"(</cite>(?:</b>)?)(?=[^<\s，。；、：）】])", r"\1 ", rendered)
    return rendered


def body(markdown, titles):
    result = []
    rows = []

    def flush():
        if not rows:
            return
        first = rows[0][0]
        if [row[0] for row in rows] != list(range(first, first + len(rows))):
            raise ValueError("Ordered list numbers must be consecutive within each section")
        result.append("<ol>")
        for number, line, bullets in rows:
            nested = []
            for parent, children in bullets:
                child_list = ""
                if children:
                    child_list = "<ul>" + "".join(
                        f"<li>{rich(child, titles)}</li>" for child in children
                    ) + "</ul>"
                nested.append(f"<li>{rich(parent, titles)}{child_list}</li>")
            child_list = "<ul>" + "".join(nested) + "</ul>" if nested else ""
            result.append(f'<li seq="{number}">{rich(line, titles)}{child_list}</li>')
        result.append("</ol>")
        rows.clear()

    for line in markdown.splitlines():
        if line.startswith(("## ", "### ", "#### ")):
            flush()
            heading, title = line.split(" ", 1)
            h = len(heading)
            result.append(f"<h{h}>{escape(title)}</h{h}>")
        elif entry := re.match(r"^(\d+)\. (.*)$", line):
            if re.fullmatch(r"[1-9][0-9]{0,8}", entry[1]) is None:
                raise ValueError("Ordered list marker must be a positive integer of up to nine digits")
            rows.append((int(entry[1]), entry[2], []))
        elif subitem := re.match(r"^( +)- (.*)$", line):
            require(bool(rows), "Indented bullet must belong to the preceding ordered item")
            number, _, bullets = rows[-1]
            indent, text = len(subitem[1]), subitem[2]
            require(is_line(text), "Expected nonempty bullet text")
            first_level = len(str(number)) + 2
            # Existing flat drafts used three spaces even for two-digit markers.
            if indent in (3, first_level):
                bullets.append((text, []))
            elif bullets and indent == first_level + 2:
                bullets[-1][1].append(text)
            else:
                raise ValueError("Indented bullet must be at the first level or follow a first-level bullet")
        elif line.strip():
            raise ValueError("unsupported line in board preview")
    flush()
    return "".join(result)


def generate(summary, route, titles):
    require(isinstance(titles, dict), "expected title map")
    drafts, review = build(summary, route)
    xml = {board: body(text, titles) for board, text in drafts.items()}
    for content in xml.values():
        guard.entries(content)
    return drafts, xml, review


def check(xml, approved, prepared, structures=None):
    # A matched pair alone does not show that it describes this draft.
    differences = guard.compare(approved, prepared)
    for board in sorted(set(xml) | set(prepared)):
        if board not in xml or board not in prepared:
            differences.append({"board": board, "issue": "preview and request scopes differ"})
            continue
        blocks = guard.entries(xml[board])
        if structures is not None and board in structures:
            _, path = structures[board]
            headings = [(block[0], block[2]) for block in blocks[:-1]]
            if blocks[-1][0] != "ol" or headings != sorted(path.items()):
                differences.append(
                    {"board": board, "issue": "expected preview for exactly one verified heading path"}
                )
                continue
            # Keep headings in the preview. An append to an existing group writes only items.
            blocks = blocks[-1:]
        if blocks != prepared[board][-1]:
            differences.append({"board": board, "issue": "preview and prepared content differ"})
    return differences


def run(summary, routing, titles, output, approved=None, prepared=None, board_structure=None):
    require((approved is None) == (prepared is None), "provide both saved manifests or neither")
    require(
        board_structure is None or prepared is not None,
        "board structure requires approved and prepared saved manifests",
    )
    drafts, xml, review = generate(*[guard.read_json(p) for p in (summary, routing, titles)])
    status = {"mode": "preview", "passed": None, "boards": len(drafts)}
    if approved is not None:
        old, new = [guard.read_json(p) for p in (approved, prepared)]
        require(isinstance(old, dict) and isinstance(new, dict), "invalid manifests")

        def paths(p, mapping):
            return [
                (p.parent / guard.require_text(s, "receipt filename")).resolve()
                for s in mapping.values()
            ]

        previous, current = paths(approved, old), paths(prepared, new)
        require(
            not set(previous).intersection(current),
            "approval and preparation must use separate receipts",
        )
        require(
            len(set(previous)) == len(previous) and len(set(current)) == len(current),
            "reused board receipt",
        )
        old = guard.read_board_requests(approved, True)
        new = guard.read_board_requests(prepared, True)
        structures = None
        if board_structure is not None:
            structures = guard.read_board_structure(board_structure)
        differences = check(xml, old, new, structures)
        if structures is not None:
            differences.extend(guard.check_existing_groups(board_structure.parent, structures, new))
            status["board_structure"] = sorted(structures)
        status.update(mode="saved_requests", passed=not differences, differences=differences)
    output.mkdir(parents=True, exist_ok=False)
    for board, text in drafts.items():
        (output / f"board-{board}.md").write_text(text, encoding="utf8")
        (output / f"board-{board}.xml").write_text(xml[board], encoding="utf8")
    for name, data in (("review", review), ("result", status)):
        (output / f"{name}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("summary", "routing", "titles", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--approved", type=Path)
    parser.add_argument("--prepared", type=Path)
    parser.add_argument(
        "--board-structure", type=Path, help="independent existing-group evidence for saved requests"
    )
    try:
        status = run(**vars(parser.parse_args()))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ET.ParseError) as error:
        print(f"Invalid preview input or evidence: {error}", file=sys.stderr)
        return 2
    print(json.dumps(status, ensure_ascii=False))
    return int(status["passed"] is False)


if __name__ == "__main__":
    raise SystemExit(main())
