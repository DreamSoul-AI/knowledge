"""Load verified team data using an existing GitHub login. Check the signed release before resolving configuration."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SOURCE = "repos/DreamSoul-AI/design/contents/figma/aios-ux-draft.team.json?ref=main"
EXPECTED = "d4f0c6e172c14fb2b33ed40e78a44f47029dbd540ccfcb99046dc3a32e5ccef7"


def path():
    return Path.home() / ".config" / "aios-ux-draft" / ("team-" + EXPECTED[:16] + ".json")


def verified(raw):
    data = json.loads(raw)
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(canonical).hexdigest() != EXPECTED:
        raise ValueError("团队配置与本版不一致，请核对正式版本。")
    return data


def load_team():
    target = path()
    if target.is_symlink():
        raise ValueError("请核查配置路径")
    if target.exists():
        return verified(target.read_bytes())
    return None


def install(raw):
    data = verified(raw)
    target = path()
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError("请核查配置路径")
    if target.exists() and load_team() == data:
        return data
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
        tmp.write(json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"))
    try:
        os.replace(tmp.name, target)
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    return load_team()


def resolve():
    current = load_team()
    if current:
        return current
    gh = shutil.which("gh")
    if gh:
        res = subprocess.run([gh, "api", "--hostname", "github.com", "-H",
                              "Accept: application/vnd.github.raw+json", SOURCE],
                             capture_output=True, timeout=25)
        if res.returncode == 0:
            return install(res.stdout)
    raise ValueError("请通过 GitHub 连接器读取 " + SOURCE + "，用 --import - 导入。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import", dest="source", metavar="FILE")
    parser.add_argument('--config-only', action='store_true', help='After an explicit version check')
    args = parser.parse_args()
    if not args.source and not args.config_only:
        from update import startup
        result = startup()
        print(json.dumps(result, ensure_ascii=False), file=sys.stderr)
        if result['status'] == 'unverified':
            sys.exit(2)
        if result['status'] == 'updated':
            # Finish configuration with the just-verified code, never the old import.
            os.execv(sys.executable, [sys.executable, '-B', str(Path(__file__).resolve()), '--config-only'])
    try:
        if args.source:
            raw = sys.stdin.buffer.read() if args.source == "-" else Path(args.source).read_bytes()
            config = install(raw)
        else:
            config = resolve()
        print(json.dumps({k: v for k, v in config.items() if k != "review"}, ensure_ascii=False))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit("未就绪，未发送。%s" % exc)
