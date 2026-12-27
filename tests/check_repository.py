"""Check bilingual index entries and tracked distribution files."""

from pathlib import Path
import json
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
PRODUCT = "skills/product"
PREFERENCES = f"{PRODUCT}/product-search/trial-reader-preferences.local.md"
ARCHIVE = "skills/conversation-archive"
ARCHIVE_ZIP = "skills/conversation-archive.zip"
BRAINSTORM = "skills/brainstorm"
TESTING = "https://github.com/DreamSoul-AI/testing/blob/main/skills/testing/"
README_SECTIONS = {
    "README.md": ("Product", "R&D", "Management"),
    "README_zh.md": ("产品", "研发", "管理"),
}
LINK = re.compile(r"\[[^]\n]+\]\((?:<([^>\n]+)>|([^)\s]+))\)")


def read(root, path):
    return (root / path).read_text(encoding="utf-8")


def section(text, start, end):
    match = re.search(rf"^### (?:（[一二三四五六七八九十]+）)?{re.escape(start)}\s*$([\s\S]*?)^### (?:（[一二三四五六七八九十]+）)?{re.escape(end)}\s*$", text, re.MULTILINE)
    return match.group(1) if match else ""


def check_index(root):
    problems = []
    product_targets = {}
    for name, (product, engineering, next_section) in README_SECTIONS.items():
        text = read(root, name)
        product_section = section(text, product, engineering)
        targets = sorted(
            href
            for row in product_section.splitlines()
            if row.startswith("|")
            for link in LINK.finditer(row)
            if (href := (link.group(1) or link.group(2))).endswith("/SKILL.md")
        )
        product_targets[name] = targets
        # Homepage classification follows the canonical catalog, not an old
        # department subtotal. Every active stable ID appears once in each language.
        import importlib.util
        spec = importlib.util.spec_from_file_location('index_catalog', root / 'skills/knowledge-update/scripts/catalog.py')
        api = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(api)
        expected = {p.relative_to(root).as_posix() + '/SKILL.md' for p in api.primary_catalog(root).values()}
        actual = [link.group(1) or link.group(2) for line in text.splitlines() if line.startswith('|')
                  for link in LINK.finditer(line) if (link.group(1) or link.group(2)).startswith('skills/')
                  and (link.group(1) or link.group(2)).endswith('/SKILL.md')]
        if set(actual) != expected or len(actual) != len(expected):
            problems.append(f'{name}: skill table must contain every canonical ID exactly once')

        development = "Development" if name == "README.md" else "开发"
        match = re.search(rf"^#### (?:\d+\.\s+)?{re.escape(development)}\s*$([\s\S]*?)(?=^#{{1,4}} |\Z)", text, re.MULTILINE)
        table = []
        if match:
            for line in match.group(1).strip().splitlines():
                if line.startswith("|"):
                    table.append(line)
                elif table:
                    break
        header = "| Skill | Purpose | Docs |" if name == "README.md" else "| 技能 | 用途 | 说明 |"
        row = [line for line in text.splitlines() if TESTING + "SKILL.md" in line]
        if (len(row) != 1 or len(table) < 3 or table[0] != header
                or table[1] != "| --- | --- | --- |"
                or any(line.count("|") != 4 for line in table)
                or row[0] not in table[2:] or TESTING + "INSTALL.md" not in row[0]
                or row[0] not in section(text, engineering, next_section).splitlines()):
            problems.append(f"{name}: testing must share the three-column {development} skill table with its setup link")

    if product_targets["README.md"] != product_targets["README_zh.md"]:
        problems.append("Product skill targets differ between the two READMEs")
    return problems


def check_distribution(root, tracked):
    problems = []
    if ARCHIVE_ZIP in tracked:
        problems.append(f"Remove the tracked generated archive at {ARCHIVE_ZIP}")
    for name in README_SECTIONS:
        path = f"{ARCHIVE}/references/{name}"
        if "conversation-archive.zip" in read(root, path):
            problems.append(f"{path}: use the maintained skill directories for installation")

    brainstorm = read(root, f"{BRAINSTORM}/SKILL.md")
    example = f"{BRAINSTORM}/references/probe-example.md"
    if (example not in tracked or "(references/probe-example.md)" not in brainstorm
            or re.search(r"^#{2,6} 完整示例", brainstorm, re.MULTILINE)):
        problems.append(f"{BRAINSTORM}: link to the tracked probe example from SKILL.md")

    ambiguous = {"user.md", "product.md", "trial-reader-preferences.local.md"}
    for path in sorted(tracked):
        if not path.startswith(f"{PRODUCT}/"):
            continue
        if path.rsplit("/", 1)[-1].lower() in ambiguous:
            problems.append(f"{path}: generic or local state file must not be tracked")
            continue
        if not path.endswith(".md"):
            continue
        for link in LINK.finditer(read(root, path)):
            target = urlsplit(link.group(1) or link.group(2))
            if not target.scheme and not target.netloc and target.path:
                destination = root / Path(path).parent / unquote(target.path)
                if not destination.exists():
                    problems.append(f"{path}: missing local link target {target.path}")
    return problems


def check_mirror_distribution(root, tracked):
    rules = json.loads(read(root, 'skills/knowledge-update/references/skill-catalog.json'))
    problems = []
    records = subprocess.check_output(['git', 'ls-files', '-s', '-z'], cwd=root).decode('utf-8').split('\0')
    staged = {}
    for record in filter(None, records):
        metadata, path = record.split('\t', 1)
        mode, blob, stage = metadata.split()
        if stage == '0': staged[path] = (mode, blob)
    for name in rules.get('legacy_mirrors', []):
        legacy, canonical = 'skills/' + name + '/', rules['paths'][name] + '/'
        old = {p[len(legacy):] for p in tracked if p.startswith(legacy)}
        new = {p[len(canonical):] for p in tracked if p.startswith(canonical)}
        if old != new:
            problems.append(f'{name}: distributed mirror file lists differ: '
                            f'missing={sorted(old-new)}, extra={sorted(new-old)}')
        elif any(staged[legacy+p] != staged[canonical+p] for p in old):
            problems.append(f'{name}: staged mirror bytes or modes differ (including stored line endings)')
    return problems


def check_canonical_packages(root, tracked):
    import importlib.util
    spec = importlib.util.spec_from_file_location('distribution_catalog', root / 'skills/knowledge-update/scripts/catalog.py')
    api = importlib.util.module_from_spec(spec); spec.loader.exec_module(api)
    problems = []
    for name, package in api.primary_catalog(root).items():
        relative = package.relative_to(root).as_posix()
        text = (package / 'SKILL.md').read_text(encoding='utf-8-sig')
        if not re.search(r'^name:\s*[\"\']?' + re.escape(name) + r'[\"\']?\s*$', text, re.M):
            problems.append(f'{relative}: skill identity differs from catalog')
        for guide in ('references/README.md', 'references/README_zh.md'):
            if relative + '/' + guide not in tracked:
                problems.append(f'{relative}: missing distributed bilingual guide {guide}')
        for nested in package.rglob('SKILL.md'):
            if nested != package / 'SKILL.md':
                problems.append(f'{relative}: independently installable skill remains nested: {nested.relative_to(package)}')
    return problems


def check_automations_index(root):
    """Keep current automation discovery on each homepage, including both guides."""
    names = {p.name for p in (root / 'automations').iterdir()
             if p.is_dir() and p.name.startswith('scheduled-')
             and (p / 'prompt.md').is_file()}
    expected = {(name, guide) for name in names for guide in ('README.md', 'README_zh.md')}
    problems = []
    for homepage in README_SECTIONS:
        guides = []
        for line in read(root, homepage).splitlines():
            if not line.startswith('|'):
                continue
            for link in LINK.finditer(line):
                target = link.group(1) or link.group(2)
                match = re.fullmatch(r'automations/(scheduled-[a-z-]+)/(README(?:_zh)?\.md)', target)
                if match:
                    guides.append(match.groups())
                    if not (root / target).is_file():
                        problems.append(f'{homepage}: missing automation guide {target}')
        if set(guides) != expected or len(guides) != len(expected):
            problems.append(f'{homepage}: automation table must list every current definition with both guides')
    return problems


def main():
    try:
        result = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True)
        tracked = set(result.stdout.decode("utf-8").split("\0"))
        ignored = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", PREFERENCES], cwd=ROOT, check=False
        )
        if ignored.returncode not in (0, 1):
            return 2
        problems = (check_index(ROOT) + check_automations_index(ROOT) + check_distribution(ROOT, tracked)
                    + check_mirror_distribution(ROOT, tracked) + check_canonical_packages(ROOT, tracked))
        if ignored.returncode != 0:
            problems.append(f"Local preferences must be ignored: {PREFERENCES}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Repository check could not run: {exc}", file=sys.stderr)
        return 2

    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    print("Repository self-check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
