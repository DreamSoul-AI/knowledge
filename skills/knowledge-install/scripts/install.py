"""First adoption: public skills plus optional authorized Workspace templates."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent


def fingerprint(root):
    result = {}
    for parent, dirs, names in os.walk(root, followlinks=False):
        for name in dirs + names:
            path = Path(parent) / name
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400:
                raise ValueError('Source or target contains a link/reparse point: ' + str(path))
            if path.is_file():
                result[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def save(path, value):
    raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
    if not path.exists() or path.read_bytes() != raw:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


def request(url):
    # Public Knowledge does not depend on a GitHub CLI login or private token.
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'knowledge-install'}), timeout=90) as r:
        data = r.read(64 * 1024 * 1024 + 1)
    if len(data) > 64 * 1024 * 1024:
        raise ValueError('Source exceeds download limit')
    return data


def fixed_ref(repository, ref, private=False):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repository):
        raise ValueError('Expected owner/repository')
    if re.fullmatch(r'[0-9a-f]{40}', ref):
        return ref
    endpoint = f'repos/{repository}/commits/{urllib.parse.quote(ref, safe="")}'
    if private and shutil.which('gh'):
        p = subprocess.run(['gh', 'api', endpoint, '--jq', '.sha'], capture_output=True, timeout=90)
        if p.returncode:
            raise ValueError('Workspace source unavailable with existing gh identity; check repository, login and read permission')
        commit = p.stdout.decode().strip()
    else:
        commit = json.loads(request('https://api.github.com/' + endpoint))['sha']
    if not re.fullmatch(r'[0-9a-f]{40}', commit):
        raise ValueError('Source did not resolve to a fixed commit')
    return commit


def fetch(repository, commit, destination, private=False):
    receipt = destination.with_suffix('.json')
    if destination.exists():
        previous = json.loads(receipt.read_text('utf-8'))
        if previous['repository'] != repository or previous['commit'] != commit or fingerprint(destination) != previous['files']:
            raise ValueError('Cached source differs; use a new work directory')
        return destination
    if private and shutil.which('gh'):
        p = subprocess.run(['gh', 'api', f'repos/{repository}/zipball/{commit}'], capture_output=True, timeout=120)
        if p.returncode:
            raise ValueError('Workspace archive unavailable with existing gh identity; public skills can still be installed')
        raw = p.stdout
    else:
        raw = request(f'https://codeload.github.com/{repository}/zip/{commit}')
    if len(raw) > 64 * 1024 * 1024:
        raise ValueError('Source exceeds download limit')
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = archive.infolist()
        roots = {PurePosixPath(x.filename).parts[0] for x in members}
        owner, name = repository.split('/')
        if len(roots) != 1 or not roots.issubset({f'{name}-{commit}', f'{owner}-{name}-{commit}', f'{owner}-{name}-{commit[:7]}'}):
            raise ValueError('Unexpected archive root')
        if sum(x.file_size for x in members) > 256 * 1024 * 1024:
            raise ValueError('Expanded source exceeds preparation limit')
        for item in members:
            path = PurePosixPath(item.filename)
            if path.is_absolute() or '..' in path.parts or '\\' in item.filename or ':' in item.filename or stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError('Unsafe source archive entry')
        with tempfile.TemporaryDirectory(prefix='source-', dir=destination.parent) as temp:
            stage = Path(temp) / 'tree'
            stage.mkdir()
            for item in members:
                parts = PurePosixPath(item.filename).parts[1:]
                if item.is_dir() or not parts:
                    continue
                path = stage.joinpath(*parts)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(archive.read(item))
            save(receipt, {'repository': repository, 'commit': commit,
                           'archive_sha256': hashlib.sha256(raw).hexdigest(), 'files': fingerprint(stage)})
            stage.rename(destination)
    return destination


def workspace_incoming(source, target_type, stage, current, base):
    # Same template mapping as Workspace #124; actual private contents are fetched at runtime.
    template = source / 'templates' / ('general-workspace' if target_type == 'general' else 'software-engineering')
    files = {'AGENTS.md': source / ('AGENTS.md' if target_type == 'general' else 'templates/software-engineering/AGENTS.template.md'),
             'REPO.md': template / 'REPO.template.md', 'USER.template.md': source / 'USER.template.md',
             'USER.example.md': source / 'USER.example.md'}
    if target_type == 'general':
        files['.workspace/repo/资料入口.md'] = template / '资料入口.template.md'
        files['管理/公司方向.md'] = source / '管理/公司方向.md'
    for name, origin in files.items():
        dest = stage / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origin, dest)
    shutil.copytree(source / '资料', stage / '资料')
    existing = (current / '.gitignore').read_bytes() if (current / '.gitignore').is_file() else b''
    text = existing.decode('utf-8-sig')
    extra = [x for x in (source / 'templates/general-workspace/.gitignore.example').read_text('utf-8').splitlines()
             if x.strip() and x not in text.splitlines()]
    ending = '\r\n' if '\r\n' in text else '\n'
    addition = ('' if not existing or text.endswith('\n') else ending) + ''.join(x + ending for x in extra)
    (stage / '.gitignore').write_bytes(existing + addition.encode())
    if existing and not (base / '.gitignore').exists():
        (base / '.gitignore').write_bytes(existing)


def select_packages(source, catalog, requested, catalog_api=None):
    """Allow explicitly selected published compatibility packages, never all-by-default."""
    names = list(requested)
    if not names or len(set(names)) != len(names):
        raise ValueError('Select distinct skills from the pinned primary catalog')
    selected_catalog = dict(catalog)
    if catalog_api is not None and hasattr(catalog_api, 'installation_order'):
        rules = catalog_api.manifest(source)
        for name in names:
            if name not in selected_catalog and name in rules.get('renames', {}) and name in rules.get('paths', {}):
                path = catalog_api.package_path(source, name, rules)
                if (path / 'SKILL.md').is_file():
                    selected_catalog[name] = path
        names = catalog_api.installation_order(names, rules)
    if any(name not in selected_catalog for name in names):
        raise ValueError('Select distinct skills from the pinned primary catalog')
    return selected_catalog, names


def install(args):
    sys.dont_write_bytecode = True
    work, skills = Path(args.work_dir).resolve(), Path(args.skills_dir).resolve()
    workspace = Path(args.workspace).resolve() if args.workspace else None
    if not args.knowledge_only and workspace is None:
        raise ValueError('Provide --workspace, or explicitly choose --knowledge-only')
    for target in [skills] + ([workspace] if workspace else []):
        if work == target or work in target.parents or target in work.parents:
            raise ValueError('Work directory and installation targets must be separate')
    home = Path(os.environ.get('CODEX_HOME', str(Path.home() / '.codex')))
    installer = Path(args.installer).resolve() if args.installer else home / 'skills/.system/skill-installer/scripts/install-skill-from-github.py'
    if not installer.is_file() or not (installer.parent / 'github_utils.py').is_file():
        raise ValueError('Provide --installer pointing to the existing skill-installer script; see the bootstrap guide')
    work.mkdir(parents=True, exist_ok=True)
    profile = {'skills_dir': str(skills), 'workspace': str(workspace) if workspace else None,
               'target_type': args.target_type}
    profile_path = work / 'targets.json'
    if profile_path.exists() and json.loads(profile_path.read_text('utf-8')) != profile:
        raise ValueError('Work directory belongs to different targets/template type; use a new work directory')
    save(profile_path, profile)
    lock_path = work / 'sources.lock.json'
    pins = json.loads(lock_path.read_text('utf-8')) if lock_path.exists() else {}
    for name, repository, ref in [('knowledge', args.knowledge_repo, args.knowledge_ref)]:
        if name in pins and pins[name]['repository'] != repository:
            raise ValueError('Work directory belongs to a different source')
        if name not in pins:
            pins[name] = {'repository': repository, 'commit': fixed_ref(repository, ref)}
        if not re.fullmatch(r'[0-9a-f]{40}', pins[name]['commit']):
            raise ValueError('Invalid cached source commit')
    save(lock_path, pins)
    knowledge = fetch(args.knowledge_repo, pins['knowledge']['commit'], work / 'sources' / ('knowledge-' + pins['knowledge']['commit']))
    updater_path = knowledge / 'skills/knowledge-update/scripts/update_package.py'
    raw = updater_path.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    expected = json.loads((HERE.parent / 'references/sources.json').read_text('utf-8'))['updater_blob']
    if blob != expected:
        raise ValueError('Official updater changed; refresh knowledge-install before executing it')
    spec = importlib.util.spec_from_file_location('official_updater', updater_path)
    updater = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(updater)
    catalog_helper = knowledge / 'skills/knowledge-update/scripts/catalog.py'
    if catalog_helper.is_file():
        catalog_module = importlib.util.spec_from_file_location('official_catalog', catalog_helper)
        catalog_api = importlib.util.module_from_spec(catalog_module)
        catalog_module.loader.exec_module(catalog_api)
        catalog = catalog_api.primary_catalog(knowledge)
    else:
        # Older pinned releases predate the shared catalog; preserve their selection behavior.
        catalog = {p.name: p for p in (knowledge / 'skills').iterdir()
                   if p.is_dir() and (p / 'SKILL.md').is_file() and p.name != 'code-architecture-analysis'}
    names = sorted(catalog) if args.all_skills else args.skills or ['workspace-sync', 'knowledge-update']
    catalog, names = select_packages(knowledge, catalog, names, catalog_api if catalog_helper.is_file() else None)
    result = {'mode': 'apply' if args.apply else 'preview', 'versions': pins, 'catalog': sorted(catalog),
              'selected': names, 'excluded': sorted(set(catalog) - set(names)), 'knowledge': [],
              'workspace': {'status': 'not-selected'}, 'runtime_installed': False, 'scheduler_enabled': False,
              'follow_up': ['Tools are separate installations; use each selected tool guide.',
                            'Reuse or configure platform accounts and resource access separately.',
                            'Automation definitions do not register or enable schedules.',
                            'Verify host discovery/reload separately; later updates use workspace-sync and knowledge-update.']}
    fixed_url = f'https://github.com/{args.knowledge_repo}/tree/{pins["knowledge"]["commit"]}'
    result['tools'] = [{'id': p.name, 'status': 'not-installed', 'guide': fixed_url + '/tools/' + p.name}
                       for p in sorted((knowledge / 'tools').glob('*')) if p.is_dir() and (p / 'README.md').is_file()]
    result['automation_definitions'] = [{'id': p.name, 'status': 'not-enabled', 'guide': fixed_url + '/automations/' + p.name}
                                       for p in sorted((knowledge / 'automations').glob('scheduled-*')) if p.is_dir()]
    result['accounts'] = ['Workspace requires repository read access.',
                          'Selected platform capabilities need their own account and resource permissions; not initialized here.']
    # Workspace failure is isolated; never prevents the public skill layer from running.
    if not args.knowledge_only:
        try:
            old_pin = pins.get('workspace')
            if old_pin and old_pin['repository'] != args.workspace_repo:
                raise ValueError('Work directory belongs to a different Workspace source')
            if old_pin is None:
                pins['workspace'] = {'repository': args.workspace_repo,
                                     'commit': fixed_ref(args.workspace_repo, args.workspace_ref, True)}
                save(lock_path, pins)
            private = fetch(args.workspace_repo, pins['workspace']['commit'], work / 'sources' / ('workspace-' + pins['workspace']['commit']), True)
            with tempfile.TemporaryDirectory(prefix='template-', dir=work) as temp:
                stage, empty = Path(temp) / 'incoming', Path(temp) / 'empty'
                stage.mkdir(); empty.mkdir()
                base = work / 'workspace-base'
                base.mkdir(exist_ok=True)
                workspace_incoming(updater.io_path(private), args.target_type, updater.io_path(stage),
                                   updater.io_path(workspace), updater.io_path(base))
                current = workspace if workspace.exists() else empty
                preview = updater.update_package(current, stage, base, work_dir=work / 'workspace-backups')
                result['workspace'] = preview
                if args.apply and preview['status'] not in ('conflict', 'failed'):
                    workspace.mkdir(parents=True, exist_ok=True)
                    result['workspace'] = updater.update_package(workspace, stage, base, True, work / 'workspace-backups')
                    if result['workspace']['status'] in ('updated', 'unchanged'):
                        for p in stage.rglob('*'):
                            if p.is_file():
                                dest = base / p.relative_to(stage)
                                dest.parent.mkdir(parents=True, exist_ok=True)
                                if not dest.exists() or dest.read_bytes() != p.read_bytes():
                                    shutil.copy2(p, dest)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            result['workspace'] = {'status': 'unavailable', 'reason': str(error),
                                   'resume': 'Keep this work directory; verify the Workspace repository/read permission and repeat. Knowledge need not be reinstalled.'}
    missing = []
    for name in names:
        target = skills / name
        if target.exists():
            status = 'unchanged' if fingerprint(target) == fingerprint(catalog[name]) else 'existing-preserved'
        else:
            missing.append(name)
            status = 'to-install'
        result['knowledge'].append({'skill': name, 'status': status})
    if args.apply and missing:
        command = [sys.executable, '-B', str(installer), '--repo', args.knowledge_repo,
                   '--ref', pins['knowledge']['commit'], '--path',
                   *[catalog[x].relative_to(knowledge).as_posix() for x in missing], '--dest', str(skills)]
        env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONUTF8': '1', 'TEMP': str(work), 'TMP': str(work)}
        p = subprocess.run(command, capture_output=True, timeout=300, env=env)
        (work / 'installer.stdout').write_bytes(p.stdout)
        (work / 'installer.stderr').write_bytes(p.stderr)
        for item in result['knowledge']:
            if item['skill'] in missing:
                target = skills / item['skill']
                item['status'] = 'installed' if target.is_dir() and fingerprint(target) == fingerprint(catalog[item['skill']]) else 'failed'
        if p.returncode and not any(x['status'] == 'failed' for x in result['knowledge']):
            result['installer_warning'] = 'Installer returned nonzero; verified complete packages are retained; inspect installer.stderr'
    problem = result['workspace']['status'] in ('unavailable', 'failed', 'conflict') or any(x['status'] == 'failed' for x in result['knowledge'])
    result['status'] = ('partial' if problem else 'complete') if args.apply else ('preview-partial' if problem else 'preview-ready')
    save(work / 'result.json', result)
    if args.apply:
        adopted = [{'skill': x['skill'], 'status': 'adopted' if x['status'] in ('installed', 'unchanged') else x['status']}
                   for x in result['knowledge']]
        workspace_status = result['workspace']['status']
        selection = {'mode': 'all' if args.all_skills else 'selected', 'skills': names, 'exclusions': []}
        save(work / 'adoption.json', {'versions': pins, 'selection': selection, 'skills_dir': str(skills), 'workspace': str(workspace) if workspace else None,
                                     'target_type': args.target_type, 'knowledge': adopted,
                                     'workspace_status': 'adopted' if workspace_status in ('updated', 'unchanged') else workspace_status})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills-dir', required=True)
    parser.add_argument('--work-dir', required=True)
    parser.add_argument('--workspace')
    parser.add_argument('--knowledge-only', action='store_true')
    parser.add_argument('--target-type', choices=['general', 'engineering'], default='general')
    parser.add_argument('--installer', help='Existing install-skill-from-github.py; not another installer implementation')
    parser.add_argument('--knowledge-repo', default='DreamSoul-AI/knowledge')
    parser.add_argument('--knowledge-ref', default='main')
    parser.add_argument('--workspace-repo', default='DreamSoul-AI/workspace')
    parser.add_argument('--workspace-ref', default='main')
    selected = parser.add_mutually_exclusive_group()
    selected.add_argument('--all-skills', action='store_true')
    selected.add_argument('--skills', nargs='+')
    parser.add_argument('--apply', action='store_true')
    try:
        result = install(parser.parse_args())
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2 if result['status'] in ('partial', 'preview-partial') else 0
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(json.dumps({'status': 'failed', 'error': str(error)}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
