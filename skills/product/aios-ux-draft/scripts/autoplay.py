"""Build and verify a self-contained offline replay of original frames."""
import base64
import hashlib
import json
from pathlib import Path
import math
import re
from urllib.parse import parse_qs, urlsplit

from team_config import load_team
from placement import validate_placement, validate_canvas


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
    require(not any(f in query for f in ("starting-point-node-id","mode")), "只接受设计原稿链接")
    return query


def number(value):
    return type(value) in (int, float) and math.isfinite(value)



TEMPLATE = Path(__file__).with_name("player.html")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def validate_steps(w):
    steps = w.get("steps")
    require(isinstance(steps, list) and len(steps) >= 2, "至少两个业务状态")
    for s in steps:
        require(isinstance(s, dict) and set(s) <= {"source", "title", "ms", "at", "to", "phase"}
                and valid_id(s.get("source")) and s.get("phase") == "state"
                and isinstance(s.get("title"), str) and s["title"].strip()
                and type(s.get("ms")) is int and 1800 <= s["ms"] <= 60000, "场景、时长或来源错误")
        for k in ("at", "to"):
            if k in s:
                require("at" in s and isinstance(s[k], list) and len(s[k]) == 2
                        and all(number(v) and 0 <= v <= 1 for v in s[k]), "目标须在原稿范围内")
    sources = {s["source"] for s in steps}
    require(len(sources) >= 2 and any("at" in s for s in steps) and "at" not in steps[-1],
            "缺操作演示或最终结果")
    return sources


def render(w, images):
    payload = {k:w[k] for k in ("feature", "version", "steps")}
    payload["images"] = images
    data = json.dumps(payload, sort_keys=True, ensure_ascii=False).replace("<", r"\u003c")
    return TEMPLATE.read_text(encoding="utf8").replace("__PAYLOAD__", data).encode()


def build(manifest, output):
    w = json.loads(manifest.read_text(encoding="utf8"))
    images = {}
    for s in w["steps"]:
        s["phase"] = "state"
    sources = validate_steps(w)
    placement = w.pop("placement", None)
    validate_canvas(w, placement)
    validate_placement(placement, w)
    for source in sources:
        raw = (manifest.parent / (source.replace(":", "-") + ".png")).read_bytes()
        require(raw.startswith(b"\x89PNG\r\n\x1a\n") and b"IEND" in raw[-12:], "请导出完整的原稿 PNG")
        images[source] = "data:image/png;base64," + base64.b64encode(raw).decode()
    require(len(set(images.values())) >= 2 and output.suffix == ".html", "缺差异画面或文件类型有误")
    raw = render(w, images)
    w["digest"] = digest(raw)
    with output.open("xb") as f:
        f.write(raw)
    return dict(wiring=w, placement=placement, autoplay=str(output.resolve()))


def confirm_canvas(request, path):
    require(path and path.is_file(), "确认后须从 Figma 重新回读画布")
    current = json.loads(path.read_bytes())
    require(current == dict(request["wiring"]["canvas"], stage="confirmed"),
            "画布、原稿或交互有变化，请复核后重新预览")


def check_delivery(d):
    require(d.get("qaPassed") is True and "prototype" not in d, "必须通过新版检查")
    w, run = d.get("wiring"), d.get("playback")
    require(isinstance(w, dict) and isinstance(run, dict) and set(w) ==
            {"feature","file","page","version","original","steps","digest","canvas"}, "缺本地实播或含旧演示字段")
    key, page, feature = w["file"], w["page"], w["feature"]
    require(key == d.get("workspaceFileKey") and isinstance(key,str) and re.fullmatch("[a-zA-Z0-9]+",key)
            and valid_id(page) and isinstance(feature,str) and feature.strip()
            and feature == (d.get("code") or d.get("name")) and w["version"] == d.get("version")
            and isinstance(w["version"],str) and w["version"].strip() and
            re.fullmatch("[0-9a-f]{8}", w["original"]), "核对版本、功能与原稿")
    team = load_team()
    if team is not None:
        require(key == team["figma"]["workspaceFileKey"] and page == team["figma"]["workspacePageId"],
                "非团队工作区或指定页面")
    frame = figma_link(d.get("frame"), "design", key)
    sources = validate_steps(w)
    steps = w["steps"]
    require(frame["node-id"] == steps[0]["source"] and frame.get("page-id",page) == page,
            "设计链接必须指向本功能首帧")
    validate_canvas(w, d.get("placement"))
    require(run.get("canvas") == dict(w["canvas"], stage="played"), "实播后请重新回读画布，变化后需重新检查")
    validate_placement(d.get("placement"), w)
    path = Path(d.get("autoplay") or "")
    require(path.is_absolute() and path.suffix==".html" and path.is_file(), "缺本地自动播放文件")
    raw = path.read_bytes()
    require(digest(raw) == w["digest"] == run.get("digest"), "实播文件已变")
    data = re.search(rb'<script type="application/json" id="data">(.*?)</script>', raw, re.S)
    require(data, "缺原稿数据")
    images = json.loads(data[1]).get("images", {})
    require(set(images)==sources and all(v.startswith("data:image/png;base64,") for v in images.values())
            and len(set(images.values())) >= 2 and raw == render(w, images), "文件与本次场景不符")
    seen = run.get("observed")
    require(run.get("noInput") is True and run.get("finished") is True and run.get("original")==w["original"]
            and run.get("version")==w["version"] and isinstance(seen,list) and len(seen)==len(steps)+1,
            "缺无操作实播记录或版本不符")
    elapsed = 0
    for i, sid in enumerate([s["source"] for s in steps]+["menu"]):
        o = seen[i]
        require(isinstance(o,dict) and o.get("id")==sid and number(o.get("seconds")) and
                o["seconds"] >= elapsed - 0.25 and (not i or o["seconds"]>seen[i-1]["seconds"])
                and isinstance(o.get("visible"),str) and o["visible"].strip(), "核对实播顺序、时间和可见结果")
        if i<len(steps):
            elapsed += steps[i]["ms"]/1000
    require(len({o["visible"].strip() for o in seen[:-1]})>1, "缺可见业务变化")
    return dict(status="本地自动播放记录核对通过，未发送",frame=d["frame"],steps=len(steps),legacyReplayIds=w["canvas"]["legacy"])


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    print(json.dumps(build(args.manifest,args.output),ensure_ascii=False))
