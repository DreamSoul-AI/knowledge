import unittest
import sys
from pathlib import Path
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"skills/product/aios-ux-draft/scripts"))
from placement import check_parts

class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.p={"parts":[{"key":"menu","props":{"文字":t}} for t in ("添加附件","生成输入建议")]}
        self.actual={"id":"1:1","axis":"VERTICAL","box":[20,30,300,80],"path":[1],
                     "parts":[dict(a,id=f"1:{i+2}",box=[20,30+40*i,300,40],path=[1,i])
                              for i,a in enumerate(deepcopy(self.p["parts"]))]}
    def test_valid_menu(self):
        check_parts(self.p,self.actual,"state")
    def test_invalid_combinations(self):
        for edit in [lambda a:a.pop(),lambda a:a.reverse(),lambda a:a[1].update(key=None),
                     lambda a:a[0].update(id=a[1]["id"]),lambda a:a[1].update(props={"文字":"发送"}),
                     lambda a:a[0].update(path=[0,0]),lambda a:a[1].update(box=[20,60,300,40]),
                     lambda a:a[0].update(box=[10,30,300,40])]:
            t=deepcopy(self.actual)
            edit(t["parts"])
            with self.assertRaises(ValueError):check_parts(self.p,t,"state")
    def test_no_ghost_as_sent(self):
        with self.assertRaises(ValueError):
            check_parts({"key":"composer","props":{"状态":"空白"}},{"key":"composer","props":{"状态":"可发送"}},"state")
    def test_no_single_fallback(self):
        with self.assertRaises(ValueError):check_parts(self.p,{"key":"menu"},"state")

    def test_fixed_menu_size(self):
        self.p['parts'][0]['size']=[300,40]
        check_parts(self.p,self.actual,'state')
        self.actual['parts'][0]['box'][2]=180
        with self.assertRaises(ValueError):check_parts(self.p,self.actual,'state')
