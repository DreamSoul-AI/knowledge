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
    for old, path in value.get('historical_paths', {}).items():
        if old not in value['renames'] or not re.fullmatch(r'skills/(?:[a-z0-9]+(?:-[a-z0-9]+)*/)*' + re.escape(old), path):
            raise ValueError('Invalid historical skill path')
    for item in value.get('bundled_migrations', []):
        if (set(item) != {'parent', 'path', 'legacy', 'skill'}
                or item['path'] != item['legacy']
                or value['renames'].get(item['legacy']) != item['skill']
                or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', item['parent'])):
            raise ValueError('Invalid bundled migration')
    installation_order(value.get('skill_dependencies', {}), value)
    return value


def installation_order(names, rules):
    """Expand required packages, with dependencies before their callers."""
    dependencies = rules.get('skill_dependencies', {})
    done, pending, ordered = set(), set(), []
    def visit(name):
        if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', name):
            raise ValueError('Invalid dependency identity')
        if name in pending: raise ValueError('Skill dependency cycle')
        if name in done: return
        pending.add(name)
        for child in dependencies.get(name, []): visit(child)
        pending.remove(name); done.add(name); ordered.append(name)
    for name in sorted(names): visit(name)
    return ordered


def previous_package(source, name, current_rules):
    """Resolve using the old source's map, then its declared historical bundle."""
    path = package_path(source, name)
    if (path / 'SKILL.md').is_file(): return path
    historical = current_rules.get('historical_paths', {}).get(name)
    if historical:
        candidate = Path(source) / historical
        if not candidate.resolve().is_relative_to((Path(source) / 'skills').resolve()):
            raise ValueError('Historical path escapes source')
        return candidate
    return path


def primary_catalog(source, rules=None):
    rules = rules if rules is not None else manifest(source)
    # A still-published old entry is deliberately maintained, not a retirement.
    excluded = set(rules['compatibility_entries']) | set(rules['renames'])
    root = Path(source) / 'skills'
    names = {p.name for p in root.iterdir() if p.is_dir() and (p / 'SKILL.md').is_file()}
    names.update(rules.get('paths', {}))
    mirrors = rules.get('legacy_mirrors', [])
    if (not isinstance(mirrors, list) or any(not isinstance(name, str) for name in mirrors)
            or len(mirrors) != len(set(mirrors)) or not set(mirrors) <= set(rules.get('paths', {}))):
        raise ValueError('Invalid legacy mirrors')
    for name in rules.get('paths', {}):
        path = package_path(source, name, rules)
        if not (path / 'SKILL.md').is_file():
            raise ValueError('Catalog skill path has no package: ' + name)
        if path != root / name and (root / name / 'SKILL.md').is_file():
            if name not in mirrors:
                raise ValueError('Duplicate root and mapped skill identity: ' + name)
            def files(directory):
                return {p.relative_to(directory).as_posix(): p.read_bytes()
                        for p in directory.rglob('*') if p.is_file()
                        and '__pycache__' not in p.relative_to(directory).parts
                        and p.suffix != '.pyc'}
            if files(root / name) != files(path):
                raise ValueError('Legacy mirror differs from mapped skill: ' + name)
        elif name in mirrors:
            raise ValueError('Legacy mirror missing: ' + name)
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
