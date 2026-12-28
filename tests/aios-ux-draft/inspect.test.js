const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname,"../../skills/product/aios-ux-draft/scripts/inspect.js"),"utf8");
async function inspect(opacity,mainOpacity,overrides=[],rotation=0) {
  const page = {id:"1:1",type:"PAGE"};
  const instance = {type:"INSTANCE",id:"1:3",opacity,rotation,overrides,
    getMainComponentAsync: async()=>({remote:true,key:"variant",opacity:mainOpacity})};
  const root = {id:"1:2",type:"FRAME",parent:page,children:[instance],
    findAllWithCriteria:()=>[instance],getSharedPluginData:()=>""};
  const config = {workspaceFileKey:"W",workspacePageId:page.id,sourceFileKey:"L",sourcePageId:"3:4"};
  const figma = {fileKey:"W",currentPage:page,getNodeByIdAsync:async()=>root};
  const check = new Function("figma","config",source+"\nreturn inspectAIOS")(figma,config);
  return check(root.id,"other");
}

test("a native disabled variant still requires source and visual review",async()=>{
  const r=await inspect(0.45,0.45);
  assert.equal(r.issues,0);
  assert.equal(r.status,"CHECK_SOURCE_AND_VISUAL");
  assert.deepEqual(r.toReview,[["1:3","核对母件原生透明度","variant",0.45]]);
});
test("mismatched opacity, manual overrides and rotation still block",async()=>{
  for(const args of [[1,0.45],[0.45,1],[0.45,0.45,[{overriddenFields:["opacity"]}]],[1,1,[],1]]) {
    assert.equal((await inspect(...args)).status,"BLOCK");
  }
});

test("visual overrides fail even on a linked instance",async()=>{
  for(const field of ["fills","fontSize","strokes","effects","cornerRadius","itemSpacing"])
    assert.equal((await inspect(1,1,[{overriddenFields:[field]}])).status,"BLOCK");
});
