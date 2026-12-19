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
    root = Path(source) / 'skills'
    names = {p.name for p in root.iterdir() if p.is_dir() and (p / 'SKILL.md').is_file()}
    names.update(rules.get('paths', {}))
    for name in rules.get('paths', {}):
        path = package_path(source, name, rules)
        if not (path / 'SKILL.md').is_file():
            raise ValueError('Catalog skill path has no package: ' + name)
        if path != root / name and (root / name / 'SKILL.md').is_file():
            raise ValueError('Duplicate root and mapped skill identity: ' + name)
    return {name: path for name in sorted(names) if name not in excluded
            for path in [package_path(source, name, rules)] if (path / 'SKILL.md').is_file()}


def package_path(source, name, rules=None):
    """Resolve a stable skill ID against this source version's own mapping."""
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        raise ValueError('Invalid adopted skill identity: ' + repr(name))
    source = Path(source)
    if rules is None:
        try:
            rules = manifest(source)
        except FileNotFoundError:
            rules = {}
    value = rules.get('paths', {}).get(name, 'skills/' + name)
    if not isinstance(value, str) or not re.fullmatch(r'skills/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*' + re.escape(name), value):
        raise ValueError('Invalid catalog skill path: ' + repr(value))
    candidate = source / value
    if not candidate.resolve().is_relative_to((source / 'skills').resolve()):
        raise ValueError('Catalog skill path escapes source')
    return candidate


def canonical(name, source, rules):
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
        raise ValueError('Invalid adopted skill identity: ' + repr(name))
    if (package_path(source, name, rules) / 'SKILL.md').is_file():
        return name
    return rules['renames'].get(name, name)
