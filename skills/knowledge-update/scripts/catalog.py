"""Primary source catalog and published rename identities; no network or writes."""
import json
import re
from pathlib import Path


def manifest(source):
    path = Path(source) / 'skills/knowledge-update/references/skill-catalog.json'
    value = json.loads(path.read_text(encoding='utf-8'))
    for name in [*value['compatibility_entries'], *value['renames'], *value['renames'].values()]:
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
            raise ValueError('Invalid catalog skill identity: ' + name)
    return value


def primary_catalog(source, rules=None):
    rules = rules if rules is not None else manifest(source)
    # A still-published old entry is deliberately maintained, not a retirement.
    excluded = set(rules['compatibility_entries']) | set(rules['renames'])
    return {p.name: p for p in sorted((Path(source) / 'skills').iterdir())
            if p.is_dir() and (p / 'SKILL.md').is_file() and p.name not in excluded}


def canonical(name, source, rules):
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        raise ValueError('Invalid adopted skill identity: ' + repr(name))
    if (Path(source) / 'skills' / name / 'SKILL.md').is_file():
        return name
    return rules['renames'].get(name, name)
