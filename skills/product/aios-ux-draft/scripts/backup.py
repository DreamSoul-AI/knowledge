"""Owner-initiated AIOS Workspace snapshot. Never called by review or normal UX archival."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote
from zipfile import ZipFile, BadZipFile

from archive import BASE, BRANCH, REPO, git
from team_config import load_team

TARGET = BASE + "/源文件/AIOS Workspace.fig"
OWNER = Path.home()/".config"/"aios-ux-draft"/"backup-owner.json"


def validate(ok, message):
    if not ok:
        raise ValueError(message)


def authorize(login, file_key, private):
    validate(private and OWNER.is_file() and not OWNER.is_symlink(), "仅负责人在已核实的私有仓库备份")
    owner = json.loads(OWNER.read_bytes())
    team = load_team()
    validate(re.fullmatch(r"[a-zA-Z0-9-]{1,39}",login) and login == owner["login"]
             and team and file_key == team["figma"]["workspaceFileKey"]
             and "DreamSoul-AI/aios" in team["repository"], "负责人或 AIOS Workspace 不匹配")


def inspect(path):
    validate(path.suffix.lower()==".fig" and path.is_file() and not path.is_symlink()
             and 0 < path.stat().st_size < 100*1024**2, "需完整的本地 .fig，普通 Git 备份须小于 100 MiB")
    data = path.read_bytes()
    with ZipFile(io.BytesIO(data)) as z:
        validate(sum(i.file_size for i in z.infolist()) < 1024**3 and
                 z.namelist().count("meta.json")==z.namelist().count("canvas.fig")==1
                 and z.getinfo("meta.json").file_size < 1024**2, "无法核实副本结构，请保留原文件")
        meta = json.loads(z.read("meta.json"))
        with z.open("canvas.fig") as canvas:
            validate(meta.get("file_name")=="AIOS Workspace" and meta.get("exported_at")
                     and canvas.read(8)==b"fig-kiwi" and z.testzip() is None,
                     "文件名不符、格式变化或副本损坏，请重新核对导出")
    return data, dict(path=TARGET, branch=BRANCH, bytes=len(data), exported=meta["exported_at"],
                      sha256=hashlib.sha256(data).hexdigest())


def checkout(tmp, remote):
    git(tmp, "init","-q")
    git(tmp, "remote","add","origin",remote)
    git(tmp, "config","remote.origin.promisor","true")
    git(tmp, "fetch","--quiet","--depth=1","--filter=blob:none","origin","refs/heads/"+BRANCH)
    return git(tmp,"rev-parse","FETCH_HEAD").decode().strip()


def store(data, author, label, remote):
    with tempfile.TemporaryDirectory() as tmp:
        base = checkout(tmp,remote)
        validate(git(tmp,"ls-tree",base,"--",BASE+"/modules.json"), "缺少 UX 归档根目录")
        oid = git(tmp,"hash-object","-w","--stdin",data=data).decode().strip()
        entry = git(tmp,"ls-tree",base,"--",TARGET)
        validate(not entry or entry.startswith(b"100644 blob "), "目标不是普通文件")
        unchanged = bool(entry and entry.split()[2].decode()==oid)
        commit = base
        if not unchanged:
            git(tmp,"read-tree",base)
            git(tmp,"update-index","--add","--cacheinfo","100644",oid,TARGET)
            tree = git(tmp,"write-tree","--missing-ok").decode().strip()
            validate(git(tmp,"diff-tree","--no-renames","--name-only","-z","-r",base,tree)
                     ==TARGET.encode()+b"\x00", "检测到备份范围以外的文件")
            commit = git(tmp,"-c","user.name="+author,"-c","user.email="+author+"@users.noreply.github.com",
                         "commit-tree",tree,"-p",base,"-m","AIOS Workspace · "+label).decode().strip()
            git(tmp,"push","origin",commit+":refs/heads/"+BRANCH)
    with tempfile.TemporaryDirectory() as probe:
        head=checkout(probe,remote)
        validate(git(probe,"show",head+":"+TARGET)==data, "远端回读不同，请检查并发备份，禁止强推")
    return dict(status="unchanged" if unchanged else "verified", commit=commit,
                link=REPO+"/blob/"+commit+"/"+quote(TARGET))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--login",required=True)
    p.add_argument("--file-key",required=True)
    p.add_argument("--private",action="store_true")
    p.add_argument("--label",default="阶段备份")
    p.add_argument("--publish-sha256",help="Only for an explicitly requested upload of this export")
    a=p.parse_args()
    authorize(a.login,a.file_key,a.private)
    data, result=inspect(a.file)
    result["status"]="local"
    if a.publish_sha256 is not None:
        validate(a.publish_sha256==result["sha256"] and re.fullmatch(r"[^\x00-\x1f]{1,90}",a.label),
                 "本地副本已变化或摘要无效")
        result.update(store(data,a.login,a.label,REPO+".git"))
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    try:
        main()
    except (KeyError,ValueError,TypeError,AttributeError,RuntimeError,BadZipFile,OSError,subprocess.SubprocessError) as exc:
        sys.exit("未核实远端备份，保留本地副本。"+str(exc))
