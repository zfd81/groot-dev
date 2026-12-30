# 应用集成文档错误修复与去冗余设计

日期：2026-12-30
仓库：`zfd81/groot-dev`

## 1. 意图与为什么

上一轮评审确认 `groot-dev` 的「应用集成」场景实现方向正确、未改动插件/Agent 既有能力，但
`references/app-integration.md` 存在事实错误，且大段字段级接口细节与 Groot 官方 README/源码
重复，测试又以细碎关键词锁死文案。本次修订修正事实错误、收敛冗余，让文档回到「设计/架构
指南 + 接口摘要」，接口细节以官方源码缓存为准。

## 2. 目标 / 非目标

### 目标

1. 修正评审发现的错误：
   - API Key 权限点不可改、无需/不能靠「修改权限后重启 Groot」生效（权限按请求查库、Web UI
     权限不可编辑，需删除重建 Key，删除立即失效）。
   - 流式取消的判定：流式没有 `finish_reason: "error"`（仅非流式有），取消不写 error 事件，
     以可选 usage + `data: [DONE]` 结束。
   - `user` 是 OpenAI 标准字段，不是 Groot 独有扩展字段；`session_id`/`agent_name`/`no_history`
     才是需要 `extra_body` 等附加字段传入的扩展字段。
   - 设计阶段阅读顺序应包含第 4 节接口参考（满足“架构阶段就掌握接口与返回格式”的需求）。
   - 修掉「不封顶」等自相矛盾措辞与「API Key / API Keys」菜单名不一致。
   - SKILL.md description 中「用 Groot 开发 / 新建 AI 应用」的触发描述不再暗示一律先走应用
     集成，避免影响「用 Groot 开发插件/Agent」的路由。
2. 去掉冗余：
   - `app-integration.md` 保留：职责边界与架构原则、能力选型、Groot 集成设计/检查清单、配置
     与权限点、接口清单与核心返回格式摘要、错误信封与错误码、会话/并发/流式设计、安全运维、
     测试验收与排错、Agent/插件衔接、版本核对（补 `./gd plugin spull`）、精简 curl 示例。
   - 删除与 Groot 官方 README/源码重复的字段级细节（各会话/对话接口完整响应字段、音频/图片
     接口逐字段约束等），改为指向源码缓存 `<缓存>/README.md` 与对应 `internal/api/handler`。
   - `README.md` 的应用集成概览收敛为短摘要 + 指向 `references/app-integration.md`，并修正
     `user` 表述。
   - `_tests/test_packaging.py` 中 `app-integration.md` 的 EXPECTED_KEYWORDS 收敛为结构标题与
     核心事实关键词，删去 `回落 20`、`≤64 字符`、`YYYYMMDDHHMMSSmmm`、`matched_field` 等脆性
     细节断言。

### 非目标

- 不修改 `scripts/`、`templates/`、`plugin-*.md`、`agent-*.md`、`mcp-cookbook.md`。
- 不新增脚本或 `./gd` 子命令。
- 不改动 `config.md` 及插件/Agent 场景正文。
- 不改变触发词基本集合（保留“用 Groot 开发”等触发能力）。

## 3. 方案选择

- 方案 A（仅修 3 处事实错误）：改动最小，但 47 KB 重复文档与脆性测试仍在，评审已指出会持续
  漂移。
- **方案 B（采用，用户确认「错误和冗余都改了吧」）**：按上述目标修错 + 将 `app-integration.md`
  收敛为设计/架构指南与接口摘要 + 精简 README 概览与打包关键词测试，接口细节指向 Groot 官方
  源码缓存。
- 方案 C（整篇删除本地接口摘要，只让 AI 每次读官方 README）：最省维护，但设计阶段“核心知识
  自动加载”变弱，且不符合用户“自动加载核心知识”的要求。

## 4. 约束与验证

- 所有改动在 `master` 直接提交，不建分支。
- 接口事实以源码只读缓存 `<缓存>/README.md`、`internal/api/router.go`、`internal/api/handler/`、
  `internal/agent/`、`internal/api/middleware/auth.go` 为准（本次已核对）。
- `python3 -m pytest _tests -q` 全绿；`app-integration.md` 中 SKILL.md 引用的节号仍存在；无
  禁用词与机器绝对路径。
- 按 Superpowers 流程：先更新打包测试（TDD），再改文档与 README，最后验证与评审。
