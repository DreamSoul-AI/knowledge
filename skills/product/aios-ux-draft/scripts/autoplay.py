"""Offline consistency checks for native flow readback and an observed Present run."""
import math
import re
from urllib.parse import parse_qs, urlsplit

from team_config import load_team
from placement import validate_placement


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
    menu = wiring.get("menu")
    require(all(map(valid_id, ids + sources + [menu])) and len(set(ids)) == len(ids) and len(set(sources)) >= 2
            and set(ids).isdisjoint(sources) and wiring["section"] not in ids + sources + [menu]
            and menu not in ids + sources and frame["node-id"] == sources[0]
            and link["node-id"] == ids[0] and link["starting-point-node-id"] == menu,
            "自动播放须直达演示第一帧，Flow 起点须为本版演示目录")
    validate_placement(d.get("placement"), wiring)
    checkpoints, scene, seconds = [], 0, 0
    phases = [s.get("phase") for s in steps]
    for i, step in enumerate(steps):
        phase, current = phases[i], step.get("scene")
        require(phase in ("state", "move", "press", "ripple", "drag") and type(current) is int
                and (current == scene > 0 or (current == scene + 1 and phase == "state")),
                "场景或演示动作缺失")
        scene = current
        if phase == "state":
            checkpoints.append((ids[i], seconds))
        if phase == "press":
            require(phases[i-1] == "move" and phases[i+1:i+2] in (["ripple"], ["drag"]), "核对按下反馈")
        if phase == "ripple":
            require(phases[i-1] == "press", "点击扩散缺少按下动作")
        following = steps[i+1] if i+1 < len(steps) else None
        kind = ("DISSOLVE" if not following or following.get("scene") != scene else
                "INSTANT" if following.get("phase") == "press" or phase == "ripple" else "SMART_ANIMATE")
        duration = step.get("duration")
        require(step.get("next") == (ids[i+1] if following else menu)
                and number(step.get("delay")) and step["delay"] > 0 and step.get("transition") == kind
                and number(duration) and (duration == 0 if kind == "INSTANT" else duration > 0),
                "核对定时跳转、动画和返回目录")
        seconds += step["delay"] + duration
    require(len(checkpoints) >= 2 and phases[-1] == "state" and steps[-1]["delay"] >= 1
            and ("drag" in phases or "ripple" in phases), "缺少操作演示或可读结果")
    checkpoints.append((menu, seconds))
    seen = run.get("observed")
    require(run.get("url") == d["autoplay"] and run.get("version") == version
            and run.get("original") == wiring["original"] and run.get("demo") == wiring["demo"]
            and run.get("noInput") is True
            and run.get("finished") is True and isinstance(seen, list) and len(seen) == len(checkpoints),
            "须从本版链接无操作实播至结束，记录业务状态及返回目录")
    for i, ((node, expected), observation) in enumerate(zip(checkpoints, seen)):
        require(isinstance(observation, dict) and observation.get("id") == node
                and isinstance(observation.get("visible"), str) and observation["visible"].strip()
                and number(observation.get("seconds")) and observation["seconds"] >= 0,
                "实播顺序或可见结果缺失")
        if i:
            require(observation["seconds"] > seen[i-1]["seconds"], "实播记录顺序有误")
        if node == menu:
            require(observation["seconds"] >= expected - max(1, expected * 0.1), "实播时间不足")
    require(len({o["visible"].strip() for o in seen}) > 1, "没有观察到可区分的状态变化")
    return {"status": "自动播放记录核对通过，未发送", "frame": d["frame"],
            "autoplay": d["autoplay"], "steps": len(steps)}
