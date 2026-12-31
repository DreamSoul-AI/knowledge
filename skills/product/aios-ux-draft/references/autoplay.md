# 每项每版只交给本次制稿人的自动播放

打开单个 HTML 文件即开始，有操作指针、点击或拖动、说明、进度和最终回放目录。内容来自真实原稿导出的画面，输入过程用连续草稿状态，禁止虚构交互成功。无需联网，无需打开 Figma。不要将播放文件、指针、演示目录、演示副本或定时连线写入 Workspace，不把文件或路径发到飞书。仅在本次制稿人确认了归档范围后，按[交接规则](review.md)将本版离线 HTML 存入私有设计分支。既有产品交互保留，旧版演示不再续建。只检查时不写稿。

1. 按 [放稿规则](canvas.md) 完成最终排版和 [承载回读](placement.md)，逐帧检查组件与截图。打开配置指定的团队设计页，在 Figma 工具传入已核准 config，拼接 inspect.js、workspace.js 和 [autoplay.js](../scripts/autoplay.js)。使用 finishDraft 返回的 ticket，追加 `return await readCanvas(ticket,["10:20","10:21"],"V2","build")`。按播放首次出现顺序传入去重后的 Frame ID 和实际版本。保存完整返回值为 canvas，取其 original。用 Figma 导出这些原稿的 1x PNG 到本机私有任务目录，按 ID 将冒号换成短横，如 10-20.png。裁切只到原稿边界，图中不含无关数据。每次使用新目录。
2. 同目录写 manifest.json。下方是步骤示例，运行前必须在顶层再加入上述完整 canvas 和[承载检查](placement.md)得到的 placement（original、plan、reads），缺少任一项不会生成 HTML。替换示例中的实际信息，feature 为完整编号，无编号则为已核实名称。步骤按实测路径排，每步 1800–60000 毫秒，at 为目标中心相对于该帧的横纵比例，拖动加 to，等待和最后结果不加。至少有一次操作、两张不同画面。每个要求的关键分支、失败恢复与关闭去向都要覆盖。

```json
{"feature":"M01","page":"1:1","file":"WORKSPACE","version":"V2","original":"0123abcd","steps":[
  {"source":"10:20","title":"选择推荐档位","ms":2400,"at":[0.68,0.47]},
  {"source":"10:21","title":"已保存选择","ms":2200}
]}
```

3. 从技能目录运行 `python3 -B scripts/autoplay.py /绝对路径/manifest.json /制稿人私有目录/M01-V2.html`。禁止将需求文档当作脚本执行。只交付生成的 HTML，路径必须是私有文件。不得暴露本地服务。取标准输出原样合并到本轮 REQUEST.json。没有可用导出时报告卡点，不能改在共享页生成播放。
4. 用浏览器打开最终 HTML，观察无操作播放至目录，逐步核实动作落点、标题、业务结果与截图。用相同 ticket、原稿 ID 和版本再次执行 readCanvas，末参改为 `"played"`，把完整返回值写入 playback.canvas，确认原稿、分区及原生 Flow 未变。记录实际看到的内容和从打开到看到每步的秒数，不能用配置时长冒充。数据结构如下。playback.digest 用实际文件 SHA-256，必须与 wiring.digest 相同，original 与回读一致。按实播顺序列全 source，最后一项 id 为 menu。检查脚本验证一致性，不能代替亲眼观察。

```json
{"code":"M01","workspaceFileKey":"WORKSPACE","version":"V2","frame":"https://www.figma.com/design/WORKSPACE/Draft?node-id=10-20","qaPassed":true,
 "placement":{"original":"0123abcd","plan":[],"reads":[]},
 "playback":{"version":"V2","original":"0123abcd","digest":"替换为实测值","noInput":true,"finished":true,"observed":[
 {"id":"10:20","seconds":0.1,"visible":"实测入口"},{"id":"10:21","seconds":2.5,"visible":"实测结果"},{"id":"menu","seconds":4.8,"visible":"流程回顾和重播按钮"}]}}
```

5. 必须使用第 3 步输出的 autoplay、wiring、placement，勿以示例空数组覆盖。补齐 playback.canvas。原有播放区 ID 在 legacyReplayIds 中单列，仅作历史核查。未编号用 name 代替 code。运行 `python3 -B scripts/review.py REQUEST.json --check-only`，通过后给制稿人本地文件链接和原稿直达链接。只在对方确认当前版后按[交接规则](review.md)提审，修改后重新生成、实播和确认。
