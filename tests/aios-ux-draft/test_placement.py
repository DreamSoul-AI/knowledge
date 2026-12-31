import sys,copy,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/product/aios-ux-draft/scripts"))
from placement import validate_placement
class Placement(unittest.TestCase):
    def setUp(self):
        self.w=dict(original="abc12345",steps=[dict(phase="state",source="1:3")])
        self.p=dict(source="1:3",kind="modal",quote="打开重命名会话对话框",trigger="会话操作",result="保留会话",basis="UI-05.03",observed="原工作台上方显示重命名",matched=True,key="form",mask=True)
        self.i=dict(source="1:3",frame=[0,0,1440,949],base=dict(id="1:4",box=[0,32,1440,917],path=[0]),mask=dict(id="1:5",box=[0,32,1440,917],path=[1]),target=dict(id="1:6",box=[420,124,600,290],key="form",path=[2]))
        self.d=dict(plan=[self.p],reads=[self.i],original=self.w["original"])
    def check(self):validate_placement(self.d,self.w)
    def block(self):
        with self.assertRaises(ValueError):self.check()
    def test_ok(self):self.check()
    def test_explicit_dialog_not_page_or_drawer_then_corrected(self):
        for q in ("在对话框内修改名称", "在对话框内修改名称，不跳转", "以弹窗形式修改名称",
                  "打开重命名对话框，支持取消", "点击按钮打开对话框", "点击后弹出对话框",
                  "在对话框中显示错误，不关闭对话框", "打开对话框，不跳转到新页面",
                  "点击侧栏的删除按钮，弹出确认框，成功后从列表移除"):
            with self.subTest(quote=q):
                self.p["quote"]=q
                saved=copy.deepcopy(self.i)
                self.p["kind"]="page"
                self.i["target"]=dict(id="1:3",box=self.i["frame"],path=[])
                with self.assertRaisesRegex(ValueError,"原文指定对话框"):self.check()
                self.p.update(kind="drawer",side="right")
                self.i["target"]=dict(id="1:6",box=[1040,0,400,949],key="form",path=[2])
                with self.assertRaisesRegex(ValueError,"原文指定对话框"):self.check()
                self.p["kind"]="modal"
                self.i.update(saved)
                self.check()
    def test_negative_and_close_do_not_require_modal(self):
        for q in ("不使用弹窗，直接进入独立页面", "不在弹窗里修改，进入新页面",
                  "关闭对话框后返回工作台", "点击取消后关闭弹窗", "弹窗关闭后回到工作台"):
            with self.subTest(quote=q):
                self.p.update(quote=q,kind="page")
                self.i["target"]=dict(id="1:3",box=self.i["frame"],path=[])
                self.check()
    def test_negative_rejects_even_valid_geometry(self):
        self.p["quote"]="不要使用弹窗"
        self.block()
    def test_product_fallback(self):
        self.p.update(quote="修改会话名称",basis="AIOS UI-05.03")
        self.check()
        self.p["quote"]="用弹窗还是抽屉待定"
        self.check()
        self.p["basis"]=""
        self.block()
    def test_drawer(self):
        self.p.update(quote="不使用弹窗，改用右侧抽屉",kind="drawer",side="right")
        self.i["target"]["box"]=[1040,0,400,949]
        self.check()
        self.p["side"]="left"
        self.i["target"]["box"]=[0,0,400,949]
        self.block()
    def test_popover_is_not_modal(self):
        self.p.update(quote="在按钮上方打开上浮弹窗")
        self.block()
        self.p.update(kind="popover",side="top")
        self.i["anchor"]=dict(id="1:7",box=[580,420,40,32],path=[0,1])
        self.check()
        self.p["side"]="bottom"
        self.i["anchor"]["box"]=[580,60,40,32]
        self.block()
    def test_dialog_child_requires_same_frame_host(self):
        child=dict(self.p,kind="inline",quote="在对话框内显示错误，不跳转",inDialog=True,key="error")
        self.d["plan"].append(child)
        self.d["reads"].append(dict(self.i,host=self.i["target"],
            target=dict(id="1:7",box=[450,170,100,20],path=[2,0],key="error")))
        self.check()
        self.d["reads"][1]["target"]["path"]=[0,1]
        self.block()
    def test_wrong(self):
        for change in [{"box":[0,0,1440,949]},{"key":"wrong"},{"path":[0]},{"box":[-1,0,600,290]}]:
            with self.subTest(change=change):
                self.setUp();self.i["target"].update(change);self.block()
    def test_missing(self):
        for k in ("base","mask","target"):
            self.setUp();del self.i[k];self.block()
    def test_wrong_page(self):
        self.p["kind"]="page";self.i["target"]=dict(id="1:3",box=self.i["frame"],path=[]);self.block()
    def test_stale(self):
        self.w["original"]="new";self.block()
    def test_skip(self):
        self.w["steps"].append(dict(phase="state",source="1:9"));self.block()
    def test_anchor(self):
        self.p.update(quote="按钮下方 8 px，右对齐",kind="popover",side="bottom",align="end",gap=8)
        self.i["anchor"]=dict(id="1:7",box=[580,100,40,32],path=[0,1])
        self.i["target"]["box"]=[420,140,200,180];self.check()
        del self.p["gap"];self.block();self.p["gap"]=8
        del self.p["align"];self.block();self.p["align"]="end"
        for x,y in [(420,142),(421,140),(620,360)]:
            self.i["target"]["box"]=[x,y,200,180];self.block()
    def test_split(self):
        self.p.update(kind="split",quote="并排",side="right")
        self.i["base"]["box"]=[296,67,549,882];self.i["target"]["box"]=[845,67,595,882];self.check()
        self.i["target"]["box"][0]=750;self.block()

class BusinessChecks(unittest.TestCase):
    def setUp(self):
        self.w=dict(original="abc12345",steps=[dict(phase="state",source="1:3")])
        self.p=dict(source="1:3",kind="popover",quote="点输入区左下角的模型按钮，左选本地模型，右选订阅模型。",
                    trigger="模型按钮",result="打开菜单",basis="文档",observed="菜单展开",matched=True,key="menu",side="top")
        self.i=dict(source="1:3",frame=[0,0,1440,949],base=dict(id="1:4",box=[0,0,1440,949],path=[0]),
                    entryHost=dict(id="1:5",box=[488,811,760,120],path=[0,2],key="input",family="消息输入"),
                    anchor=dict(id="1:7",name="对话模型",box=[501,892,127,28],path=[0,2,1]),
                    target=dict(id="1:6",box=[501,543,248,258],key="menu",path=[2]))
    def run_check(self):
        validate_placement(dict(plan=[self.p],reads=[self.i],original=self.w["original"]),self.w)
    def test_wrong_corner_even_if_popover_is_aligned(self):
        self.run_check()
        self.i["anchor"]["box"][0]=997
        self.i["target"]["box"][0]=876
        with self.assertRaisesRegex(ValueError,"左下角"): self.run_check()
        self.p["quote"]="输入区右下角的模型按钮"
        self.run_check()
        self.i["anchor"]["name"]="发送"
        with self.assertRaisesRegex(ValueError,"模型入口"): self.run_check()
    def test_wrong_parent_or_missing_read(self):
        self.i["anchor"]["path"]=[0,1,3]
        with self.assertRaises(ValueError):self.run_check()
        del self.i["entryHost"]
        with self.assertRaises(ValueError):self.run_check()
    def test_slider_cannot_be_replaced_by_menu(self):
        self.p["quote"]="点选或拖动六档滑杆"
        with self.assertRaisesRegex(ValueError,"滑杆"):self.run_check()
        self.i["control"]=dict(id="1:9",path=[2,1],key="slider",family="六档滑杆",box=[510,560,200,50],
                               stops=6,events=["ON_CLICK","ON_DRAG"])
        self.run_check()
        for reset in [dict(stops=5),dict(events=["ON_CLICK"]),dict(events=["ON_DRAG"]),dict(path=[1,1]),dict(key=None)]:
            orig=self.i["control"]
            self.i["control"]=dict(orig,**reset)
            with self.assertRaises(ValueError):self.run_check()
            self.i["control"]=orig
    def test_omitting_or_replacing_control_by_page(self):
        self.p["kind"]="page"
        self.i["target"]=dict(id="1:3",path=[],box=self.i["frame"])
        for q in ("点输入区左下角的模型按钮","点选或拖动六档滑杆","首次选用订阅模型，确认数据使用规则","提示模型切换失败"):
            self.p["quote"]=q
            with self.assertRaises(ValueError):self.run_check()
        self.p["quote"]="隐藏六档滑杆，返回工作台"
        self.run_check()
    def test_keep_context(self):
        self.p.update(quote="保留原草稿",before="1:1")
        with self.assertRaises(ValueError):self.run_check()
        self.i.update(before=dict(source="1:1",text=["草稿"]),after=dict(source="1:3",text=["草稿"]))
        self.run_check()
        self.i["after"]["text"]=["其他内容"]
        with self.assertRaises(ValueError):self.run_check()
    def test_grouping(self):
        self.w.update(feature="M02")
        self.i.update(roots=["M"],chain=[dict(name="M",id="1:5"),
            dict(id="1:9",name="M02 · 模型选择 / UX V1",siblings=[dict(name="M02",x=0,width=100)])])
        for name in ["M02 · M03 · M11","M03 · 流程","M020 · 流程"]:
            self.i["chain"][-1]["name"]=name
            self.i["area"]=dict(id="1:9",name=name)
            with self.assertRaises(ValueError):self.run_check()
        self.i["chain"][-1]["name"]=self.i["area"]["name"]="M02 · 模型选择 / UX V1"
        self.run_check()
    def test_trigger_alone_is_checked(self):
        self.p.update(quote="展示模型菜单",trigger="点击输入区右上角的模型按钮")
        with self.assertRaisesRegex(ValueError,"右上角"):self.run_check()
    def test_confirmation_not_browsing(self):
        self.p.update(quote="首次选用订阅模型，确认数据使用规则，浏览不弹窗。",kind="modal",mask=False)
        with self.assertRaisesRegex(ValueError,"订阅数据确认实例"):self.run_check()
        self.i["target"].update(family="aios/模型与会话/订阅数据确认",props={"处理方":"示例","使用目的":"回复","发送范围":"摘要","同意":"否","记住":"否"})
        self.run_check()
        self.p.update(quote="浏览不弹窗。")
        with self.assertRaises(ValueError):self.run_check()
    def test_status_hint_not_an_error_screen(self):
        self.p.update(quote="提示模型切换失败",kind="hint")
        self.run_check()
        del self.i["anchor"]
        with self.assertRaises(ValueError):self.run_check()
