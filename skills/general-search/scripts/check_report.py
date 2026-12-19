#!/usr/bin/env python3
"""Read-only Markdown outline/report checks. Python 3.8+, no dependencies."""
import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*)|$)")
FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})(.*)")
INLINE = re.compile(r"(?<![\\\x60])(\x60+)(?!\x60)(.+?)(?<!\x60)\1(?!\x60)")
NUMBER = re.compile(r"^(?:[一二三四五六七八九十百〇零]+、|\([一二三四五六七八九十百〇零\d]+\)|"
                    r"\d+(?:\.\d+)*(?:[.)、](?!\d))|\d+(?:\.\d+)+\s+)\s*")
PLAN = re.compile(r"(?:正文(?:目录|标题树|大纲|结构|章节规划)(?:与逐节规划)?|"
                  r"(?:proposed )?(?:report|body|main text) (?:outline|structure|heading tree|sections))")
REF = re.compile(r"(?:参考(?:文献|资料)(?:\s*\(references\))?|references|bibliography)")
MOVING = re.compile(r"https?://(?:github\.com/[^/\s]+/[^/\s]+/(?:blob|tree)|"
                    r"raw\.githubusercontent\.com/[^/\s]+/[^/\s]+)/(?:main|master)/", re.I)
LINK = re.compile(r"(!?)\[([^\]\n]*)\]\(\s*(?:<([^>]+)>|([^\s)]+))(?:\s+[^)]*)?\)")
BOLD = re.compile(r"(?<![\\*_])(\*\*|__)(?![*_\s])(.+?)(?<!\s)\1(?![*_])")


def visible(lines):
    """Keep original line positions. Ignore fenced blocks and HTML comments."""
    fence, comment = None, False
    for line in lines:
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}[ \t]*" % len(fence), line):
                fence = None
            yield ""
            continue
        start = FENCE.match(line)
        if not comment and start and (start[1][0] == "~" or "\x60" not in start[2]):
            fence = start[1]
            yield ""
            continue
        text = ""
        while line:
            if comment:
                _, marker, line = line.partition("-->")
                comment = not marker
            else:
                index = INLINE.sub(lambda m: " " * len(m[0]), line).find("<!--")
                if index < 0:
                    text += line
                    break
                text += line[:index]
                comment, line = True, line[index + 4:]
        yield text.rstrip()


def label(title):
    text = unicodedata.normalize("NFKC", title).casefold()
    text = LINK.sub(r"\2", text).replace("\x60", "").replace("**", "").strip()
    for _ in range(2):  # e.g. （三）三、机制
        text = NUMBER.sub("", text)
    return " ".join(text.split())


def sections(heads, other, outline):
    """Use an explicitly marked body plan (nested or flat), otherwise the whole tree."""
    if outline:
        other_labels = {label(h[2]) for h in other}
        for i, (depth, _, title) in enumerate(heads):
            if PLAN.fullmatch(label(title)) and label(title) not in other_labels:
                rest = heads[i+1:]
                if rest and rest[0][0] > depth:
                    stop = next((j for j, h in enumerate(rest) if h[0] <= depth), len(rest))
                    return rest[:stop]
                return rest
    if (len(heads) > 1 and heads[0][0] < min(h[0] for h in heads[1:])
            and other):
        top, peer = label(heads[0][2]), label(other[0][2])
        suffix = r"(?:大纲|通用调研|(?:^|\s)(?:outline|report|general search))$"
        if re.search(suffix, top) or re.sub(suffix, "", peer).strip() == top != peer:
            return heads[1:]
    return heads


def index_tree(heads):
    # Preserve hierarchy, repeated titles and sibling order, ignoring numbering.
    tree, counts, stack = {}, Counter(), []
    for level, line, title in heads:
        while stack and stack[-1][0] >= level:
            stack.pop()
        parent = stack[-1][1] if stack else ()
        name = label(title)
        counts[parent, name] += 1
        path = parent + ((name, counts[parent, name]),)
        tree[path] = (line, title)
        stack.append((level, path))
    return tree


def compare(outline, report, emit):
    for left, right, side, rule in [(outline, report, "outline", "missing"),
                                     (report, outline, "report", "extra")]:
        for path, (line, title) in left.items():
            if path in right or (len(path) > 1 and path[:-1] not in right):
                continue  # one finding per missing subtree
            context = " / ".join(x[0] for x in path[:-1])
            message = ("正文未匹配大纲标题 " if rule == "missing" else "大纲未匹配正文标题 ") + title
            notes = rule == "extra" and len(path) > 1 and REF.fullmatch(path[0][0])
            emit(side, line, rule, message + (" (under " + context + ")" if context else ""), bool(notes))
    last = {}
    for path, (line, title) in report.items():
        if path not in outline:
            continue
        wanted = outline[path][0]
        if wanted < last.get(path[:-1], 0):
            emit("report", line, "order", f"同级次序与大纲 L{wanted} 不符 {title}")
        last[path[:-1]] = wanted


def cells(line):
    parts = re.split(r"(?<!\\)\|", line.strip())
    if len(parts) < 2:
        return []
    return [p.strip() for p in parts[int(not parts[0]):len(parts)-int(not parts[-1])]]


def platform(line, prev, n, warn):
    # Structural errors vs. checks requiring context. No attempt to render Markdown.
    if re.match(r"^ {0,3}>", prev) and line.strip() and not re.match(r"^ {0,3}>", line):
        warn(n, "quote_gap", "引用结束后应空一行")
    if re.match(r"^\s*0[.)]\s+", line):
        warn(n, "zero_list", "数字列表从 1 开始")
    if re.match(r"^\s*\d+\\\.\s+", line):
        warn(n, "escaped_list", "数字列表的句点不要转义")
    if any(re.search(r"\s", date) for date in
           re.findall(r"(?:\d{4}\s*年\s*)?\d{1,2}\s*月\s*\d{1,2}\s*日|\d{4}\s*年\s*\d{1,2}\s*月", line)):
        warn(n, "date_space", "中文日期内部不留空格")
    if (re.search(r"\\\[.*?\\\]", line) or line.strip() in (r"\[", r"\]")
            or len(re.findall(r"(?<!\\)\$\$", line)) % 2):
        warn(n, "math", "块级公式使用同一物理行的 $$...$$")
    sep, header = cells(line), cells(prev)
    if sep and len(header) == len(sep) and all(re.fullmatch(r":?-+:?", x) for x in sep):
        bad = [str(k) for k, x in enumerate(header, 1) if x and not
               re.search(r"\*\*.+?\*\*|__.+?__|<(?:b|strong)>", x, re.I)]
        if bad:
            warn(n-1, "table_header", "表头缺少加粗，列 " + ", ".join(bad))
    for link in LINK.finditer(line):
        url = link[3] or link[4]
        if link[1] and re.search(r"\.svg(?:$|[?#])", url, re.I):
            warn(n, "svg", "飞书正文不要嵌入 SVG 图片")
        if not re.match(r"^(?:[a-z][\w+.-]+:(?![\\/])|https?://|//|#)", url, re.I):
            warn(n, "local_link", "检查本地引用是否需替换为已确认的云端链接", True)
    plain = LINK.sub(r"\2", line)
    if len(re.findall(r"(?<![\\*])\*\*(?!\*)", plain)) % 2:
        warn(n, "bold_pair", "加粗符号可能不配对，请预览", True)
    for bold in BOLD.finditer(plain):
        text = bold[2]
        if re.search(r"[。，、；：？！“”‘’（）【】《》]|^[.,;:?!()]|[.,;:?!()]$", text):
            warn(n, "bold_punctuation", "加粗范围内有标点 " + text[:48])
            break


def check(outline, report, feishu=False):
    findings = []

    def emit(side, n, rule, message, advisory=False):
        findings.append(dict(file=side, line=n, severity="warning" if advisory else "error",
                             rule=rule, message=message))

    def parse(text, side):
        def note(n, rule, message, advisory=False):
            emit(side, n, rule, message, advisory)
        heads, prev = [], ""
        lines = list(visible(text.lstrip("\ufeff").splitlines()))
        for n, line in enumerate(lines, 1):
            heading = HEADING.match(line)
            if heading:
                level = len(heading[1])
                title = re.sub(r"\s+#+$", "", heading[2] or "").strip()
                if not title:
                    note(n, "blank_heading", "空标题")
                if heads and level > heads[-1][0] + 1:
                    note(n, "jump", f"H{heads[-1][0]} → H{level} {title}")
                if feishu and not heads and level != 1:
                    note(n, "root", "飞书正文从 H1 开始")
                if feishu and level == 3 and re.match(r"^\d+\.(?=[^\s\d])", title):
                    note(n, "number_gap", "采用三级编号时，句点后宜空一格", True)
                heads.append((level, n, title))
            safe = INLINE.sub("CODE", line)
            if side == "report" and MOVING.search(safe):
                note(n, "moving_ref", "分支链接会变，源码证据宜固定版本", True)
            if feishu:
                platform(safe, prev, n, note)
            prev = safe
        return heads, lines

    def tree(parsed, other, side):
        heads, lines = parsed
        body = sections(heads, other[0], side == "outline")
        if not body:
            emit(side, heads[-1][1] if heads else 1, "no_headings", "未找到实质 Markdown ATX 标题")
        for i, (depth, n, title) in enumerate(body):
            end = body[i+1][1] if i+1 < len(body) else len(lines)+1
            if (i+1 == len(body) or body[i+1][0] <= depth) and not any(lines[n:end-1]):
                emit(side, n, "empty_leaf", "末级标题下未见正文，请复核 " + title, True)
        return index_tree(body)

    x, y = parse(outline, "outline"), parse(report, "report")
    a, b = tree(x, y, "outline"), tree(y, x, "report")
    compare(a, b, emit)
    errors = sum(f["severity"] == "error" for f in findings)
    return dict(ok=not errors, summary=dict(outline_headings=len(a), report_headings=len(b),
                errors=errors, warnings=len(findings)-errors), findings=findings)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outline", type=Path, metavar="OUTLINE")
    parser.add_argument("report", type=Path, metavar="REPORT")
    parser.add_argument("--feishu", action="store_true", help="check Feishu Markdown conventions")
    parser.add_argument("--json", action="store_true", help="emit JSON to stdout")
    args = parser.parse_args()
    try:
        result = check(args.outline.read_text(encoding="utf-8-sig"),
                       args.report.read_text(encoding="utf-8-sig"), args.feishu)
    except (OSError, UnicodeError) as error:
        if not args.json:
            parser.error(str(error))
        print(json.dumps({"ok": False, "input_error": str(error)}))
        return 2
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        for f in result["findings"]:
            print(f"{getattr(args, f['file'])}:{f['line']} {f['severity']} {f['rule']} {f['message']}")
        print("outline={outline_headings} report={report_headings} errors={errors} warnings={warnings}"
              .format(**result["summary"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
