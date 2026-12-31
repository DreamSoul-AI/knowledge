"""Prepare a named Figma checkpoint, retain its real receipt, and archive a confirmed delivery."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

from autoplay import confirm_canvas, check_delivery, require
from team_config import load_team

BRANCH = "design/yanan"
REPO = "https://github.com/DreamSoul-AI/aios"
BASE = "AIOS/01-UX功能设计"
MODULES = json.loads(Path(__file__).with_name("modules.json").read_text(encoding="utf8"))


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=2)+"\n").encode()


def fingerprint(d):
    w = d["wiring"]
    return hashlib.sha256(encode([w["file"], w["feature"], w["version"], w["original"],
                                  w["digest"], d["frame"]])).hexdigest()


def history_url(url, key, version):
    u = urlsplit(url)
    require(u.scheme == "https" and u.netloc in ("www.figma.com", "figma.com")
            and re.fullmatch(r"/(?:design|file)/"+re.escape(key)+r"(?:/[^/]*)?/?", u.path)
            and parse_qs(u.query, keep_blank_values=True).get("version-id")==[version]
            and not re.search(r"[\s\\()<>]",url), "需要本文件对应版本的历史链接，不能用实时链接")
    result = "https://www.figma.com"+u.path+"?version-id="+version
    nodes = parse_qs(u.query).get("node-id",[])
    if len(nodes)==1 and re.fullmatch(r"\d+[-:]\d+",nodes[0]):
        result += "&node-id="+nodes[0].replace(":","-")
    return result


def feature_dir(code):
    require(re.fullmatch(r"[A-Z][0-9]{2}(?:-[0-9]{2})?",code) and code[0] in MODULES, "请核对功能编号和模块")
    parts=code.split("-")
    return "/".join([BASE,MODULES[code[0]]]+["-".join(parts[:i+1]) for i in range(len(parts))])


def write_state(path, state, new=False):
    if new:
        with path.open("xb") as f:
            f.write(encode(state))
    else:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
            f.write(encode(state))
        os.replace(f.name, path)


def state_path(directory, d):
    return directory/(".history-"+fingerprint(d)+".json")


def checkpoint_link(state):
    require(re.fullmatch(r"[0-9]+", state.get("versionId", "")), "缺少 Figma 命名版本回执")
    require(not state.get("historyConflict"), "历史链接与回执冲突，请重新核实链接")
    if "history" not in state:
        return None
    return history_url(state["history"], state["file"], state["versionId"])


def archived(d, directory):
    path=state_path(directory,d)
    require(path.is_file(),"先保存本次 Figma 历史版本并完成归档")
    state=json.loads(path.read_bytes())
    require(state["file"]==d["workspaceFileKey"] and state["draft"]==fingerprint(d) and state["code"]==d["code"]
            and state["version"]==d["version"] and state.get("branch")==BRANCH
            and state.get("path")==feature_dir(d["code"])+"/"+d["version"]
            and re.fullmatch("[a-f0-9]{40}",state.get("commit",""))
            and state.get("history")==checkpoint_link(state),
            "同版归档未核实，禁止发评论")
    return state


def plan(d, author):
    check_delivery(d)
    w=d["wiring"]
    require(author=="unlinked" or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}",author),"核对 GitHub 制稿账号")
    require(re.fullmatch(r"V[0-9]+(?:\.[0-9]+)*",w["version"]), "版本请用 V1、V2 等格式")
    code=d.get("code","")
    where=feature_dir(code)+"/"+w["version"] if code and author!="unlinked" else None
    title=" · ".join([w["feature"],w["version"],author,"已确认",fingerprint(d)[:10]])
    require(len(title)<=255 and not re.search(r"[\r\n]",title),"核对标题")
    token=hashlib.sha256(encode([d,author,BRANCH,where])).hexdigest()[:20]
    return dict(preview=token,title=title,path=where,branch=BRANCH if code and author!="unlinked" else None,
                action="预览，未写入",author=author)


def prepare(d, directory, author, confirmed, current):
    info=plan(d,author)
    require(confirmed==info["preview"] and current==d["wiring"]["original"],"预览或原稿已变，请重新确认")
    team=load_team()
    require(team and team["figma"]["workspaceFileKey"]==d["workspaceFileKey"] and
            "DreamSoul-AI/aios" in team.get("repository",""),"请核对团队归档配置")
    path=state_path(directory,d)
    if path.exists():
        old=json.loads(path.read_bytes())
        require(old["draft"]==fingerprint(d) and old["author"]==author,"确认记录不匹配")
        return dict(action="已归档" if old.get("commit") else "核对原回执，禁止重复保存",state=old)
    state=dict(draft=fingerprint(d),title=info["title"],author=author,code=d.get("code",""),
               version=d["version"],file=d["workspaceFileKey"],preview=confirmed)
    write_state(path,state,new=True)
    return dict(action="save_file_version",fileKey=state["file"],title=info["title"],
                description="已确认原稿 "+d["frame"].split("&")[0]+" · 只取所需功能，请勿整份回滚")


def record(d,directory,author,token,key,version_id,url=None):
    path=state_path(directory,d)
    state=json.loads(path.read_bytes())
    require(token==state["preview"]==plan(d,author)["preview"] and state["draft"]==fingerprint(d)
            and key==state["file"]==d["workspaceFileKey"] and re.fullmatch(r"[0-9]+",version_id)
            and state.get("versionId",version_id)==version_id, "保存回执与确认稿不符")
    state["versionId"]=version_id
    write_state(path,state)
    if url is not None:
        try:
            history=history_url(url,key,version_id)
            require(state.get("history",history)==history,"已有其他历史链接")
        except ValueError:
            state["historyConflict"]=True
            write_state(path,state)
            raise
        state.pop("historyConflict",None)
        state["history"]=history
        write_state(path,state)
    return state


def git(cwd,*args,data=None,timeout=120):
    env=dict(os.environ,GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0")
    for key in ("GIT_DIR","GIT_INDEX_FILE","GIT_WORK_TREE","GIT_COMMON_DIR","GIT_OBJECT_DIRECTORY"):
        env.pop(key,None)
    result=subprocess.run(["git",*args],cwd=cwd,input=data,capture_output=True,env=env,timeout=timeout)
    if result.returncode:
        raise ValueError("Git "+args[0]+" 未完成，请核对网络、分支或权限，保留回执后续传")
    return result.stdout


def bundle(d,state):
    url=checkpoint_link(state)
    label="[确认时版本]("+url+")" if url else "已存版，未取得可验证的历史链接"
    base=feature_dir(state["code"])+"/"+state["version"]
    node=d["wiring"]["steps"][0]["source"]
    live="https://www.figma.com/design/"+state["file"]+"/AIOS?node-id="+node.replace(":","-")
    meta={k:state[k] for k in ("code","version","versionId","author","title","draft")}
    meta.update(history=url,live=live,node=node,sha256=d["wiring"]["digest"])
    readme=("# "+state["code"]+" · "+state["version"]+"\n\n制稿账号 "+state["author"]+
            "\n\n"+label+" · [实时原稿]("+live+") · [下载离线播放](./replay.html?raw=true)\n\n"+
            "Figma 版本 ID "+state["versionId"]+"，原稿节点 "+node+"。仅复制本功能，勿恢复整个工作区。\n")
    raw=Path(d["autoplay"]).read_bytes()
    require(hashlib.sha256(raw).hexdigest()==meta["sha256"] and len(raw)<100*1024**2,"请检查离线文件或压缩画面")
    return {base+"/version.json":encode(meta),base+"/README.md":readme.encode(),base+"/replay.html":raw}


def ux_target(files):
    require(bool(files), "归档内容不能为空")
    root=next(iter(files)).rsplit("/",1)[0]
    require(set(files)=={root+"/"+f for f in ("version.json","README.md","replay.html")},
            "只允许同一 UX 版本的三份交付文件")
    meta=json.loads(files[root+"/version.json"])
    require(re.fullmatch(r"V[0-9]+(?:\.[0-9]+)*",meta["version"]) and
            root==feature_dir(meta["code"])+"/"+meta["version"],
            "只允许写入对应编号的 UX 功能设计目录")
    return root


def sync(directory, files, author, label, remote=None):
    root=ux_target(files)
    # Empty temporary Git index, no checkout or modifications to the developer's branch.
    remote=remote or REPO+".git"
    def run(*args,**kw):
        return git(directory,*args,**kw)
    run("init","-q")
    run("remote","add","origin",remote)
    run("config","remote.origin.promisor","true")
    run("config","remote.origin.partialclonefilter","blob:none")
    def fetch():
        run("fetch","--quiet","--depth=1","--filter=blob:none","origin","refs/heads/"+BRANCH)
        return run("rev-parse","FETCH_HEAD").decode().strip()
    base=fetch()
    require(json.loads(run("show",base+":"+BASE+"/modules.json"))==MODULES,"归档目录配置已变")
    def verify(commit):
        for path,data in files.items():
            require(run("show",commit+":"+path)==data,"编号和版本已被其他稿件占用，禁止覆盖")
    if run("ls-tree",base,"--",root):
        verify(base)
        return base
    run("read-tree",base)
    for path,data in files.items():
        blob=run("hash-object","-w","--stdin",data=data).decode().strip()
        run("update-index","--add","--cacheinfo","100644",blob,path)
    tree=run("write-tree").decode().strip()
    commit=run("-c","user.name="+author,"-c","user.email="+author+"@users.noreply.github.com",
               "commit-tree",tree,"-p",base,"-m","UX 功能设计 "+label).decode().strip()
    run("push","origin",commit+":refs/heads/"+BRANCH)
    verify(fetch())
    return commit


def publish(d,directory,author,confirmed,current):
    info=plan(d,author)
    path=state_path(directory,d)
    state=json.loads(path.read_bytes())
    require(info["path"] and confirmed==info["preview"]==state["preview"] and
            state["draft"]==fingerprint(d) and current==d["wiring"]["original"] and
            state.get("versionId") and state["author"]==author,"缺已确认的归档信息、版本回执或本轮复核")
    require(state["file"]==d["workspaceFileKey"] and state["code"]==d["code"]
            and state["version"]==d["version"] and state["title"]==info["title"], "归档状态不一致")
    if not state.get("commit"):
        files=bundle(d,state)
        with tempfile.TemporaryDirectory() as cwd:
            commit=sync(cwd,files,author,state["title"])
        state.update(commit=commit,branch=BRANCH,path=info["path"])
        write_state(path,state)
    return archived(d,directory)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("request",type=Path)
    p.add_argument("--author",required=True)
    p.add_argument("--confirmed")
    p.add_argument("--current")
    p.add_argument("--canvas",type=Path)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--saved",nargs=2,metavar=("FILE_KEY","VERSION_ID"))
    mode.add_argument("--publish",action="store_true")
    p.add_argument("--url")
    a=p.parse_args()
    try:
        d=json.loads(a.request.read_bytes())
        if (a.confirmed or a.publish) and not a.saved:
            confirm_canvas(d,a.canvas)
        args=(d,a.request.resolve().parent,a.author,a.confirmed)
        if a.saved:
            result=record(*args,*a.saved,a.url)
        elif a.publish:
            result=publish(*args,a.current)
        elif a.confirmed:
            result=prepare(*args,a.current)
        else:
            result=plan(d,a.author)
        print(json.dumps(result,ensure_ascii=False))
    except (KeyError,ValueError,TypeError,OSError,subprocess.SubprocessError) as e:
        sys.exit("归档未完成。"+str(e))
