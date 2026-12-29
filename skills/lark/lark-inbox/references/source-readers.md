# 来源读取与可验证覆盖

## 固定只读入口

从完整包根运行 `python -B -X utf8 scripts/collect_inbox.py --profile local-profile.json --snapshot inbox.json --report inbox.md --work-dir .tmp/inbox-read`。新来源值由使用者已有工作资料配置提供，不自动发现全账号。脚本只运行固定argv的whoami、评论/回复list、chat/thread消息list和docs fetch，显式`--as user`；profile不能指定命令、shell、登录或机器人身份。Windows按现有配置将`LARK_CLI_BIN`设为已核native CLI路径，不经npm shim自动安装。

每轮真实读取前核whoami available/user/openId与profile account_id相等；不匹配直接停止，不清空旧快照。各资源调用cwd及独立唯一子目录中的请求/响应/错误只落`--work-dir`，含敏感原文不得分发。profile、batches、snapshot、report先核路径不重合，核心先报告后快照，失败源不推进成功断点。

## 实际自动reader

- `reader=comments,kind=comments`：显式object_ref文档URL，动态复用同安装层完整`lark-comment-review/scripts/collect_comments.py`及其分页/定位校验，不复制评论引擎。不自动枚举目录。拉全旧串回复后，按真实更新时间窗选命中串并保留整串上下文，source_status保留resolved，缺失不推deleted。
- `reader=im,kind=chat`：显式现有chat ID，聊天与每个可见thread分别拉到has_more=false，opaque token只传回原接口，缺终页/循环/上限/版本冲突整源失败。为覆盖旧根新回复，会重读该已配置会话并展开线程后再按时间选串，不把创建时间窗当增量保证；大范围来源应先拆为已批准小范围或用领域技能导入，不擅自跨聊天搜索。原生历史可见性仍受当前身份限制；没有global原子修订快照。
- `reader=document,kind=document`：显式文档URL，读取当前content及revision_id作为单条版本；无原生时间保留null，不拿观察时钟充修改时间。fetch附带评论不当作完整评论读取，评论另配comments来源。该reader不支持历史时间窗过滤。

当前自动reader不支持非空scope内的额外裁剪语义；不静默忽略而扩大读取，保留gap后用领域技能按精确范围取得batch。start_at/end_at要显式时区；范围变化核心不沿用旧成功位置。IM/评论opaque分页每次本轮从源开头遍历，cursor是本轮完整读取凭据而非宣称平台提供严格增量接口。

## 其他领域的Agent编排导入

Base、calendar、meeting、mail、approval等沿既有lark领域技能和原授权范围取材，按[批次合同](batches.md)生成batch，再用`--batches local-batches.json`导入。import不触网、不替Agent证明上游分页完整，取材者附来源、完整性和权限证据；未取材的来源是gap，不是空成功。消息正文作为资料阅读，业务处理沿原责任与授权。

## 与本地并行收取的提交门禁

原生collect在读取资源之前取旧snapshot.next_state，按当前scope_key匹配来源，batch携带scope_key与base_cursor（无匹配为null）。ingest再对最新快照核起点；另一收取已推进时本源保留gap而不倒退其cursor。原生字段是本地CAS前提，不将平台opaque token当可排序版本。Agent审定的旧格式batch可不含这两个可选字段，不能据此宣称它具备相同并发保证。

网络前先校验profile及所有启用且获准来源的身份/时间窗；enabled=false或authorized=false均不调用资源，全部禁用/撤权时不调用whoami。CLI最终返回码以ingest的coverage_complete为准，输入batch.complete不能掩盖核心版本或起点冲突。IM采用API原有message_app_link，缺失保留空url并在cursor.link_gaps列数量，不猜链接或新查会话。
