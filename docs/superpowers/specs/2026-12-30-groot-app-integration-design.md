# groot-dev：应用集成（用 Groot 开发 AI 应用）设计

日期：2026-12-30
仓库：`zfd81/groot-dev`

## 1. 意图与为什么

用户以后新建 AI 应用时，只需说“我要使用 Groot / 用 Groot 做 AI 端”，AI 就应该知道 Groot 是什么、
对外提供哪些接口、认证与返回格式、流式与错误约定、注意事项，从而在**应用设计与架构阶段**
就把 Groot 作为 AI 端纳入方案，而不是等写代码时再被提示词临时告知“地址 + 去官网看”。

现状：`groot-dev` 技能只覆盖“开发 Groot 的插件与 Agent”两类资产；现有 references 里的
`/chat/completions`、`/models` 等只是验证用接口，不是面向应用开发者的集成约定；技能 description
也不含“使用 Groot 开发应用”的触发词。

## 2. 目标 / 非目标 / 反目标

### 目标

- 新增第三个场景“用 Groot 开发 AI 应用（应用集成）”，定位在**建立应用之前、应用设计/架构阶段**：
  提供 Groot 运行时对外接口清单、认证、请求/响应格式、流式（SSE）、会话、错误信封、注意事项与
  架构设计检查清单，指导 AI 在应用架构里正确引入 Groot。
- 触发词扩展：description 增加“我要使用 Groot / 用 Groot 开发 AI 应用 / 接入 Groot / 调用 Groot
  接口”等；用户说“我要使用 Groot”也能触发本技能，再由技能正文路由到对应场景。
- Groot 地址取自工作区 `.groot-dev.yaml` 的 `GROOT_URL` / `GROOT_API_KEY`；与源码缓存和本机
  实际服务版本冲突时以源码缓存与实际 `GROOT_URL` 为准。

### 非目标（明确不做）

- **不修改插件与 Agent 两个场景的任何既有能力**：`plugin-*`、`agent-*`、`mcp-cookbook.md`、
  对应脚本、模板与硬约束保持原样。
- 应用集成阶段不创建 Agent/插件。应用架构确定后，需要专属 Agent/插件时再走既有 Agent/插件流程。
- 不新增脚本、不新增 `./gd` 子命令（这是设计期知识能力，不引入执行动作）。

### 反目标

- 不把完整接口文档塞进 `SKILL.md`：入口只加一段短指引，细节放 `references/app-integration.md`。
- 不出现具体工程的资产、真实密钥、机器绝对路径；不改变既有 references 内容。

## 3. 方案

已与用户确认采用：**在现有 `groot-dev` 技能内新增应用集成场景**（方案 A），而非单独第二技能
（重复工作区/配置/源码缓存逻辑）或只加参考文档不改触发词（“使用 Groot”时不会触发）。

## 4. 设计

### 4.1 `SKILL.md`

- frontmatter `description`：在现有内容上追加“使用 Groot 开发 AI 应用 / 接入 Groot 作为 AI 端”
  相关触发说明，包含“我要使用 Groot”；不改动原有插件/Agent 触发词。
- 一句话定位与“主要场景”增加“应用集成（用 Groot 开发 AI 应用）”：
  - 入口判断：用户要新建/设计一个 AI 应用、说“我要使用 Groot / 用 Groot 做 AI 端 / 接入 Groot”
    时，先走应用集成；若要创建/修改/发布 Groot 插件或 Agent，按既有插件/Agent 场景处理。
  - 应用集成是**应用建立前、设计架构阶段**的能力：读 `references/app-integration.md`，把 Groot
    的接口、认证、格式、限制写进应用设计与架构；应用架构确定后若需要专属 Agent/插件，再进入
    既有 Agent/插件流程（本阶段不创建 Agent/插件）。
  - 动手前读参考文档清单中增加 `app-integration.md`。

### 4.2 新增 `references/app-integration.md`

内容（依据本机 Groot 源码 `internal/api/router.go`、`internal/api/handler/`、
`internal/agent/sse.go`、`internal/api/errbody/` 核对后编写）：

1. Groot 是什么、何时在应用架构里引入（作为 AI 端/模型与 Agent 运行时；应用只通过 HTTP API
   调用，不直连模型）。
2. 地址与凭证：`.groot-dev.yaml` 的 `GROOT_URL` / `GROOT_API_KEY`；`eval "$(./gd env)"`；
   API Key 只在服务端使用、绝不下放前端；`/web/*` 是管理面（Web 会话 Cookie），不是应用接口，
   应用只用 API Key 鉴权的那组接口；`/web/health` 免认证可用于健康检查。
3. 对外接口清单（API Key 鉴权，计入限流；**路径不带 `/v1` 前缀**）：
   - `GET /models`：OpenAI 列表格式 `{object:"list", data:[{id,object,created,owned_by}]}`。
   - `POST /chat/completions`：OpenAI 兼容；请求字段 `messages`/`model`/`stream`/
     `stream_options`/`session_id`/`no_history`/`agent_name`/`user` 等；`messages` 为
     system/user/assistant，末条必须是 user，仅 user 的 `content` 支持文本/图片/音频/文件内容片段；
     `n` 只接受缺省或 1；采样参数接受但忽略。
   - 流式返回：SSE，`chat.completion.chunk` 外层结构，扩展字段 `session_id`；
     `stream_options.include_usage=true` 时末尾有 usage chunk；错误以 OpenAI 错误信封通过 SSE 下发。
   - 非流式返回 chat completion 对象（含 `session_id`）。
   - 会话与对话：`GET /sess/:sid`、`DELETE /sess/:sid`、`PATCH /sess/:sid`、
     `GET /sess/history`、`GET /sess/search`；`GET /chat/status/:sid`、`GET /chat/:sid`、
     `GET /chat/:sid/:cid`、`GET /chat/:sid/:cid/executions`、`POST /chat/:sid/:cid/stop`。
   - 多模态：`POST /audio/transcriptions`、`POST /audio/speech`、`POST /image/understanding`。
   - 插件代理：`/plugins/<插件名>`（任意方法，权限由 Groot `plugin.yaml` 控制）。
4. 错误格式：统一 OpenAI 错误信封 `{"error":{message,type,param,code}}`；列常见 type/code 与
   HTTP 状态（401 `invalid_api_key`、403 `insufficient_permissions`、400 校验、404 会话/模型、
   409 `chat_still_running`、413 `file_too_large`、429 `rate_limit_exceeded`、5xx
   `upstream_error`/`internal_error`、`plugin_unavailable`）；给应用侧错误映射建议。
5. 注意事项：不带 `/v1`；请求体上限；单候选；流式需处理断流/停止（`POST /chat/:sid/:cid/stop`）；
   `session_id` 由服务端生成并通过响应/SSE chunk 返回，应用应自存；`agent_name` 不存在返回
   `unknown_agent`；历史由 `messages` + `session_id` 机制决定；密钥管理；超时、重试、限流；
   模型配置在 Groot，不在应用请求里传采样参数期望生效。
6. 架构设计检查清单（应用设计与架构阶段用）：AI 端边界、服务端调用/密钥保管、会话 ID 持久化、
   流式透传与取消、错误映射与降级、健康检查、选择直连模型还是特定 Agent、后续是否需专属
   Agent/插件、环境差异（`GROOT_URL` 等配置化）。
7. 与 Agent/插件开发的关系：应用架构确定后，如需专属 Agent/插件，再按 `SKILL.md` 的 Agent/
   插件场景开发，并把 `AGENT_NAME`/插件路径/权限写进应用配置。
8. 版本核对：先确认 `$GROOT_URL/web/health` 可达；有疑问时读源码缓存
   `<缓存>/README.md`、`<缓存>/internal/api/router.go` 与对应 handler，以实际版本为准；
   与本文档冲突时以源码缓存与实际服务为准。

### 4.3 其他文件

- `README.md`：功能列表、场景说明加“应用集成（用 Groot 开发 AI 应用）”一节与“我要使用 Groot”
  触发示例；不改动插件/Agent 章节内容。
- `_tests/test_packaging.py`：`REFERENCES` 加入 `app-integration.md` 并补最小关键词期望，防止
  文档缺失。
- `templates/workspace-rules.md`、脚本、插件/Agent references 与模板**不改**。

### 4.4 验证

- `python3 -m pytest _tests -q` 全绿（含打包关键词检查、禁词与机器路径扫描）。
- 人工核对新文档中的接口字段与源码缓存一致，不出现具体工程资产、密钥或机器路径。
