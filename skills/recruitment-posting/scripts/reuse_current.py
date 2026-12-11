"""Reuse the structure and language of an approved posting export."""

import argparse
from pathlib import Path
import re


def remove_export_title(markdown):
    return re.sub(r"^<title>[^\n]*</title>[ \t]*\n(?:[ \t]*\n)*", "", markdown, count=1)


def first_paragraph(markdown, heading):
    heading_pattern = rf"(?m)^#{{1,6}}[ \t]+{re.escape(heading)}[ \t]*$"
    matches = list(re.finditer(heading_pattern, markdown))
    if len(matches) != 1:
        raise ValueError(f"Expected one heading named {heading!r}, found {len(matches)}.")
    start = matches[0].end()
    start += len(markdown[start:]) - len(markdown[start:].lstrip("\n"))
    paragraph = re.match(r"[^\n]+(?:\n(?!\n)[^\n]+)*", markdown[start:])
    if not paragraph:
        raise ValueError(f"No paragraph follows {heading!r}.")
    end = start + paragraph.end()
    fragment_end = re.search(r"(?m)^</fragment>[ \t]*$", markdown[start:end])
    if fragment_end:
        end = start + fragment_end.start() - 1
    paragraph_text = markdown[start:end].strip()
    if not paragraph_text or re.match(r"^(?:#|\||[-*+]\s|\d+\.\s|<)", paragraph_text):
        raise ValueError(f"Expected a text paragraph directly after {heading!r}.")
    return start, end, paragraph_text


def reuse_posting(markdown, introduction=None, intro_source_heading="公司简介", posting_heading="公司简介"):
    body = remove_export_title(markdown)
    if introduction is not None:
        start, end, _ = first_paragraph(body, posting_heading)
        _, _, approved = first_paragraph(introduction, intro_source_heading)
        body = body[:start] + approved + body[end:]
    if not body.strip():
        raise ValueError("The posting export has no body.")
    return body.rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("posting", type=Path, help="Markdown export of the current posting")
    parser.add_argument("output", type=Path, help="New preview file")
    parser.add_argument("--introduction", type=Path, help="Markdown with the approved shared introduction")
    parser.add_argument("--intro-source-heading", default="公司简介")
    parser.add_argument("--posting-heading", default="公司简介")
    args = parser.parse_args()
    introduction = args.introduction.read_text(encoding="utf-8-sig") if args.introduction else None
    body = reuse_posting(
        args.posting.read_text(encoding="utf-8-sig"),
        introduction,
        args.intro_source_heading,
        args.posting_heading,
    )
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        output.write(body)


if __name__ == "__main__":
    main()
