# 小红书技能精简补丁

DreamSoul 针对外部技能 [white0dew/XiaohongshuSkills](https://github.com/white0dew/XiaohongshuSkills) 的文档适配补丁。它保留原来的 `RedBookSkills` 标识，将浏览器登录、图文视频发布、检索互动的细节放到三个按需打开的参考文件。原有脚本入口与最终发布前确认的要求沿用上游。

适用基线为上游 [`10b9d7c94e4f5bb70c520ab64a3b0adcc7d67ce0`](https://github.com/white0dew/XiaohongshuSkills/tree/10b9d7c94e4f5bb70c520ab64a3b0adcc7d67ce0)。上游 `SKILL.md` 的 Git blob 为 `d5e23fbba5303dc63de41b068bd28f91f745a788`。在该基线的独立检出根目录，使用已下载的[补丁](XiaohongshuSkills.patch)完整路径替换 `PATCH_FILE`。

```text
git rev-parse HEAD
git status --short
git apply --check PATCH_FILE
git apply PATCH_FILE
git apply --reverse --check PATCH_FILE
```

应用后打开 `SKILL.md` 及其三个链接，确认路径存在、技能标识仍是 `RedBookSkills`、Git 待变更只有该文件和三个参考文件。更新现有安装前备份原 `SKILL.md`，确认同名参考文件未被本地占用，先加入三份参考再换主文件。需要撤回时在同一隔离检出先通过反向检查，再执行 `git apply --reverse PATCH_FILE`；安装副本用原备份恢复主文件，仅移除本次新增且未被改过的三份参考。上游版本变化时先重新比较基线，避免覆盖已有定制。

该补丁不会进入 Knowledge 自动安装或全量更新。上游许可证及版权原样随附，见 [MIT 许可证](LICENSE)。这是 DreamSoul 的补丁版本，上游仍是原维护仓库。

补丁 SHA-256：`056c4aaf15693a260c4d16dfed7c429ab5c9cdf158a919e29992f5d84aa172b0`。
