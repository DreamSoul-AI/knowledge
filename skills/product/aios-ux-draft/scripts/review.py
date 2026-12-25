"""Preview one Feishu Base handoff. Use --confirmed only after the author confirms."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from team_config import load_team


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def cli(*args):
    exe = shutil.which("lark-cli") or str(Path.home() / ".local/bin/lark-cli")
    p = subprocess.run([exe, *args, "--as", "user", "--format", "json"],
                       capture_output=True, text=True, timeout=45, check=False)
    require(p.returncode == 0, "请检查飞书登录、权限和 CLI 版本")
    result = json.loads(p.stdout)
    require(result.get("ok") is True and result.get("identity") == "user", "无法核实飞书用户")
    return result


def trusted_reviewer(d):
    team = load_team()
    if team is not None:
        require(d["featureTable"] == team["featureTable"] and
                d["workspaceFileKey"] == team["figma"]["workspaceFileKey"],
                "原表或工作区与团队配置不一致，已停止")
        binding = team["review"]
        return binding["reviewer"], binding["appId"], binding["reviewerOpenId"]
    require(hashlib.sha256(d["workspaceFileKey"].encode()).hexdigest() !=
            "e92b2f38871787d38ad658a0498fdf1842e1d9249fe04ab60debf799a6a38f8c",
            "请先加载团队配置，不能用旧绑定提审")
    # Maintainer-provisioned local binding. Never resolve a recipient from the task.
    path = Path.home() / ".config" / "aios-ux-draft" / "reviewer.json"
    require(path.is_file(), "缺少独立的接手人绑定，请联系项目负责人")
    cfg = json.loads(path.read_text(encoding="utf-8"))
    return cfg["reviewer"], cfg["appId"], cfg["reviewerOpenId"]


def verify_recipient(d):
    name, app_id, target = trusted_reviewer(d)
    require(name.strip() and re.fullmatch(r"cli_[a-zA-Z0-9]+", app_id)
            and re.fullmatch(r"ou_[a-zA-Z0-9]+", target), "接手人绑定不完整")
    directory = cli("contact", "+search-user", "--user-ids", target,
                    "--lang", "zh_cn", "--exclude-external-users")["data"]
    require(directory["has_more"] is False and len(directory["users"]) == 1,
            "接手人无法唯一核实，停止提审")
    person = directory["users"][0]
    require(person.get("open_id") == target and person.get("localized_name") == name
            and person.get("is_activated") is True and person.get("is_cross_tenant") is False,
            "固定接手人的姓名、账号或组织状态不匹配，停止提审")
    return name, app_id, target


def locate(d):
    url = urlsplit(d["featureTable"])
    q = parse_qs(url.query)
    require(url.scheme == "https" and (url.hostname or "").endswith((".feishu.cn", ".larksuite.com"))
            and re.fullmatch(r"/base/[A-Za-z0-9]+/?", url.path), "请使用原多维表格地址")
    base = url.path.strip("/").split("/")[-1]
    table, view = q["table"][0], q["view"][0]
    require(len(q["table"]) == len(q["view"]) == 1 and re.fullmatch(r"tbl\w+", table)
            and re.fullmatch(r"vew\w+", view), "表或视图不唯一")
    fields = ["功能编号", "功能", "记录类型"]
    filters = {"logic": "and", "conditions": [[fields[0], "==", d["code"]]]}
    data = cli("base", "+record-list", "--base-token", base, "--table-id", table,
               "--field-id", fields[0], "--field-id", fields[1], "--field-id", fields[2],
               "--filter-json", json.dumps(filters, ensure_ascii=False), "--limit", "2")["data"]
    require(data["has_more"] is False and data["record_id_list"] == [d["record"]]
            and len(data["data"]) == 1, "编号未唯一匹配原记录")
    row = dict(zip(data["fields"], data["data"][0]))
    require(row["功能编号"] == d["code"] and row["功能"] == d["name"]
            and row["记录类型"] in (d["kind"], [d["kind"]]), "记录内容已变，请重新核对")
    return base, table, view


def review_links(d):
    lines = []
    for key in ("prototype", "recording"):
        if key not in d:
            continue
        raw = d[key]
        require(isinstance(raw, str) and not re.search(r"[\s\\\x00-\x1f\x7f]", raw),
                "请检查交接链接")
        url = urlsplit(raw)
        require(url.scheme == "https" and not url.fragment, "请提供正式 HTTPS 链接")
        if key == "prototype":
            require(url.netloc in ("figma.com", "www.figma.com")
                    and url.path.split("/")[1:3] == ["proto", d["workspaceFileKey"]]
                    and re.fullmatch(r"\d+[-:]\d+", parse_qs(url.query).get("node-id", [""])[0]),
                    "请提供本工作区带起点的 Figma 原型链接")
            lines.append("交互预览 " + raw)
        else:
            host = urlsplit(d["featureTable"]).hostname
            require(url.netloc == host and host.endswith((".feishu.cn", ".larksuite.com"))
                    and re.fullmatch(r"/file/[a-zA-Z0-9]+", url.path) and not url.query,
                    "请提供与功能表同域的飞书视频文件链接")
            lines.append("走查录屏 " + raw)
    return "".join("\n" + line for line in lines)


def existing(d, table, uid, tag, sender=None):
    seen, token = set(), ""
    while True:
        flags = ["--page-token", token] if token else []
        data = cli("drive", "+list-comments", "--url", d["featureTable"],
                   "--solved-status", "all", "--page-size", "100", *flags)["data"]
        for item in data["items"]:
            replies = item["reply_list"]["replies"]
            if not replies:
                continue
            r = replies[0]
            elements = r["content"]["elements"]
            body = "".join((e.get("text_run") or {}).get("text", "") for e in elements)
            if tag not in body and not (d["code"] in body and d["version"] in body and d["frame"].split("&")[0] in body):
                continue
            extra = r.get("extra") or {}
            info = (json.loads(extra) if isinstance(extra, str) else extra).get("notify_extra", {})
            require(info.get("record") and info.get("table"), "疑似重复，需在详情核对")
            if (info["table"], info["record"]) != (table, d["record"]):
                continue
            mentions = [(e.get("person") or {}).get("user_id") for e in elements
                        if e.get("type") == "person" or e.get("person")]
            require(tag in body and d["frame"] in body and mentions == [uid]
                    and all(d[k] in body for k in ("prototype", "recording") if k in d)
                    and r.get("user_id") and r["user_id"] != uid
                    and (sender is None or r["user_id"] == sender),
                    "同版评论的作者、画板或唯一提及不符，核查原记录，禁止重发")
            return item["comment_id"]
        if data["has_more"] is False:
            return None
        token = data["page_token"]
        require(token and token not in seen, "分页异常，需手动核对")
        seen.add(token)


def handoff(d, confirmed=None, state_dir=None):
    fields = ("featureTable", "workspaceFileKey", "record", "code", "name",
              "kind", "version", "frame", "summary", "tested", "focus")
    for key in fields:
        require(isinstance(d[key], str) and d[key].strip(), "缺少 " + key)
    require(set(d) <= set(fields) | {"qaPassed", "prototype", "recording"}, "仅接受稿件字段，禁止覆盖收发人，请按新版重新预览")
    require(d.get("qaPassed") is True, "暂停提审")
    frame = urlsplit(d["frame"])
    require(frame.scheme == "https" and frame.hostname in ("figma.com", "www.figma.com")
            and frame.path.split("/")[1:3] == ["design", d["workspaceFileKey"]]
            and parse_qs(frame.query).get("node-id"), "缺少团队区具体画板链接")
    links = review_links(d)
    name, app_id, uid = verify_recipient(d)
    base, table, view = locate(d)
    tag = f"【{d['code']} · UX {d['version']}】"
    text = (f" {tag}{d['name']}，{d['summary']}。制稿人已确认流程，请接手复核。"
            f"\n{d['tested']}。请重点看{d['focus']}。\n{d['frame']}{links}")
    parts = [{"type": "mention_user", "mention_user": uid}, {"type": "text", "text": text}]
    args = ["drive", "+add-comment", "--doc", d["featureTable"], "--block-id",
            "!".join([table, d["record"], view]), "--content", json.dumps(parts, ensure_ascii=False)]
    pre = cli(*args, "--dry-run")
    plan = pre["data"]
    expected = {"block_id": table, "base_record_id": d["record"], "base_view_id": view}
    require(pre.get("dry_run") and plan["file_token"] == base and len(plan["api"]) == 1
            and plan["api"][0]["body"] == {"anchor": expected, "file_type": "bitable",
                                            "reply_elements": parts}, "请核实记录与提及格式")
    context = plan["context"]
    require(context.get("app_id") == app_id, "飞书应用与接手人绑定不符，请联系项目负责人")
    sender = context.get("user_open_id")
    require(sender and sender.startswith("ou_") and sender != uid, "禁止提及发送人自己，已停止")
    binding = json.dumps(["v3.5.2", d, name, app_id, uid, sender], sort_keys=True)
    preview = hashlib.sha256(binding.encode()).hexdigest()[:20]
    if confirmed is None:
        return {"status": "待制稿人确认，未发送", "preview": preview, "reviewer": name, "comment": "@" + name + text}
    require(confirmed == preview, "内容、对象或账号变化，需重新确认")
    prior = existing(d, table, uid, tag)
    if prior:
        return {"status": "已存在，未重复发送", "comment_id": prior}
    require(verify_recipient(d) == (name, app_id, uid), "接手人已变，请重新确认")
    final = cli(*args, "--dry-run")
    require(final.get("dry_run") and final["data"]["context"] == context
            and final["data"]["api"] == plan["api"] and final["data"]["file_token"] == base,
            "发送账号或提及预演发生变化，停止发送")
    require(state_dir is not None, "缺少本次交接目录")
    key = hashlib.sha256(f"{base}/{table}/{d['record']}/{tag}".encode()).hexdigest()[:24]
    guard = state_dir / (".review-" + key)
    try:
        with guard.open("x", encoding="utf-8") as lock:
            lock.write("本版已尝试发送，先查原记录")
    except FileExistsError:
        return {"status": "已尝试过，结果待核实，禁止重发"}
    receipt = {}
    try:
        receipt = cli(*args)["data"]
        cid = existing(d, table, uid, tag, sender)
        if cid and (not receipt.get("comment_id") or str(receipt["comment_id"]) == str(cid)):
            return {"status": "已核实记录评论和提及", "comment_id": cid}
    except Exception:
        pass
    return {"status": "发送结果待核实，禁止重发，请查看原记录", "comment_id": receipt.get("comment_id")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("--confirmed", metavar="PREVIEW")
    opts = parser.parse_args()
    try:
        result = handoff(json.loads(opts.request.read_text(encoding="utf-8")), opts.confirmed, opts.request.resolve().parent)
    except (KeyError, ValueError, TypeError, IndexError, AttributeError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(f"未执行发送，请检查输入和飞书权限。{exc}")
    print(json.dumps(result, ensure_ascii=False))
