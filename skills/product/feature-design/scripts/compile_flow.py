"""Validate a feature flow and emit JavaScript for Figma's use_figma tool."""
import argparse
import json
from pathlib import Path


def check_text(value, limit, field):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError(f"{field} must contain 1 to {limit} printable characters")


def validate(spec):
    if not isinstance(spec, dict):
        raise ValueError("Expected an object")
    allowed = {"flow", "revision", "project", "item", "font", "screens"}
    if set(spec) - allowed:
        raise ValueError("Unknown sample fields; use native Figma tools for an explicit interaction contract")
    for field in ("flow", "revision", "project", "item"):
        check_text(spec.get(field), 40, field)
    if "font" in spec:
        check_text(spec["font"], 64, "font")
    screens = spec.get("screens")
    if not isinstance(screens, list) or not 1 <= len(screens) <= 12:
        raise ValueError("Expected 1 to 12 screens")
    ids = set()
    for screen in screens:
        if not isinstance(screen, dict):
            raise ValueError("Expected a screen object")
        allowed_screen = {"id", "tone", "status", "title", "detail", "rows", "note", "action", "to"}
        if set(screen) - allowed_screen:
            raise ValueError("Unknown sample screen fields; use native Figma tools for an explicit interaction contract")
        for key, size in (("id", 40), ("status", 18), ("title", 26), ("detail", 105),
                          ("note", 85), ("action", 22), ("to", 40)):
            check_text(screen.get(key), size, key)
        if screen["id"] in ids:
            raise ValueError("Duplicate screen id")
        ids.add(screen["id"])
        if screen.get("tone") not in ("ready", "waiting", "success", "blocked"):
            raise ValueError("Unknown tone")
        rows = screen.get("rows")
        if not isinstance(rows, list) or not 1 <= len(rows) <= 5:
            raise ValueError("Expected 1 to 5 rows")
        for pair in rows:
            if not isinstance(pair, list) or len(pair) != 2:
                raise ValueError("Each row needs a label and value")
            check_text(pair[0], 12, "label")
            check_text(pair[1], 38, "value")
    graph = {s["id"]: s["to"] for s in screens}
    if not set(graph.values()) <= ids:
        raise ValueError("Unresolved destination")
    seen = set()
    cursor = screens[0]["id"]
    while cursor not in seen:
        seen.add(cursor)
        cursor = graph[cursor]
    if ids != seen:
        raise ValueError("Unreachable screen")
    if len(ids) > 1 and any(a == b for a, b in graph.items()):
        raise ValueError("Use a meaningful destination or a single static frame")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--inspect", action="store_true", help="Emit a read-only Figma audit")
    args = parser.parse_args()
    spec = json.loads(args.source.read_text("utf-8-sig"))
    validate(spec)
    template = Path(__file__).with_name("inspect.js" if args.inspect else "render.js")
    data = json.dumps(spec, ensure_ascii=True, separators=(",", ":"))
    script = "const spec = " + data + ";\n" + template.read_text("utf-8")
    with args.output.open("x", encoding="utf-8", newline="\n") as out:
        out.write(script)


if __name__ == "__main__":
    main()
