"""Compare pre-draw requirements with readPlacement results from the original frames."""
import math
import re


def must(ok, why):
    if not ok:
        raise ValueError("承载检查未通过，" + why + "。按需求原句修复后重新回读、实播并复验。")


def nums(box):
    return (isinstance(box, list) and len(box) == 4
            and all(type(x) in (int, float) and math.isfinite(x) for x in box)
            and min(box[2:]) > 0)


def contains(a, b):
    return all(a[i] <= b[i]+.5 and a[i]+a[i+2]+.5 >= b[i]+b[i+2] for i in (0,1))


def above(top, lower):
    a, b = top["path"], lower["path"]
    return a > b and a[:len(b)] != b


def check_requirement(spec, source):
    """Only check explicit placement in this step. Product choices stay in the plan."""
    q = re.sub(r"\s+", "", spec["quote"].replace("\n", "。"))
    kind = spec["kind"]
    # Keep negation local to the action. Supporting cancellation does not negate opening.
    for clause in re.split(r"[，,。；;！!]|而是|改用", q):
        if re.search(r"待定|未指定|尚未确定|由产品决定|(?:弹窗|抽屉|对话框|浮层)还是", clause):
            continue
        for hit in re.finditer(r"上浮弹窗|浮层|弹出菜单|对话框|模态框|确认框|弹窗|抽屉|独立页面|新页面", clause):
            before, word, after = clause[:hit.start()], hit.group(), clause[hit.end():]
            if (re.search(r"(?:关闭|退出|收起|取消|隐藏|返回|离开|来自)(?:当前|该|此|原|这个|重命名|编辑)?$", before)
                    or re.match(r"(?:关闭|消失|收起|入口|按钮|开关|图标|外)", after)
                    or ("点击" in before and re.match(r"(?:中|里|内|的).*?(?:按钮|选项|入口)", after))):
                continue
            if word in ("独立页面", "新页面"):
                expected, label = "page", "独立页面"
            elif word == "抽屉":
                expected, label = "drawer", "抽屉"
            elif word in ("上浮弹窗", "浮层", "弹出菜单"):
                expected, label = "popover", "锚定浮层"
            else:
                expected, label = "modal", "对话框"
            negative = re.search(r"(?:不|不要|禁止|无需|避免|无须|不得|不用|不能|取消使用)"
                                 r"(?:再|使用|用|打开|采用|显示|弹出|跳转到?|进入|以|出现|是|做成|在|为|改成)*"
                                 r"(?:左侧|右侧|模态|确认|重命名|删除|编辑)?$", before)
            if negative:
                must(kind != expected, source+" 原文禁止使用"+label)
                continue
            nested = expected=="modal" and kind in ("inline","hint","popover") and spec.get("inDialog") is True
            must(kind==expected or nested, source+" 原文指定"+label+"，当前为 "+kind)
            if expected=="drawer":
                side = re.search(r"(左|右)(?:侧|边)(?:的)?$", before)
                if side:
                    must(spec.get("side")==("left" if side[1]=="左" else "right"), source+" 抽屉方向与原文不符")


def check_parts(spec, target, source):
    def check_instance(plan, actual):
        key = plan.get("key")
        must(isinstance(key, str) and key and actual.get("key")==key, source+" 承载实例与预选母件不符")
        if "size" in plan:
            size=plan["size"]
            must(isinstance(size,list) and len(size)==2 and nums([0,0]+size) and
                 nums(actual.get("box")) and all(abs(a-b)<=.5 for a,b in zip(size,actual["box"][2:])),
                 source+" 固定尺寸与参考母件不符")
        props = plan.get("props", {})
        values = actual.get("props", {})
        must(isinstance(props,dict) and isinstance(values,dict) and all(
            k in values and type(v) is type(values[k]) and v==values[k] for k,v in props.items()),
            source+" 公开属性与预期不符")
    if "parts" not in spec and "parts" not in target:
        check_instance(spec,target)
        return
    parts, actual = spec.get("parts"),target.get("parts")
    axis = target.get("axis")
    must(not spec.get("key") and not target.get("key") and isinstance(parts,list) and
         isinstance(actual,list) and len(actual)==len(parts)>=2 and axis in ("HORIZONTAL","VERTICAL"),
         source+" 组合项缺失或数量不符")
    seen=set()
    i = int(axis=="VERTICAL")
    end = target["box"][i]
    for plan,part in zip(parts,actual):
        must(isinstance(plan,dict) and isinstance(part,dict) and isinstance(part.get("id"),str) and
             part["id"] and part["id"] not in seen and part["id"]!=target["id"] and
             isinstance(part.get("path"),list) and part["path"][:-1]==target["path"] and
             nums(part.get("box")) and contains(target["box"],part["box"]) and part["box"][i]>=end-.5,
             source+" 组合子项重复、错层、越界或重叠")
        seen.add(part["id"])
        end=part["box"][i]+part["box"][i+2]
        check_instance(plan,part)


def validate_placement(data, wiring):
    must(isinstance(data, dict) and data.get("original")==wiring["original"], "原稿缺失或已过期")
    plan, reads = data.get("plan"), data.get("reads")
    must(isinstance(plan,list) and plan and isinstance(reads,list) and len(reads)==len(plan), "缺预期或回读")
    sources = {s["source"] for s in wiring["steps"] if s["phase"]=="state"}
    covered = set()
    for spec, item in zip(plan, reads):
        source, kind = item.get("source"), spec.get("kind")
        must(source==spec.get("source") and re.fullmatch(r"\d+:\d+",source or ""), "错帧")
        covered.add(source)
        for k in ("quote","trigger","result","basis","observed"):
            must(isinstance(spec.get(k),str) and spec[k].strip(), source+" 缺 "+k)
        must(kind in ("page","inline","message","modal","popover","drawer","split","hint"), "不支持的承载类型")
        q=spec["quote"]
        check_requirement(spec, source)
        must(spec.get("matched") is True, source+" 视觉、行为或规格尚未核实")
        frame=item["frame"]
        must(nums(frame) and frame[:2]==[0,0], "缺窗口尺寸")
        def node(role):
            n=item.get(role)
            must(isinstance(n,dict) and n.get("id") and nums(n.get("box")) and contains(frame,n["box"])
                 and isinstance(n.get("path"),list) and all(type(x) is int and x>=0 for x in n["path"]),
                 source+" 缺少有效 "+role)
            return n
        target=node("target")
        t=target["box"]
        if kind=="page":
            must("parts" not in spec and "parts" not in target, "组合不得伪装成整页")
            must(target["id"]==source and t==frame and not target["path"], "页面须对应原稿")
            continue
        must(target["id"]!=source and target["path"] and not contains(t,frame), "局部功能被整页替代")
        check_parts(spec,target,source)
        if "bounds" in spec:
            must(nums(spec["bounds"]) and all(abs(a-b)<=.5 for a,b in zip(spec["bounds"],t)), "与指定位置或尺寸不符")
        if kind in ("inline","message") or spec.get("inDialog"):
            host=node("host")
            must(len(host["path"])>0 and target["path"][:len(host["path"])]==host["path"]
                 and host["id"]!=target["id"] and contains(host["box"],t), "脱离指定父容器")
            if spec.get("inDialog"):
                must(any(p.get("kind")=="modal" and p.get("source")==source and
                         r.get("target")==host for p,r in zip(plan,reads)), "缺所属对话框证据")
        if kind in ("modal","drawer","popover","split"):
            base=node("base")
            b=base["box"]
            must(base["id"]!=source and base["id"]!=target["id"], "未保留原业务区")
            if kind!="split":
                must(above(target,base), "浮层未位于原业务区上方")
            if kind=="modal":
                must(not contains(t,b), "对话框占满原业务区")
                must(type(spec.get("mask")) is bool, "未核对遮罩")
                if spec["mask"]:
                    m=node("mask")
                    must(above(target,m) and above(m,base) and contains(m["box"],t), "遮罩范围或层级错误")
            if kind in ("drawer","split"):
                side=spec.get("side")
                must(side in ("left","right"), "侧边位置错误")
                if kind=="split":
                    must((t[0]+t[2]<=b[0]+.5 if side=="left" else b[0]+b[2]<=t[0]+.5), "并排区重叠或方向错误")
                else:
                    edge=spec.get("edge",0 if side=="left" else frame[2])
                    must(abs((t[0] if side=="left" else t[0]+t[2])-edge)<=.5, "抽屉未贴指定边")
        if kind=="popover" or spec.get("side") in ("top","bottom","left","right") and kind=="hint":
            a=node("anchor")["box"]
            side=spec.get("side")
            must(side in ("top","bottom","left","right"), "缺展开方向")
            prescribed=re.search(r"(上方|下方|左侧|右侧)\s*(\d+(?:\.\d+)?)\s*(?:px|像素)", q, re.I)
            if not prescribed:
                prescribed=re.search(r"(?:按钮|入口|触发点|输入框|控件)的?(上方|下方|左侧|右侧)(?!对齐)", q)
            if prescribed:
                must(side=={"上方":"top","下方":"bottom","左侧":"left","右侧":"right"}[prescribed[1]], "原句方向未落实")
                if prescribed.lastindex==2:
                    must(spec.get("gap")==float(prescribed[2]), "原句间距未落实")
            if side in ("top","bottom"):
                for label, expected in (("右","end"),("左","start")):
                    if re.search(label+r"(?:侧|边缘|边)?对齐",q):
                        must(spec.get("align")==expected, "原句对齐未落实")
            i=0 if side in ("left","right") else 1
            j=1-i
            gap=t[i]-a[i]-a[i+2] if side in ("right","bottom") else a[i]-t[i]-t[i+2]
            must(gap>=-.5 and min(t[j]+t[j+2],a[j]+a[j+2])>max(t[j],a[j]), "方向错误或远离锚点")
            if "gap" in spec:
                must(abs(gap-spec["gap"])<=.5, "锚点间距错误")
            if "align" in spec:
                ratio={"start":0,"center":.5,"end":1}.get(spec["align"])
                must(ratio is not None and abs(t[j]-a[j]+ratio*(t[j+2]-a[j+2]))<=.5, "锚点对齐错误")
    must(sources<=covered, "未覆盖播放中的原稿状态")
