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
        if kind=="modal" and "首次" in q and re.match(r"(?:仅|只)?浏览(?:时)?不弹窗",clause):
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


def check_semantics(spec, item, node):
    """Validate the interaction itself, independently of the chosen template."""
    kind, source = spec["kind"], spec["source"]
    q = re.sub(r"\s+", "", spec["quote"])
    positive = [c for c in re.split(r"[，,。；;！!]|而是|改用", q)
                if not re.search(r"(?:不(?:再|要)?|禁止|无需|取消|隐藏|移除|收起|关闭|不得|避免|替代|待定|未指定).{0,6}(?:滑[杆块条]|弹窗|模型按钮|确认框)", c)]
    body = "，".join(positive)
    if re.search(r"首次(?:选用|使用|切换到|选择)订阅(?:模型)?", body) and re.search(r"数据(?:使用)?规则|订阅授权|授权确认",body):
        if not re.search(r"直接内嵌|明确内嵌|内联确认|独立页面|抽屉|页内确认|不使用弹窗",q):
            must(kind=="modal",source+" 首次订阅确认须保留当前会话并使用确认对话框")
            consent=node("target")
            must(consent.get("key") and consent.get("family","").endswith("/订阅数据确认") and
                 all(str(consent.get("props",{}).get(field,"")).strip() for field in
                     ("处理方","使用目的","发送范围","同意","记住")),source+" 需使用订阅数据确认实例并核对三项说明和两项授权状态")
    if re.search(r"(?:订阅已失效|自动选模暂不可用|没有可用的本地模型|模型切换失败)",body) and not re.search(r"独立页面|新页面|整页",body):
        must(kind in ("hint","inline","popover","modal","message"),source+" 异常提示不得替换会话")
        if kind=="hint":
            must("host" in item or "anchor" in item,source+" 缺提示所在业务位置")
            if "host" in item:
                h=node("host")
                must(h["path"] and contains(h["box"],node("target")["box"]),source+" 提示脱离所属区域")
            else:
                must(spec.get("side") in ("top","bottom","left","right"),source+" 缺提示相对方向")
    # Distinguish the location of a control from the direction of the floating panel.
    entry = body+"，"+re.sub(r"\s+","",spec["trigger"])
    corner = re.search(r"(?:输入区|输入框|消息输入栏|输入栏)(?:域|内|的|中)*([左右])([上下])角",entry)
    if corner:
        must(kind!="page",source+" 局部入口不可用整页代替")
        host, anchor = node("entryHost"), node("anchor")
        h,a = host["box"],anchor["box"]
        must(host["path"] and len(anchor["path"])>len(host["path"]) and
             anchor["path"][:len(host["path"])]==host["path"] and contains(h,a)
             and a[2]<h[2] and a[3]<h[3] and host.get("key") and
             re.search(r"消息输入|输入框|composer",host.get("family",""),re.I),
             source+" 需回读实际输入组件和内部按钮")
        if re.search(r"模型(?:选择)?(?:入口|按钮)|选模",entry):
            must(re.search("模型|选模|model",anchor.get("name",""),re.I),source+" 未指向模型入口")
        for i, sign in enumerate((corner[1],corner[2])):
            delta=(a[i]+a[i+2]/2)-(h[i]+h[i+2]/2)
            must(delta*(-1 if sign in "左上" else 1)>0,source+" 入口必须在输入区"+corner[1]+corner[2]+"角")
    slider = re.search(r"(?:([一二三四五六七八九十\d]+)档)?滑[杆块条]", body)
    if slider:
        must(kind!="page",source+" 滑杆不能由页面或选项列表替代")
        c=node("control") if "control" in item else node("target")
        target=node("target")
        must(c["path"][:len(target["path"])]==target["path"] and contains(target["box"],c["box"]) and
             c.get("key") and re.search(r"滑[杆块条]|slider",c.get("family",""),re.I),
             source+" 缺真实滑杆实例")
        count=slider[1]
        if count:
            digits="零一二三四五六七八九十"
            n=int(count) if count.isdigit() else digits.find(count)
            must(n>1 and c.get("stops")==n,source+" 滑杆档位数与需求不符")
        if re.search(r"拖动|拖拽|跨档",body) and not re.search("锁定|禁用|不可拖动",body):
            must("ON_DRAG" in c.get("events",[]),source+" 滑杆未连接拖动交互")
        if "点选" in body and not re.search("锁定|禁用",body):
            must("ON_CLICK" in c.get("events",[]),source+" 滑杆未连接点选交互")
    if re.search(r"(?:保留|不清空).{0,10}(?:历史|聊天记录|对话内容|草稿)",q) and not re.search(r"不保留|无需保留",q):
        before,after=item.get("before"),item.get("after")
        must(isinstance(before,dict) and before.get("source") and before.get("source")!=source and before.get("source")==spec.get("before") and
             before.get("text") and isinstance(after,dict) and after.get("source")==source and
             before["text"]==after.get("text"),source+" 没有保留原来的历史或草稿")


def validate_area(data, wiring):
    feature=wiring.get("feature")
    if not feature:
        return  # Preliminary geometry checks. check_delivery always requires a feature.
    numbered=re.fullmatch(r"[A-Z]\d{2,}(-\d+)*",feature)
    parts=feature.split("-")
    expected=[feature[0]]+["-".join(parts[:i+1]) for i in range(len(parts))]

    def head(name):
        if re.search(r"自动播放|演示副本|autoplay",name,re.I):
            return ""
        m=re.match(r"([A-Z](?:\d{2,}(?:-\d+)*)?)(?=\s|·|｜|/|$)",name)
        return m[1] if m else ""

    areas=set()
    for item in data["reads"]:
        box=item.get("area",{})
        title=box.get("name","")
        must(re.fullmatch(r"\d+:\d+",box.get("id","")) and
             re.match(re.escape(feature)+r"(?:\s|·|｜|/|$)",title) and
             not re.search(r"自动播放|演示副本|autoplay",title,re.I), "缺同编号原稿区")
        areas.add(box["id"])
        if not numbered:
            must("待关联" in title,"无编号稿需标注待关联")
            continue
        chain=item.get("chain",[])
        must([head(a["name"]) for a in chain]==expected and chain[-1]["id"]==box["id"]
             and chain[-1]["name"]==title, "须按字母大区、父功能、完整编号逐层归位")
        roots=[head(n) for n in item.get("roots",[])]
        must(roots.count(feature[0])==1 and feature not in roots,"大区重复或存在散落同编号原稿")
        for a,key in zip(chain,expected):
            rest=re.sub(r"(?:UX\s*)?V\d+(?:\.\d+)*$","",a["name"][len(key):])
            must(not re.search(r"(?:^|[\s·｜/])[A-Z]\d{2,}(?=[\s·｜/-]|$)",rest),"禁止同区混排多个编号")
            if key==feature[0]:
                continue
            prev=None
            matched=0
            for sib in sorted(a["siblings"],key=lambda n:n["x"]):
                token=head(sib["name"])
                if not token or len(token)<2:
                    continue
                matched+=int(token==key)
                must(token[0]==feature[0] and (token.rsplit("-",1)[0] if "-" in token else token[0]) ==
                     (key.rsplit("-",1)[0] if "-" in key else key[0]), "功能放错父区")
                order=tuple(map(int,token[1:].split("-")))
                must(prev is None or (prev[0]<order and prev[1]<=sib["x"]), "有同号副本、逆序或重叠")
                prev=(order,sib["x"]+sib["width"])
            must(matched==1,"同编号只保留一份")
    must(len(areas)==1,"同一版原稿应归入同一功能区")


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
        check_semantics(spec,item,node)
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
    validate_area(data,wiring)
    must(sources<=covered, "未覆盖播放中的原稿状态")


def validate_canvas(w, placement):
    """Validate all live numbered sections in this module, not just the played path."""
    report = w.get("canvas")
    must(isinstance(report, dict) and report.get("stage")=="build", "请先定位、整理并回读画布")
    ticket = report.get("ticket")
    feature = w.get("feature")
    valid = lambda x: isinstance(x, str) and re.fullmatch(r"\d+:\d+", x)
    must(isinstance(ticket, dict) and valid(ticket.get("section")) and valid(w.get("page"))
         and isinstance(feature, str) and feature.strip() and w.get("file") and w.get("version")
         and all(ticket.get(k) == w[k] for k in ("feature", "file", "page"))
         and re.fullmatch(r"[0-9a-f]{8}", ticket.get("finished", ""))
         and re.fullmatch(r"[0-9a-f]{8}", w.get("original", ""))
         and report.get("original") == w["original"] and report.get("version") == w["version"],
         "缺本次定位、排版或原稿回读")
    legacy = report.get("legacy")
    must(isinstance(legacy, list) and all(valid(x) for x in legacy)
         and legacy == ticket.get("legacy") and isinstance(report.get("flows"), list),
         "播放分区发生变化或缺少原始回读")
    rows = report.get("rows")
    must(isinstance(rows, list) and rows and all(isinstance(r, dict) for r in rows),
         "缺整模块清单")
    must(ticket.get("placed") == [[r.get("id"),r.get("parent")] for r in rows],
         "原分区清单有变化")
    numbered = re.fullmatch(r"[A-Z]\d{2,}(-\d+)*", feature)
    areas, ids = {}, set()
    for row in rows:
        name, sid = row.get("name"), row.get("id")
        must(isinstance(name, str) and valid(sid) and sid not in ids and sid != w["page"]
             and valid(row.get("parent")) and sid not in legacy and sid != row["parent"]
             and not re.search(r"自动播放|演示副本|autoplay", name, re.I)
             and nums([row.get(k) for k in ("x","y","width","height")]), "无效或重复分区")
        ids.add(sid)
        key = feature
        if numbered:
            match = re.match(r"([A-Z](?:\d{2,}(?:-\d+)*)?)(?=\s|·|｜|/|$)", name)
            must(match and match[1][0] == feature[0], "混入其他模块")
            key = match[1]
        else:
            must(name.startswith(feature+" ") and "待关联" in name, "未编号稿缺待关联标记")
        must(key not in areas, "同编号多份原稿 "+key)
        areas[key] = row
    must(feature in areas and areas[feature]["id"] == ticket["section"], "目标区不符")
    if numbered:
        groups = {}
        for key, row in areas.items():
            if len(key) == 1:
                must(row["parent"] == w["page"], "字母大区必须在团队页顶层")
                continue
            parent = key.rsplit("-",1)[0] if "-" in key else key[0]
            box = areas.get(parent)
            must(box and row["parent"] == box["id"], "分区散落或父级错误 "+key)
            must(min(row["x"],row["y"]) >= 0 and
                 row["x"] + row["width"] <= box["width"] + .5 and
                 row["y"] + row["height"] <= box["height"] + .5, "分区超出父区 "+key)
            groups.setdefault(parent, []).append(key)
        for keys in groups.values():
            previous, end = None, None
            for key in sorted(keys, key=lambda k: areas[k]["x"]):
                order = tuple(map(int,key[1:].split("-")))
                row = areas[key]
                must(previous is None or (previous < order and end <= row["x"]),
                     "同模块功能重叠或未按编号从左到右排列 "+key)
                previous, end = order, row["x"] + row["width"]
    sources = list(dict.fromkeys(s["source"] for s in w["steps"]))
    must(report.get("owners") == [[s,ticket["section"]] for s in sources],
         "演示包含其他分区画板")
    must(isinstance(placement,dict) and isinstance(placement.get("reads"),list), "缺承载回读")
    for item in placement["reads"]:
        must(item.get("area") == dict(id=ticket["section"],name=areas[feature]["name"]),
             "承载与画布回读不一致")
        if numbered:
            expected = []
            for key in [feature[0]] + ["-".join(feature.split("-")[:i+1]) for i in range(feature.count("-")+1)]:
                expected.append((areas[key]["id"],areas[key]["name"]))
            must([(a.get("id"),a.get("name")) for a in item.get("chain",[])] == expected,
                 "承载父区与画布回读不一致")
            for root in item.get("roots", []):
                if not re.search(r"自动播放|演示副本|autoplay",root,re.I):
                    must(not re.match(re.escape(feature[0])+r"\d{2,}(?:-\d+)*(?=\s|·|｜|/|$)",root),
                         "仍有同模块原稿散落在外")
