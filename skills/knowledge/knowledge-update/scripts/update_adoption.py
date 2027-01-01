"""Reconcile a pinned source with explicitly adopted skills and authorized layers.

Source acquisition uses knowledge-install; package merges use update_package.
Does not edit callers, schedulers, accounts or source repositories.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    sys.path.insert(0, str(path.parent))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


updater = load_module('adoption_package_updater', HERE / 'update_package.py')
catalogue = load_module('adoption_catalog', HERE / 'catalog.py')


def copy_tree(source, target, **kwargs):
    return shutil.copytree(updater.io_path(Path(source).resolve()),
                           updater.io_path(Path(target).resolve()), **kwargs)


def save_if_changed(path, value):
    path = updater.io_path(Path(path).resolve())
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    if not path.exists() or path.read_bytes() != raw:
        path.parent.mkdir(parents=True, exist_ok=True)
        original = updater.digest(path) if path.exists() else None
        pending = path.with_name(path.name + '.pending-' + uuid.uuid4().hex)
        try:
            pending.write_bytes(raw)
            updater.replace_staged(pending, path, original, hashlib.sha256(raw).hexdigest())
        finally:
            if pending.exists():
                pending.unlink()


def identity(package):
    text = (package / 'SKILL.md').read_text(encoding='utf-8-sig')
    match = re.search(r'^name:\s*[\"\']?([a-z0-9-]+)[\"\']?\s*$', text, re.M)
    if not match:
        raise ValueError('Missing skill name: ' + str(package))
    return match.group(1)


def authorized_paths(record):
    # First-install adoption.json remains a valid input. No all-mode inference.
    layers = record.get('layers')
    if layers is None:
        layers = [{'path': record['skills_dir'], 'writable': False, 'adopted': [
            item['skill'] for item in record.get('knowledge', [])
            if item.get('status') in (None, 'adopted')
        ]}]
    return layers


def selection_target(record, selection, roots):
    if selection.get('mode', 'adopted') == 'adopted':
        return None
    configured = selection.get('path') or record.get('skills_dir')
    if configured:
        target = Path(configured).resolve()
        if target not in roots:
            raise ValueError('Selection path must identify a declared installation layer')
        return target
    return roots[0] if len(roots) == 1 else None


def source_bytes_equal(left, right):
    """Allow only CRLF/LF conversion in UTF-8 text, retaining exact binary identity."""
    if left == right:
        return True
    try:
        if b'\x00' in left or b'\x00' in right:
            return False
        return left.decode('utf-8').replace('\r\n', '\n') == right.decode('utf-8').replace('\r\n', '\n')
    except UnicodeDecodeError:
        return False


def same_source_package(left, right):
    before, after = updater.inventory(left), updater.inventory(right)
    return before.keys() == after.keys() and all(
        before[name] == after[name] or source_bytes_equal(
            (left / name).read_bytes(), (right / name).read_bytes())
        for name in before)


def save_source_baseline(incoming, baseline):
    if not baseline.exists():
        baseline.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='baseline-', dir=baseline.parent) as temp:
            staged = Path(temp) / 'snapshot'
            copy_tree(incoming, staged)
            if updater.inventory(staged) != updater.inventory(incoming):
                raise ValueError('Staged baseline readback mismatch')
            if not baseline.exists():
                staged.rename(baseline)
    if not same_source_package(baseline, incoming):
        raise ValueError('Saved baseline changed')


def blob_batches(entries, max_count=512, max_bytes=4 * 1024 * 1024):
    """Bound Git output per process. A larger single file travels alone."""
    batch, total = [], 0
    for entry in entries:
        size = entry[2]
        if batch and (len(batch) >= max_count or total + size > max_bytes):
            yield batch
            batch, total = [], 0
        batch.append(entry)
        total += size
    if batch:
        yield batch


def framed_blobs(batch, output):
    """Use the pinned tree's exact headers and lengths, never line-split payloads."""
    offset = 0
    for name, oid, size in batch:
        header = oid + b' blob ' + str(size).encode('ascii') + b'\n'
        if not output.startswith(header, offset):
            raise ValueError('Missing or unexpected Git blob header: ' + name)
        start = offset + len(header)
        end = start + size
        if output[end:end + 1] != b'\n':
            raise ValueError('Invalid Git blob boundary: ' + name)
        yield name, output[start:end]
        offset = end + 1
    if offset != len(output):
        raise ValueError('Trailing Git batch data')


def verify_source(source, revision):
    """Accept a fixed Git tree or knowledge-install's verified download receipt."""
    source = Path(source).resolve()
    receipt = source.with_suffix('.json')
    if receipt.is_file():
        value = json.loads(receipt.read_text(encoding='utf-8'))
        if value.get('commit') != revision or value.get('files') != updater.inventory(source):
            raise ValueError('Source differs from knowledge-install download receipt')
        return
    head = subprocess.run(['git', '-C', str(source), 'rev-parse', 'HEAD'], capture_output=True, text=True)
    if head.returncode or head.stdout.strip() != revision:
        raise ValueError('Source must be the fixed Git checkout or verified knowledge-install cache')
    git = ['git', '-C', str(source)]
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1')
    tree = subprocess.check_output(
        [*git, 'ls-tree', '-r', '-l', '-z', revision, '--', 'skills'], env=env)
    entries = []
    for record in tree.split(b'\0'):
        if not record:
            continue
        meta, path = record.split(b'\t', 1)
        mode, kind, oid, length = meta.split()
        if mode not in (b'100644', b'100755') or kind != b'blob' or not length.isdigit():
            raise ValueError('Expected regular Git source file: ' + path.decode())
        entries.append((path.decode(), oid, int(length)))
    expected = {name for name, _, _ in entries}
    actual = {'skills/' + name for name in updater.inventory(updater.io_path(source / 'skills'))}
    if expected != actual or len(entries) != len(expected):
        raise ValueError('Source skills differ from fixed tree inventory')
    for batch in blob_batches(entries):
        output = subprocess.check_output(
            [*git, 'cat-file', '--batch'], env=env,
            input=b''.join(oid + b'\n' for _, oid, _ in batch))
        for name, raw in framed_blobs(batch, output):
            data = updater.io_path(source / name).read_bytes()
            if not source_bytes_equal(data, raw):
                raise ValueError('Source differs from fixed Git tree: ' + name)


def stage_package(installed, destination, baseline, bundles):
    """Copy a package and leave separately migrated children out of both sides."""
    children = {entry['path'] for entry in bundles if entry['parent'] == installed.name}
    def copy(source, target):
        source = updater.io_path(Path(source).resolve())
        copy_tree(source, target, ignore=lambda path, names: children if Path(path) == source else ())
    copy(installed, destination)
    if not children or not baseline:
        return baseline
    filtered = destination.with_name(destination.name + '-baseline')
    copy(baseline, filtered)
    return filtered


def reconcile(source, revision, record, state_dir, work_dir, apply=False, base_source=None, installer=None):
    if not re.fullmatch(r'[0-9a-f]{40}', revision):
        raise ValueError('Use a fixed full source commit')
    source = Path(source).resolve()
    base_source = Path(base_source).resolve() if base_source else None
    state_dir, work_dir = Path(state_dir).resolve(), Path(work_dir).resolve()
    rules = catalogue.manifest(source)
    install_module = None
    if installer:
        install_module = load_module('existing_skill_installer', Path(installer).resolve())
    primary = catalogue.primary_catalog(source, rules)
    layers = authorized_paths(record)
    roots = [Path(layer['path']).resolve() for layer in layers]
    io_roots = [updater.io_path(root) for root in roots]
    if len(set(io_roots)) != len(roots):
        raise ValueError('Duplicate layer path')
    for root in roots:
        io_root = updater.io_path(root)
        for other in [source, state_dir, work_dir] + ([base_source] if base_source else []):
            io_other = updater.io_path(other)
            if updater.within(io_root, io_other) or updater.within(io_other, io_root):
                raise ValueError('Source, state, work and installation roots must be separate')
        if any(updater.within(io_root, other) for other in io_roots if other != io_root):
            raise ValueError('Nested skill layers are ambiguous')
        if io_root.exists():
            updater.inventory(io_root)  # Refuse linked/reparse descendants before any write.
    io_state, io_work = updater.io_path(state_dir), updater.io_path(work_dir)
    if updater.within(io_work, io_state) or updater.within(io_state, io_work):
        raise ValueError('Work and durable state directories must be separate')
    state_dir, work_dir = io_state, io_work
    selection = record.get('selection') or {'mode': 'adopted'}
    mode = selection.get('mode', 'adopted')
    if mode not in ('all', 'selected', 'adopted'):
        raise ValueError('Unknown adoption selection mode')
    target_root = selection_target(record, selection, roots)
    exclusions = {catalogue.canonical(name, source, rules) for name in selection.get('exclusions', [])}
    selected = {catalogue.canonical(name, source, rules) for name in selection.get('skills', [])}
    receipt_path = state_dir / 'adoption-update.json'
    state = json.loads(receipt_path.read_text(encoding='utf-8')) if receipt_path.exists() else {'layers': {}}
    repository = record.get('repository') or record.get('versions', {}).get('knowledge', {}).get('repository')
    if not repository:
        raise ValueError('Adoption source repository is required')
    if state.get('repository', repository) != repository:
        raise ValueError('State belongs to another source repository')
    result = {'mode': 'update' if apply else 'check', 'revision': revision, 'selection': mode,
              'layers': [], 'source_repository': repository}
    if mode != 'adopted' and target_root is None:
        result['scope_status'] = 'missing-selection-path'
    if target_root is not None:
        result['selection_path'] = str(target_root)
    next_state = json.loads(json.dumps(state))
    next_state.update(repository=repository, selection=selection)
    for layer in layers:
        if set(layer.get('keep_legacy', [])) - rules['renames'].keys():
            raise ValueError('keep_legacy must name an official legacy identity')
        for name in layer.get('adopted', []):
            catalogue.canonical(name, source, rules)
    work_dir.mkdir(parents=True, exist_ok=True)
    for layer, logical_root in zip(layers, roots):
        key = str(logical_root)
        root = updater.io_path(logical_root)
        keep_legacy = set(layer.get('keep_legacy', []))
        layer_state = state['layers'].get(key, {})
        next_layer = dict(layer_state)
        known = {catalogue.canonical(name, source, rules)
                 for name in set(layer.get('adopted', [])) | layer_state.keys()}
        wanted = known
        if logical_root == target_root:
            if mode == 'all':
                compatibility = rules['compatibility_entries'] + list(rules['renames'])
                wanted = set(primary) | {name for name in known if name in compatibility}
            elif mode == 'selected':
                wanted = selected
        wanted = wanted - exclusions
        wanted = set(catalogue.installation_order(wanted, rules)) - exclusions
        bundled = []
        for entry in rules.get('bundled_migrations', []):
            # The on-disk parent may itself have been renamed.
            destination = catalogue.canonical(entry['parent'], source, rules)
            if (destination in wanted and entry['parent'] not in keep_legacy
                    and (root / entry['parent'] / entry['path'] / 'SKILL.md').is_file()):
                bundled.append(dict(entry, destination=destination))
        wanted.update(entry['skill'] for entry in bundled if entry['skill'] not in exclusions)
        # Only installed bundles impose ordering. A child folded into its own
        # parent is merged in the parent's staging area, with no self-edge.
        ordering = dict(rules.get('skill_dependencies', {}))
        for entry in bundled:
            parent, child = entry['destination'], entry['skill']
            if child != parent:
                ordering[parent] = [*ordering.get(parent, []), child]
        completed, bundle_proofs = {}, {}
        report = {'path': key, 'authorized_write': layer.get('writable') is True, 'items': []}
        result['layers'].append(report)
        for name in catalogue.installation_order(wanted, dict(rules, skill_dependencies=ordering)):
            if name not in wanted: continue
            item = {'skill': name}
            report['items'].append(item)
            completed[name] = item
            dependencies = rules.get('skill_dependencies', {}).get(name, [])
            if any(child not in completed or completed[child].get('status') not in
                   ('unchanged', 'changes', 'updated', 'installed') for child in dependencies):
                item.update(status='dependency-pending'); continue
            parent_bundles = [entry for entry in bundled if entry['destination'] == name]
            if any(entry['skill'] != name and entry['skill'] not in bundle_proofs for entry in parent_bundles):
                item.update(status='dependency-pending'); continue
            # Check separately promoted packages even when the new parent
            # does not yet exist. In-place folds are checked with old_packages.
            for entry in parent_bundles:
                if entry['skill'] == name:
                    continue
                proof = bundle_proofs[entry['skill']]
                child = root / entry['parent'] / entry['path']
                if (updater.inventory(child) != proof['old'] or
                        (apply and updater.inventory(root / entry['skill']) != proof['new'])):
                    item.update(status='conflict', reason='Bundled package changed before parent update')
                    break
            if item.get('status') == 'conflict':
                continue
            incoming = catalogue.package_path(source, name, rules)
            if not (incoming / 'SKILL.md').is_file():
                item.update(status='missing-source'); continue
            updater.inventory(incoming)
            if identity(incoming) != name:
                item.update(status='conflict', reason='Source directory/name mismatch'); continue
            # Only retired mappings are removed; published compatibility entries stay.
            old_names = [old for old, new in rules['renames'].items() if new == name
                         and not (catalogue.package_path(source, old, rules) / 'SKILL.md').is_file() and (root / old).exists()]
            bundled_names = [entry['parent'] + '/' + entry['path'] for entry in bundled if entry['skill'] == name]
            old_names += bundled_names
            target = root / name
            old_packages = [(root / old, updater.inventory(root / old)) for old in old_names]
            current_hash = updater.inventory(target) if target.exists() else None
            if target.exists() and identity(target) != name:
                item.update(status='conflict', reason='Installed directory/name mismatch'); continue
            item['retire'] = old_names
            item['reference_review'] = old_names[:]  # Caller references are not silently rewritten.
            held_names = sorted(keep_legacy.intersection(Path(old).name for old in old_names))
            if held_names:
                item.update(status='legacy-references-pending', retire=[], retained_legacy=held_names)
                continue
            # Current tracked baselines outrank an older source snapshot on rerun.
            saved_base = Path(str(layer_state.get(name, {}).get('baseline', 'missing')))
            if saved_base.is_absolute() or '..' in saved_base.parts:
                raise ValueError('Invalid saved baseline path')
            base = state_dir / 'baselines' / saved_base
            base = base if (base / 'SKILL.md').is_file() else None
            if base is None and base_source and (catalogue.previous_package(base_source, name, rules) / 'SKILL.md').is_file():
                base = catalogue.previous_package(base_source, name, rules)
            relative = Path(hashlib_key(key)) / name / revision
            baseline_dir = state_dir / 'baselines' / relative
            try:
                if baseline_dir.exists() and not same_source_package(baseline_dir, incoming):
                    raise ValueError('Saved baseline changed')
            except (OSError, ValueError) as error:
                item.update(status='conflict', reason=str(error), baseline=relative.as_posix())
                continue
            prepared = None
            with tempfile.TemporaryDirectory(prefix='adoption-', dir=work_dir) as temp:
                staging = Path(temp)
                if target.exists():
                    prepared = staging / name
                    base = stage_package(target, prepared, base, parent_bundles)
                    update = updater.update_package(prepared, incoming, base, True, staging / 'merge')
                    if update['status'] not in ('updated', 'unchanged'):
                        item.update(status=update['status'], detail=update); continue
                for old, original in old_packages:
                    old_base = None
                    # The receipt tracks installation roots. Nested packages share
                    # the parent's snapshot, even if a standalone copy also exists.
                    package, *nested = old.relative_to(root).parts
                    old_saved = layer_state.get(package, {}).get('baseline')
                    if old_saved:
                        path = Path(old_saved)
                        if path.is_absolute() or '..' in path.parts:
                            raise ValueError('Invalid saved legacy baseline path')
                        candidate_base = (state_dir / 'baselines' / path).joinpath(*nested)
                        if (candidate_base / 'SKILL.md').is_file(): old_base = candidate_base
                    if old_base is None and base_source and (catalogue.previous_package(base_source, old.name, rules) / 'SKILL.md').is_file():
                        old_base = catalogue.previous_package(base_source, old.name, rules)
                    if identity(old) != old.name:
                        item.update(status='conflict', reason='Legacy directory/name mismatch'); break
                    migrated = staging / ('migrated-' + old.relative_to(root).as_posix().replace('/', '__'))
                    old_base = stage_package(old, migrated, old_base, parent_bundles)
                    merge = updater.update_package(migrated, incoming, old_base, True, staging / 'merge')
                    if merge['status'] not in ('updated', 'unchanged') or identity(migrated) != name:
                        item.update(status='conflict', reason='Legacy customization needs resolution', detail=merge); break
                    if prepared is None:
                        prepared = staging / name; copy_tree(migrated, prepared)
                    else:
                        # Combine both layers of customization against the new source, never pick one whole side.
                        merge = updater.update_package(prepared, migrated, incoming, True, staging / 'merge')
                        if merge['status'] not in ('updated', 'unchanged'):
                            item.update(status='conflict', reason='Old/new customizations overlap', detail=merge); break
                if item.get('status') == 'conflict':
                    continue
                if prepared is None:
                    prepared = staging / name; copy_tree(incoming, prepared)
                full = updater.inventory(prepared)
                if not set(updater.inventory(incoming)).issubset(full) or identity(prepared) != name:
                    item.update(status='conflict', reason='Prepared package incomplete'); continue
                changes = current_hash != full or bool(old_names)
                item['status'] = 'changes' if changes else 'unchanged'
                if not apply:
                    for old, original in old_packages:
                        if old.relative_to(root).as_posix() in bundled_names:
                            bundle_proofs[name] = {'old': original, 'new': full}
                    continue
                if layer.get('writable') is not True:
                    if changes: item['status'] = 'needs-permission'
                    continue
                if changes and not target.exists() and install_module is None:
                    item.update(status='missing-installer'); continue
                # Re-read originals after staging. Ordinary failure leaves all legacy entries intact.
                if (updater.inventory(target) if target.exists() else None) != current_hash or any(updater.inventory(p) != h for p, h in old_packages):
                    item.update(status='conflict', reason='Concurrent installation change'); continue
                if changes:
                    backup = state_dir / 'backups' / uuid.uuid4().hex
                    item['backup'] = updater.display_path(backup)
                    try:
                        backup.mkdir(parents=True)
                        for old, _ in old_packages:
                            copy_tree(old, backup / old.relative_to(root).as_posix().replace('/', '__'))
                        if target.exists(): copy_tree(target, backup / name)
                    except OSError as error:
                        item.update(status='failed', reason=str(error), installation_written=False,
                                    installation_status='unchanged' if current_hash is not None else 'missing')
                        continue
                    if target.exists():
                        # Desired stage already includes preserved local content. Compare to a frozen current baseline.
                        frozen = staging / 'target-base'; copy_tree(target, frozen)
                        if updater.inventory(frozen) != current_hash or updater.inventory(target) != current_hash:
                            item.update(status='conflict', reason='Concurrent change before package write'); continue
                        write = updater.update_package(target, prepared, frozen, True, staging / 'write')
                        if write['status'] not in ('updated', 'unchanged'):
                            item.update(status=write['status'], detail=write); continue
                    else:
                        root.mkdir(parents=True, exist_ok=True)
                        temporary = root / ('.install-' + uuid.uuid4().hex)
                        try:
                            if install_module is None:
                                raise ValueError('Missing skill-installer for a new package; existing updates remain separate')
                            install_module._validate_skill(str(prepared), str(staging))
                            install_module._copy_skill(str(prepared), str(temporary))
                            if updater.inventory(temporary) != full: raise ValueError('Staged installation readback mismatch')
                            temporary.rename(target)
                        finally:
                            if temporary.exists(): shutil.rmtree(temporary)
                    if updater.inventory(target) != full:
                        raise ValueError('New package readback mismatch; legacy entries retained')
                    # Move to a non-discovery backup only after the entire new package is readable.
                    for old, h in old_packages:
                        # Nested originals were included in the verified parent
                        # write and backup. Only separate packages remain to retire.
                        if old.parent == target:
                            continue
                        if updater.inventory(old) != h:
                            item.update(status='conflict', reason='Legacy changed before retirement'); break
                    if item.get('status') == 'conflict': continue
                    for old, _ in old_packages:
                        if old.relative_to(root).as_posix() not in bundled_names:
                            shutil.move(str(old), str(backup / ('retired-' + old.name)))
                    item['status'] = 'updated' if current_hash is not None else 'installed'
                # Persist each completed item so partial failures resume from real baselines.
                try:
                    save_source_baseline(incoming, baseline_dir)
                    candidate_layer = dict(next_layer)
                    # Formatting retention is relative to the preserved baseline,
                    # not the line endings of whichever transport was used today.
                    candidate_layer[name] = {'revision': revision, 'baseline': relative.as_posix(),
                                            'retained_local': updater.inventory(target) != updater.inventory(baseline_dir)}
                    for old_name in list(candidate_layer):
                        if old_name != name and catalogue.canonical(old_name, source, rules) == name:
                            candidate_layer.pop(old_name)
                    candidate_state = json.loads(json.dumps(next_state))
                    candidate_state['layers'][key] = candidate_layer
                    save_if_changed(receipt_path, candidate_state)
                except (OSError, ValueError, RuntimeError) as error:
                    item.update(installation_status=item['status'], installation_written=changes,
                                status='failed', reason=str(error))
                    continue
                next_layer, next_state = candidate_layer, candidate_state
                for old, original in old_packages:
                    if old.relative_to(root).as_posix() in bundled_names:
                        bundle_proofs[name] = {'old': original, 'new': full}
                        item['bundled_cleanup'] = 'parent-update'
    incomplete = {'conflict', 'failed', 'needs-permission', 'missing-source', 'missing-installer', 'legacy-references-pending', 'dependency-pending'}
    has_incomplete_items = any(item['status'] in incomplete for layer in result['layers'] for item in layer['items'])
    result['status'] = 'partial' if 'scope_status' in result or has_incomplete_items else 'complete'
    return result


def hashlib_key(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()[:16]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, help='Prepared immutable source tree from knowledge-install fetch')
    parser.add_argument('--revision', required=True)
    parser.add_argument('--record', required=True)
    parser.add_argument('--base-source')
    parser.add_argument('--base-revision', help='Required with a prepared previous source tree')
    parser.add_argument('--state-dir', required=True)
    parser.add_argument('--work-dir', required=True)
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--installer', help='Existing skill-installer script for missing packages')
    parser.add_argument('--allow-layer', nargs='*', default=[], help='Authorized installation roots from this run; does not grant OS permission')
    args = parser.parse_args()
    try:
        verify_source(args.source, args.revision)
        if args.base_source:
            if not args.base_revision:
                raise ValueError('Provide the fixed --base-revision with --base-source')
            verify_source(args.base_source, args.base_revision)
        record = json.loads(Path(args.record).read_text(encoding='utf-8'))
        if args.allow_layer:
            layers = authorized_paths(record)
            allowed = {str(Path(p).resolve()) for p in args.allow_layer}
            known = {str(Path(layer['path']).resolve()) for layer in layers}
            if not allowed <= known:
                raise ValueError('--allow-layer must identify an already declared installation layer')
            record['layers'] = [dict(layer, writable=True) if str(Path(layer['path']).resolve()) in allowed else layer for layer in layers]
        result = reconcile(args.source, args.revision, record,
                           args.state_dir, args.work_dir, args.apply, args.base_source, args.installer)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result['status'] == 'partial' else 0
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps({'status': 'failed', 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
