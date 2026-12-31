"""Check only the team release. Never run code from an unverified download."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote
import zipfile

ROOT = Path(__file__).resolve().parents[1]
REPO = 'DreamSoul-AI/knowledge'
BRANCH = 'main'
PREFIX = 'skills/product/aios-ux-draft'
MANIFEST = 'scripts/release.json'
PUBLIC = 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFT78fUblyk4X7P0M2vG2zbjWsBLl5By9TrYEtGOKXJy'
LEGACY = {'f0f6bfeb75333f0768c1cad7dcda0b6bb24f916ea47a1a16a154e0954503964d': '3.7.2',
          'c5fcb5b6991eabe48442e82f993b7bf36376db4b9a62c4985b2cf44e750b4bab': '4.0.1'}
STATE = Path.home() / '.config' / 'aios-ux-draft'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(root):
    files = {}
    for p in root.rglob('*'):
        if p.is_symlink():
            raise ValueError('检测到符号链接，保留本地安装')
        name = p.relative_to(root).as_posix()
        if p.is_file() and name != MANIFEST and p.name != '.DS_Store' and not (
                p.parent.name == '__pycache__' and p.suffix == '.pyc'):
            files[name] = digest(p.read_bytes())
    return files


def run(*args, data=None, cwd=None):
    return subprocess.run(args, cwd=cwd, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True, timeout=35,
                          env=dict(os.environ, GIT_TERMINAL_PROMPT='0', GH_PROMPT_DISABLED='1')).stdout


def verified(raw):
    obj = json.loads(raw)
    sig = obj.pop('signature')
    payload = json.dumps(obj, sort_keys=True).encode()
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p/'allowed').write_text('release ' + PUBLIC + '\n', encoding='ascii')
        (p/'sig').write_bytes(sig.encode('ascii'))
        try:
            run('ssh-keygen', '-Y', 'verify', '-f', p/'allowed', '-I', 'release',
                '-n', 'aios-ux-draft', '-s', p/'sig', data=payload)
        except (OSError, subprocess.SubprocessError) as exc:
            raise ValueError('签名未通过，请核实发布包和 OpenSSH') from exc
    if obj['name'] != 'aios-ux-draft' or not re.fullmatch(r'\d+\.\d+\.\d+', obj['version']):
        raise ValueError('版本标识不符')
    files = obj['files']
    if not {'SKILL.md','agents/openai.yaml','scripts/update.py','scripts/team_config.py'} <= files.keys():
        raise ValueError('更新包缺文件')
    for name in files:
        if not re.fullmatch(r'SKILL\.md|(?:scripts|agents|references)/[A-Za-z0-9_][A-Za-z0-9_.-]*', name) or name == MANIFEST:
            raise ValueError('更新包路径异常')
    return obj


def local(root):
    files = inventory(root)
    if not (root/MANIFEST).exists():
        version = LEGACY.get(digest(json.dumps(files, sort_keys=True).encode()))
        if not version:
            raise ValueError('未识别的旧版或存在本地改动，请先比对')
        return {'version': version, 'files': files}
    obj = verified((root/MANIFEST).read_bytes())
    if files != obj['files']:
        raise ValueError('本地文件已修改，已保留，请先比对')
    return obj


def source(tmp, current):
    # Resolve a single immutable commit. Most runs only need one ls-remote.
    url = 'https://github.com/' + REPO + '.git'
    try:
        sha = run('git', 'ls-remote', '--exit-code', url, 'refs/heads/'+BRANCH, cwd=tmp).split()[0].decode()
    except (OSError, subprocess.SubprocessError, IndexError):
        try:
            sha = run('gh', 'api', '--hostname', 'github.com', 'repos/'+REPO+'/commits/'+quote(BRANCH, safe=''),
                      '--jq', '.sha', cwd=tmp).decode().strip()
        except (OSError, subprocess.SubprocessError) as exc:
            raise ConnectionError('无法访问 Knowledge 主分支，请用 GitHub 连接器核对发布清单') from exc
        def read(name):
            api = 'repos/'+REPO+'/contents/'+quote(PREFIX+'/'+name)+'?ref='+sha
            return run('gh','api','--hostname','github.com','-H','Accept: application/vnd.github.raw+json',api,cwd=tmp)
    else:
        def git(*args):
            return run('git', *args, cwd=tmp)
        def read(name):
            if not (tmp/'HEAD').exists():
                git('init', '--bare', '-q')
                git('remote','add','origin',url)
                git('config','remote.origin.promisor','true')
                git('fetch','--no-tags','--filter=blob:none','--depth=1','origin',sha)
            return git('show',sha+':'+PREFIX+'/'+name)
    if not re.fullmatch('[a-f0-9]{40}',sha):
        raise ValueError('无法固定发布提交')
    cache = STATE/'last-release'
    if cache.is_file() and not cache.is_symlink() and cache.read_text() == sha+' '+current:
        return None, None, sha
    return read(MANIFEST), read, sha


def apply(root, old, raw, read, new):
    parent = root.parent
    if root.name != 'aios-ux-draft' or root.is_symlink() or (root/'.git').exists():
        raise ValueError('只能更新本技能的独立安装目录')
    lock = parent/'.aios-ux-draft-updating'
    lock.mkdir(mode=0o700)
    try:
        with tempfile.TemporaryDirectory(dir=parent, prefix='.ux-new-') as tmp:
            stage = Path(tmp)
            for name, expected in new['files'].items():
                contents = (root/name).read_bytes() if old['files'].get(name) == expected else read(name)
                if digest(contents) != expected:
                    raise ValueError('下载文件不完整，保留原版')
                (stage/name).parent.mkdir(exist_ok=True)
                (stage/name).write_bytes(contents)
                if name.endswith('.py'):
                    compile(contents, name, 'exec')
            (stage/MANIFEST).write_bytes(raw)
            if local(stage) != new or local(root) != old:
                raise ValueError('安装内容变化，请重新检查')
            STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile(dir=STATE, suffix='.zip', delete=False) as f:
                with zipfile.ZipFile(f, 'w', zipfile.ZIP_DEFLATED) as z:
                    for item in root.rglob('*'):
                        if item.is_file():
                            z.write(item, 'aios-ux-draft/'+item.relative_to(root).as_posix())
            backup = STATE/('previous-'+digest(str(root).encode())[:12]+'.zip')
            os.replace(f.name, backup)
            previous = lock/'previous'
            os.replace(root, previous)
            try:
                os.replace(stage, root)
                if local(root) != new:
                    raise ValueError('升级后回读不一致')
            except BaseException:
                if root.exists():
                    os.replace(root, stage)
                os.replace(previous, root)
                raise
            shutil.rmtree(previous)
            return str(backup)
    finally:
        if not any(lock.iterdir()):
            lock.rmdir()


def check(root=ROOT, folder=None, check_only=False):
    old = local(root)
    before = old['version']
    with tempfile.TemporaryDirectory() as tmp:
        if folder:
            def read(name):
                return (folder/name).read_bytes()
            raw, sha = read(MANIFEST), None
        else:
            current = digest((root/MANIFEST).read_bytes()) if (root/MANIFEST).exists() else '-'
            raw, read, sha = source(Path(tmp), current)
        if raw is None:
            return dict(status='current', version=before)
        new = verified(raw)
        after = new['version']
        def number(v):
            return tuple(map(int,v.split('.')))
        if number(after) < number(before) or (before == after and old != new):
            raise ValueError('拒绝降级或同版本不同内容')
        result = dict(status='current', version=after)
        if before != after:
            if check_only:
                return dict(status='available', version=before, latest=after)
            backup = apply(root,old,raw,read,new)
            result = dict(status='updated', previous=before, version=after, backup=backup,
                          next='重新读取安装目录 SKILL.md，按新版继续本次任务')
        if sha:
            try:
                STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
                with tempfile.NamedTemporaryFile(dir=STATE, delete=False) as f:
                    f.write((sha+' '+digest(raw)).encode())
                os.replace(f.name, STATE/'last-release')
            except OSError:
                pass
        return result


def startup(**kwargs):
    try:
        return check(**kwargs)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError, AttributeError) as exc:
        reason = str(exc) if type(exc) in (ValueError,ConnectionError) else '请检查网络、权限或发布包完整性'
        return dict(status='unverified', reason=reason)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-only',action='store_true')
    parser.add_argument('--from-dir', type=Path, help='Signed release staged by the GitHub connector')
    parser.add_argument('--install', type=Path, help='Migrate an existing, recognized installation')
    args = parser.parse_args()
    dest = args.install.absolute() if args.install else ROOT
    result = startup(root=dest,folder=args.from_dir,check_only=args.check_only)
    print(json.dumps(result, ensure_ascii=False))
    sys.exit(1 if result['status']=='unverified' else 0)
