"""Offline consistency checks for native flow readback and an observed Present run."""
import math
import re
from urllib.parse import parse_qs, urlsplit

from team_config import load_team


def require(ok, reason):
    if not ok:
        raise ValueError("暂停交付，" + reason)


def valid_id(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9]+:[0-9]+", value)


def figma_link(url, kind, key):
    require(isinstance(url, str) and not re.search(r"[\s\\\x00-\x1f\x7f]", url), "请核对 Figma 链接")
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.netloc in ("figma.com", "www.figma.com")
            and not parts.fragment and re.fullmatch(r"/" + kind + "/" + re.escape(key) + r"(?:/[^/]+)?/?", parts.path),
            "需提供本工作区的 " + kind + " 链接")
    query = parse_qs(parts.query, keep_blank_values=True)
    for field in ("node-id", "starting-point-node-id", "page-id"):
        if field not in query and (field != "node-id" and kind != "proto"):
            continue
        values = query.get(field, [])
        require(len(values) == 1 and valid_id(values[0].replace("-", ":")), "核对链接参数 " + field)
        query[field] = values[0].replace("-", ":")
    return query


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def check_delivery(d):
    require(d.get("qaPassed") is True and "prototype" not in d, "必须完成自检并使用新版自动播放交付")
    key = d.get("workspaceFileKey")
    version = d.get("version")
    require(isinstance(key, str) and re.fullmatch(r"[a-zA-Z0-9]+", key) and
            isinstance(version, str) and version.strip(), "缺工作区或版本")
    frame = figma_link(d.get("frame"), "design", key)
    link = figma_link(d.get("autoplay"), "proto", key)
    wiring, run = d.get("wiring"), d.get("playback")
    require(isinstance(wiring, dict) and isinstance(run, dict), "缺原型回读或实播记录")
    page = link["page-id"]
    team = load_team()
    if team is not None:
        require(key == team["figma"]["workspaceFileKey"] and page == team["figma"]["workspacePageId"],
                "非团队工作区或指定页面")
    require(wiring.get("file") == key and wiring.get("page") == page == frame.get("page-id", page)
            and wiring.get("version") == version and valid_id(wiring.get("section"))
            and re.fullmatch("[0-9a-f]{8}", wiring.get("original", ""))
            and re.fullmatch("[0-9a-f]{8}", wiring.get("demo", ""))
            and wiring.get("flow", "").endswith(" · 自动播放 · " + version), "核对演示分区、版本和原稿检查")
    if d.get("code") and d.get("name"):
        require(wiring["flow"] in {d[k] + " · 自动播放 · " + version for k in ("code", "name")},
                "演示名称必须对应本功能编号或名称")
    steps = wiring.get("steps")
    require(isinstance(steps, list) and len(steps) >= 2 and all(isinstance(s, dict) for s in steps),
            "缺有效自动播放步骤")
    ids = [s.get("id") for s in steps]
    sources = [s.get("source") for s in steps]
    require(all(map(valid_id, ids + sources)) and len(set(ids)) == len(ids) and len(set(sources)) >= 2
            and set(ids).isdisjoint(sources) and wiring["section"] not in ids + sources
            and frame["node-id"] == sources[0] and link["node-id"] == link["starting-point-node-id"] == ids[0],
            "必须独立演示，核对原稿、首帧和播放起点")
    seen = run.get("observed")
    require(run.get("url") == d["autoplay"] and run.get("version") == version
            and run.get("original") == wiring["original"] and run.get("demo") == wiring["demo"]
            and run.get("noInput") is True
            and run.get("finished") is True and isinstance(seen, list) and len(seen) == len(steps),
            "须从本版链接无操作实播至结束，逐帧留证")
    for i, (step, observation) in enumerate(zip(steps, seen)):
        require(isinstance(observation, dict) and observation.get("id") == ids[i]
                and isinstance(observation.get("visible"), str) and observation["visible"].strip()
                and number(observation.get("seconds")) and observation["seconds"] >= 0,
                "实播顺序或可见结果缺失")
        if i:
            elapsed = observation["seconds"] - seen[i-1]["seconds"]
            require(elapsed > 0 and elapsed >= steps[i-1]["delay"] - 1, "实播时间与跳转不符")
        if i == len(steps) - 1:
            require("next" not in step and "delay" not in step, "结果帧必须停留")
        else:
            require(step.get("next") == ids[i+1] and number(step.get("delay")) and step["delay"] > 0,
                    "缺少正确的延时跳转")
    require(len({o["visible"].strip() for o in seen}) > 1, "没有观察到可区分的状态变化")
    return {"status": "自动播放记录核对通过，未发送", "frame": d["frame"],
            "autoplay": d["autoplay"], "steps": len(steps)}
