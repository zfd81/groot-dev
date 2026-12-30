# 应用集成（用 Groot 开发 AI 应用）

本文件是**应用集成**场景的完整指南：当用户要新建或设计一个 AI 应用，并说“我要使用 Groot / 用
Groot 做 AI 端 / 接入 Groot”时，在**应用建立前、设计与架构阶段**读本文件，把 Groot 作为应用的
AI 端纳入方案，并指导后续实现、联调、测试与验收。

应用集成不是插件/Agent 开发：本阶段不创建 Agent 或插件；应用架构确定后若需要专属 Agent/插件，
再按 `SKILL.md` 的 Agent/插件场景开发，并把 Agent 名、插件路径与权限写回应用配置（见第 10 节）。

阅读顺序建议：设计与架构阶段读第 1–3、5–8、10 节并完成第 2.2 节的「Groot 集成设计」；实现阶段
读第 4 节与第 12 节；测试验收与排错读第 9 节；有疑问按第 11 节核对版本。

## 1. 定位、职责边界与架构原则

Groot 是 AI 应用的服务端：统一接入模型、编排 Agent 与 Skill、管理会话与历史、提供工具/MCP、
托管插件，以及语音与图片能力。应用不必自己直连各家模型，也不在应用里重写模型调度与对话历史，
只需通过 Groot 的 HTTP 接口调用。

推荐架构（设计与架构阶段默认采用）：

```text
前端（浏览器 / 客户端）
   │  只调应用后端，不接触 GROOT_URL / GROOT_API_KEY
   ▼
应用后端（业务服务）
   │  持有 GROOT_API_KEY，通过 HTTP 调 Groot（应用后端直接使用 Groot 作为 AI 端）
   ▼
Groot（GROOT_URL：模型 / Agent / 会话 / 工具与 MCP / 插件 / 语音 / 图片）
```

**职责边界**：

| 归属 | 负责 |
|---|---|
| Groot | 模型接入与选型、Agent 编排与委派、Skill、MCP 工具、插件托管、会话历史存储、流式生成、语音/图片理解与合成 |
| 应用 | 用户体系与登录鉴权、业务数据与业务流程、界面与交互、把业务用户映射为 Groot `user`、Groot 客户端封装与错误映射、应用侧会话/消息的持久化、降级与限流策略 |

**什么时候不该用 Groot**：只是静态展示或不需要模型能力；需要自建模型网关且当前环境没有可用的
Groot 服务；合规要求数据完全不离开本地而 Groot 部署在不可信环境。其余需要对话/Agent/会话/多模态
能力的应用，默认由应用后端直接使用 Groot。

**架构原则**：

- **AI 端直接使用 Groot**：应用后端调用 Groot 的 `POST /chat/completions` 等接口获取模型与
  Agent 能力，不自行直连模型厂商、不重写会话与工具调度。
- **API Key 只在服务端**：前端不持有 `GROOT_API_KEY`（下放会泄露）；前端经应用后端间接调用
  Groot。
- **Groot 地址可配置**：应用配置里把 Groot 地址做成环境变量/配置项，本机开发默认取工作区
  `.groot-dev.yaml` 的 `GROOT_URL`。
- 应用只使用 API Key 鉴权的业务接口；`/web/*` 是管理面（Web 登录 Cookie，Cookie 名
  `groot_web_session`，技能环境变量 `GROOT_SESSION` 承载其值），属于 Groot Web 界面使用，不是
  应用接口（`GET /web/health` 免认证，可用于健康检查）。
- **应用把 Groot 客户端封装在一层里**：业务代码不散落调 HTTP；鉴权头、`user`、超时、重试、SSE
  解析、错误信封映射统一在客户端层处理。

**关键术语**：

- `user`：终端用户标识（`[A-Za-z0-9_-]`，长度 1..64）。API Key 调用必填，用于会话归属隔离；
  必须由应用根据登录态映射生成，不能直接信任前端传值。
- `session_id`：Groot 生成的会话 ID，随响应/SSE chunk 返回，应用持久化并在续聊时回传。
- `chat_id`（接口里的 `cid`）：一次对话请求的 ID，即响应/SSE chunk 的 `id`，用于查详情、执行
  树与停止生成。
- `agent_name`：可选，指定 Groot 上已部署的 Agent；不传用默认 Agent。

## 2. 架构设计与能力选型

### 2.1 能力选型决策表

设计阶段先按场景选能力，避免“什么都想在应用里做”或“什么都想在 Groot 里做”：

| 需求场景 | 首选方案 | 说明 |
|---|---|---|
| 简单单轮/多轮对话 | `POST /chat/completions`，不传 `agent_name` | 用默认 Agent；流式透传 SSE |
| 固定人设、特定流程、专用工具 | Groot 专属 Agent（`agent_name`） | 应用架构确定后走 Agent 场景开发/部署 |
| 只是一条流程规则或提示词 | 请求 `messages` 里的 `system` 消息 | 不必新建 Agent；`system` 消息空行拼接为系统提示 |
| 需要读写外部系统/内部服务 | Groot 通用 MCP（`agents/<agent>/mcp/<name>.json`） | 走 Agent 场景；应用不需要自己封装工具给 Groot |
| 需要 Groot 侧对外提供自定义 HTTP 接口 | Groot 插件（Python） | 走插件场景；Groot 托管在 `/plugins/<插件名>` |
| 每次请求独立、不带历史 | `no_history: true` | 用于分类、摘要、抽取等无状态调用 |
| 图片理解 / 语音转文字 / 文字转语音 | `/image/understanding`、`/audio/transcriptions`、`/audio/speech` | 见 4.6；也可在对话消息里带图片/音频片段 |
| 应用自己已经有多轮历史 | `messages` 传入上下文 + `no_history: true` 或 `session_id` 续聊 | 选一种，别同时既带完整历史又续聊导致重复 |
| 需要限制本轮工具/委派 | 请求里 `tools: []` 或 `tool_choice: "none"` | 关闭 Groot 侧 MCP 工具、`call_agent` 与 Skill 中间件 |

### 2.2 设计文档必写的「Groot 集成设计」小节

应用设计与架构阶段，设计文档（`docs/superpowers/specs/`）里必须有一节「Groot 集成设计」，逐条
写结论：

1. Groot 承担哪些 AI 能力、应用承担哪些业务（第 1 节职责边界）。
2. 推荐架构图与调用层位置（前端 → 应用后端 → Groot），`GROOT_API_KEY` 保管方式，前端不持有。
3. 配置项：`GROOT_URL`、`GROOT_API_KEY`、默认模型/Agent、超时、重试、流式开关在各环境如何取值。
4. 接口选型：对话/流式/多模态/有状态或无状态分别用哪些接口，是否需要 `agent_name` 或 system 消息
   （按 2.1 决策表）。
5. 会话策略：`session_id` 存哪、何时新建/续聊/删除/重命名，应用用户与 Groot `user` 的映射规则。
6. 流式方案：后端如何转发 Groot SSE 给前端，客户端取消如何触发停止生成。
7. 错误映射与降级：错误信封如何映射成业务错误，Groot 不可用/超时/429 时应用的表现。
8. 安全与合规：Key 管理、日志脱敏、历史与附件数据的保留/删除策略。
9. 测试与验收：如何测（假 Groot / 契约测试 / 真实联调）与第 9.2 节验收清单。
10. 是否需要专属 Groot Agent/插件及其配置（架构确定后再进入 Agent/插件流程）。

### 2.3 架构设计检查清单

设计与架构阶段逐条确认：

1. Groot 承担哪些 AI 能力（对话/Agent/会话/工具/语音/图片），应用自己承担哪些业务。
2. 应用后端调用层位置与 `GROOT_API_KEY` 保管方式（环境变量/密钥管理），前端不接触 Key。
3. Groot 地址（`GROOT_URL`）可配置化，开发/测试/生产如何取值。
4. 流式如何透传（前端是 SSE/WebSocket 还是轮询；后端如何转发 Groot SSE 并处理取消）。
5. 会话 ID 持久化与用户隔离（存哪、何时新建/续聊/删除）。
6. 用默认 Agent 还是指定 `agent_name`；是否需要按业务场景区分多个 Agent。
7. 错误映射与降级（Groot 不可用、上游模型失败、限流时应用怎么表现）。
8. 健康检查（`/web/health`）与启动自检（`/models` 是否可用）。
9. 是否需要专属 Groot Agent/插件：应用架构确定后，再按 Agent/插件场景开发，并把 Agent 名、
   插件路径、权限写进应用配置。
10. 消息与附件大小上限、超时、重试策略是否满足业务。

## 3. 配置与凭证

- 工作区配置在 `.groot-dev.yaml`：`GROOT_URL`（默认 `http://localhost:8080`，不带结尾斜杠）、
  `GROOT_API_KEY`（Groot Web 界面「设置 → API Keys」创建）、`GROOT_HOME`。
- 在应用工作区根执行 `eval "$(./gd env)"` 后，`GROOT_URL`、`GROOT_API_KEY`、`GROOT_HOME` 在
  shell 可用，可用于手工验证；应用代码里不要依赖 `./gd`，而是读取自己的配置/环境变量。
- 手工核对连通性：

  ```bash
  eval "$(./gd env)"
  curl -s "$GROOT_URL/web/health"                          # 免认证健康检查
  curl -s -H "Authorization: Bearer $GROOT_API_KEY" "$GROOT_URL/models"
  ```

**应用侧配置项清单**（设计文档与应用配置都建议显式列出，不写死）：

| 配置项 | 说明 | 默认/示例 |
|---|---|---|
| `GROOT_URL` | Groot 服务地址，不带结尾斜杠 | 开发：`.groot-dev.yaml` 的 `GROOT_URL` |
| `GROOT_API_KEY` | Groot API Key，仅服务端持有 | 由密钥管理/环境变量注入，不入库不入仓库 |
| 默认模型 | 对话不传 `model` 时的模型名 | 留空用 Groot 默认模型；可用 `/models` 校验 |
| 默认 Agent | 对话传 `agent_name` 的值 | 留空用 Groot 默认 Agent |
| 请求超时 | 单次 Groot 调用的连接/读取超时 | 非流式大于模型生成时间；流式设空闲超时 |
| 重试策略 | 429 退避、5xx/`upstream_error` 是否重试 | 只对幂等场景重试；对话流式一般重试请求发起，不重放已流式输出 |
| 流式开关 | 前端是否使用 SSE | 默认开启；不支持流式时退化为非流式 |
| `user` 映射 | 应用登录用户 → Groot `user` | 稳定、唯一、只含 `[A-Za-z0-9_-]`，长度 1..64 |

**API Key 权限点**：在 Groot Web 界面「设置 → API Key」创建 Key 时需绑定租户并勾选权限点
（`chat`/`status`/`detail`/`history`/`session`/`delete`/`all`），API Key 调用会按路径校验权限，缺
权限返回 403 `insufficient_permissions`。各接口所需权限：

| 权限点 | 覆盖接口 |
|---|---|
| `chat` | `POST /chat/completions`、`GET /models`、`POST /audio/transcriptions`、`POST /audio/speech`、`POST /image/understanding`、`POST /chat/:sid/:cid/stop` |
| `status` | `GET /chat/status/:sid` |
| `detail` | `GET /chat/:sid`、`GET /chat/:sid/:cid`、`GET /chat/:sid/:cid/executions` |
| `history` | `GET /sess/history` |
| `session` | `GET /sess/:sid`、`PATCH /sess/:sid`、`GET /sess/search` |
| `delete` | `DELETE /sess/:sid` |
| `all` | 全部接口 |

集成阶段可先给 `all`，上线按最小权限组合（例如只用对话+会话就给 `chat`+`session`+`history`+
`detail`+`status`，需要删除再加 `delete`）；修改权限后重启 Groot 生效。

**多环境与密钥管理**：

- 开发/测试/生产使用各自的 `GROOT_URL` 与独立的 `GROOT_API_KEY`，按应用分别创建 Key，便于
  限流隔离与吊销；不要把同一把 Key 提交到仓库或打包进前端。
- `GROOT_API_KEY` 不写进仓库文件、前端代码、日志、示例或对话记录；文档只写变量名与获取途径。
- 应用后端到 Groot 的调用若跨主机，使用 HTTPS/内网可信链路；Key 定期轮换。

## 4. 接口参考（API Key 鉴权、计入限流）

**路径不带 `/v1` 前缀**：Groot 对外路径是 `$GROOT_URL/chat/completions`、`$GROOT_URL/models`
等，不要用 OpenAI SDK 默认拼接的 `/v1/...`，否则 404。鉴权头 `Authorization: Bearer <GROOT_API_KEY>`。

**`user` 的必填范围**：`POST /chat/completions` 与会话/对话类接口（`/sess/*`、`/chat/*`）必须
携带 `user`；`GET /models`、`/audio/*`、`/image/understanding` **不要求 `user`**。API Key 只绑定
租户、不绑定用户，归属校验需要用户标识；格式 `[A-Za-z0-9_-]`、长度 1..64。`POST /chat/completions`
用请求体 `user`（未传时回落到请求头 `user`）；会话与对话类接口用请求头 `user`。缺失或非法返回
400 `invalid_request`（`param: "user"`）。

### 4.1 模型列表

`GET /models`，OpenAI 列表格式，只列已启用模型：

```json
{"object": "list", "data": [{"id": "model-name", "object": "model", "created": 1700000000, "owned_by": "groot"}]}
```

### 4.2 对话：`POST /chat/completions`

OpenAI 兼容的请求体，Groot 扩展字段：

| 字段 | 说明 |
|---|---|
| `messages` | 必需；`system`/`user`/`assistant`，最后一条必须是 `user`；仅 `user` 的 `content` 支持内容片段数组（见下方“多模态片段”） |
| `model` | 可选；解析优先级：请求 `model` > Agent 的 `agent.md` 配置的模型 > 系统默认模型 |
| `stream` | 是否流式返回 |
| `stream_options` | `{"include_usage": true}` 时流式末尾下发 usage chunk |
| `session_id` | 续聊会话 ID（Groot 生成）；不存在或不属于当前调用者时静默新建会话 |
| `no_history` | 只关闭上下文读取：本轮仍归入传入的 `session_id`、轮次照常累加并落库；无状态调用不要传 `session_id` |
| `agent_name` | 指定 Groot Agent；不传用默认 Agent；不存在返回 400 `unknown_agent` |
| `user` | API Key 调用时**必填**；请求体 `user`，未传时回落到请求头 `user`；格式 `[A-Za-z0-9_-]`，长度 1..64；用于会话归属隔离，不同用户不共用会话。缺失或非法返回 400 `invalid_request`（`param: "user"`） |

多模态片段（仅 `user` 消息的 `content` 数组）：`{"type":"text","text":"..."}`；
`{"type":"image_url","image_url":{"url":"..."}}`；`{"type":"input_audio","input_audio":{"data":"...","format":"wav|mp3"}}`；
`{"type":"file","file":{"filename":"...","file_data":"..."}}`。约束：`image_url.url` 与
`file.file_data` 必须是 data URL `data:<mime>;base64,<payload>`（传 http(s) URL 返回 400）；
`file` 只接受文本类 MIME（否则 400 `unsupported_file_type`）；`input_audio.format` 仅支持
`wav`/`mp3`；其他片段类型（含 `video_url`）返回 400 `unsupported_type`；非末条 `user` 消息的
片段数组只取文本进入历史，图片/音频只对最后一条 `user` 生效。

采样参数（`temperature`、`top_p`、`max_tokens`、`stop`、`seed`、`presence_penalty`、
`frequency_penalty`、`response_format`、`logprobs` 等）接受但被忽略：采样由 Groot 模型配置决定。
`n` 只接受缺省或 `1`（单候选）。`tools` 非空自定义工具列表不生效；`tools: []`（空数组）或
`tool_choice: "none"` 会关闭本轮 Groot 侧工具（MCP 工具、`call_agent`、Skill 中间件）。

请求示例：

```json
{
  "model": "model-name",
  "agent_name": "my-agent",
  "session_id": "",
  "user": "app-user-123",
  "messages": [{"role": "user", "content": "帮我总结这段文字……"}],
  "stream": true,
  "stream_options": {"include_usage": true}
}
```

### 4.3 非流式响应

OpenAI `chat.completion` 对象，扩展字段 `session_id`：

```json
{"id": "chat-xxx", "object": "chat.completion", "created": 1700000000, "model": "model-name",
 "session_id": "sid-xxx", "choices": [{"index": 0,
   "message": {"role": "assistant", "content": "你好"},
   "finish_reason": "stop"}],
 "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}
```

`choices[0].finish_reason` 为 `stop`/`error` 等；`reasoning_content` 为可选字段（推理模型，无值时
字段省略，不是 `null`）。
执行失败或被取消时 HTTP 仍为 200，`finish_reason` 为 `"error"`：失败时
`choices[0].message.error`（`{message, code}`）有值，`content` 可能为空或固定提示文案；**取消**
（客户端断开/调用 stop）时 `message.error` 可能缺省（仅 `finish_reason: "error"`）。应用要按
`finish_reason` 判定失败，再结合自身取消状态区分取消与失败。

### 4.4 流式响应

`text/event-stream`（SSE），每行 `data: <JSON>`，流以 `data: [DONE]` 结束（`[DONE]` 不是 JSON，
不要直接解析）；chunk 为 `chat.completion.chunk` 外层结构（`id`/`object`/`created`/`model`/
扩展字段 `session_id`/`choices[].delta`/`choices[].finish_reason`/`usage`）。
`stream_options.include_usage=true` 时末尾额外一个 usage chunk。运行期错误以终态错误事件下发：
`data: {"error":{"message":...,"type":"api_error","param":null,"code":"..."}}`，其后紧跟
`data: [DONE]`；此时 `error.code` 取终止类错误码（如 `execution_error`、`llm_unavailable`、
`context_length_exceeded`、`max_iterations_exceeded`、`agent_unavailable` 等，不是 HTTP 错误码），
错误事件之后可能先出现 usage chunk（`include_usage=true` 且已消耗 token）再出现 `data: [DONE]`，
不要假设错误事件下一行必是 `[DONE]`。**取消**（客户端断开/stop）不写错误事件，直接以可选 usage
chunk 与 `data: [DONE]` 结束。调用方按 `error` 字段结束本轮并保留已收到内容，不要把它当正文拼进
结果；没有 `error` 事件且 `finish_reason: "error"` 时按取消处理。

```text
data: {"id":"...","object":"chat.completion.chunk","created":1700000000,"model":"model-name","session_id":"sid-xxx","choices":[{"index":0,"delta":{"role":"assistant","content":"你"},"finish_reason":null}],"usage":null}
data: {"id":"...","object":"chat.completion.chunk",...,"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"usage":null}
data: [DONE]
```

`session_id` 由 Groot 生成并随响应对象、SSE chunk 返回（`session_id` 为项目扩展字段），应用要
自己持久化，并在后续请求中回传以续聊。服务端主动发起对话前校验失败时，可能直接返回非流式 JSON
错误（HTTP 4xx 错误信封），应用要先看 `Content-Type` 再决定按 JSON 还是 SSE 解析。

### 4.5 会话与对话接口

**共同前置**：本节接口（API Key 调用）都必须带 `Authorization: Bearer <GROOT_API_KEY>` 与请求头
`user`（不是请求体，`[A-Za-z0-9_-]`，长度 1..64）；`user` 缺失或非法返回 400 `invalid_request`
（`param: "user"`）；API Key 未绑定租户返回 403 `tenant_not_bound`。归属按“API Key 租户 + `user`”
判定，同一用户的所有请求用同一个 `user`。除 `/chat/status/:sid` 外，他租户/他用户的会话与不存在
的会话统一返回 404 `session_not_found`，不区分两者。

**会话接口**

1. `GET /sess/history?limit=20&offset=0`：会话列表，按最后活跃倒序。`limit` 默认 20（有效范围
   1..100，越界或非法回落 20）；`offset` 默认 0（负数或非法回落 0）。

   ```json
   {"status": "success", "total": 42, "limit": 20, "offset": 0,
    "sessions": [{"session_id": "sid-xxx", "title": "会话标题", "created_at": "2026-01-01T08:00:00Z",
                  "round_count": 3, "last_active_at": "2026-01-01T08:05:00Z", "path": "..."}]}
   ```

2. `GET /sess/:sid`：会话信息与历史。

   ```json
   {"status": "success", "session_id": "sid-xxx",
    "session": {"session_id": "sid-xxx", "title": "会话标题", "created_at": "2026-01-01T08:00:00Z",
                "round_count": 3, "path": "...", "last_active_at": "2026-01-01T08:05:00Z"},
    "history": {"session_id": "sid-xxx", "created_at": "2026-01-01T08:00:00Z",
                "messages": [{"round": 1, "chat_id": "chat-xxx", "timestamp": "2026-01-01T08:01:00Z",
                              "instruction": "用户输入", "result": "助手回复", "status": "completed",
                              "duration": 3, "duration_ms": 3000, "steps_count": 2,
                              "agent_name": "my-agent", "parent_chat_id": "", "model": "model-name",
                              "prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150,
                              "error": null}]}}
   ```

   `messages` **仅包含已完成**的主 Agent 顶层轮次（`status=completed` 且 `parent_chat_id` 为空），
   失败/取消的轮次不会出现在这里；要查失败/取消记录，用已知 `chat_id` 调 `GET /chat/:sid/:cid`。
   `agent_name` 可缺省，`error` 为 `{"code","message"}` 或 `null`，`timestamp` 为 ISO 时间；字段
   含义与 4.3 的 token 用量一致。

3. `PATCH /sess/:sid`：重命名会话。请求体 `{"title": "新标题"}`；`title` 去首尾空白后长度 1..100
   个字符，否则 400 `invalid_request`（`param: "title"`）。返回
   `{"status": "success", "session_id": "sid-xxx", "title": "新标题"}`；只改标题，不影响列表排序。

4. `DELETE /sess/:sid`：删除会话。若本机有活跃对话会先取消并等待退出（约 10 秒超时），超时返回
   409 `chat_still_running`，可稍后重试；成功返回 `{"status": "success", "session_id": "sid-xxx"}`。

5. `GET /sess/search?q=<关键词>&limit=20`：在历史对话轮次（主 Agent 已完成轮次）的 `instruction`/
   `result` 中模糊搜索。`q` 为空直接返回 `{"status": "success", "results": []}`（不校验 `user` 与
   归属）；`limit` 仅接受 1..50，超过 50 或非法回落默认 20（不封顶）。

   ```json
   {"status": "success",
    "results": [{"session_id": "sid-xxx", "chat_id": "chat-xxx", "round": 1, "title": "会话标题",
                 "snippet": "……关键词前后的摘要……", "matched_field": "instruction",
                 "timestamp": 1767254460000}]}
   ```

   `matched_field` 为 `instruction` 或 `result`，`timestamp` 为该轮开始时间（毫秒）。

**对话接口**

6. `GET /chat/status/:sid`：查询会话是否有活跃对话。空闲时 HTTP 200：
   `{"status": "idle", "session_id": "sid-xxx", "round_count": 3, "last_message": {"round": 3, "chat_id": "chat-xxx", "status": "completed", "duration": 3}, "chat": null}`；
   会话不存在或非本人时同样返回 200 `idle`（`round_count: 0`、`last_message: null`），不返回 404。
   有活跃对话时：`{"status": "success", "session_id": "sid-xxx", "chat": {"chat_id": "chat-xxx", "status": "...", "started_at": "2026-01-01T08:05:00Z", "elapsed_time": "12s", "round": 4, "progress": {...}}}`。

7. `GET /chat/:sid`：最近一次**已完成**的顶层对话详情（与历史同样的过滤条件，失败/取消的轮次
   不算）。`{"status": "success", "session_id": "sid-xxx", "chat": {...}|null}`，无记录时 `chat`
   为 `null`。

8. `GET /chat/:sid/:cid`：指定一次对话记录（`cid` 即 `/chat/completions` 响应对象或流式 chunk
   的 `id`）。`{"status": "success", "session_id": "sid-xxx", "chat": {...}}`，`chat` 含
   `chat_id`/`round`/`instruction`/`result`/`status`/`duration_ms`/`steps`/`agent_name`/`model`/
   `prompt_tokens`/`completion_tokens`/`total_tokens`/`error` 等。记录不存在返回 404 `task_not_found`。

9. `GET /chat/:sid/:cid/executions`：一次顶层请求的整棵委派树及 token 合计。`cid` 必须是顶层记录
   的 `chat_id`，传子记录返回 404 `task_not_found`。返回
   `{"status": "success", "session_id": "sid-xxx", "executions": [{...}, ...], "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150}}`；
   无委派记录时 `executions` 只含自身一条。

10. `POST /chat/:sid/:cid/stop`：中止正在生成的对话（请求头 `user` 必填，无请求体）。本地命中
    200：`{"status": "success", "session_id": "sid-xxx", "chat_id": "chat-xxx", "message": "对话已请求中止"}`；
    已广播到集群其他节点 202：`{"status": "accepted", "session_id": "sid-xxx", "chat_id": "chat-xxx", "message": "中止请求已广播到集群"}`；
    该对话未在执行 409 `chat_still_running`（注意：stop 的 409 表示“未在执行”，收到后应视为本轮
    已结束，不要重试 stop；与删除会话时“仍在执行”的 409 语义相反）。

### 4.6 多模态接口与插件代理

**`POST /audio/transcriptions`**（语音转文字）：`multipart/form-data`。字段 `file`（必需，音频
文件；扩展名支持 `.webm`、`.mp3`、`.mp4`、`.mpeg`、`.mpga`、`.m4a`、`.wav`、`.ogg`、`.flac`），
可选表单字段 `model`（不传用默认 ASR 模型）、`language`、`prompt`、`response_format`
（`json`/`text`/`srt`/`verbose_json`/`vtt`，缺省 `json`）、`temperature`、
`timestamp_granularities[]`。大小受 Groot 附件配置上限约束（超限 413 `file_too_large`）。成功时
原样转发上游响应（`Content-Type` 随 `response_format` 变化，可能不是 JSON）；失败按错误信封
返回或 502 `upstream_error`。

**`POST /audio/speech`**（文字转语音）：JSON 请求体，字段 `input`（必需，去空白后非空、最多 4096
字符）、`voice`（必需，对外接口不提供默认音色，≤64 字符）、`model`（可选，不传用默认 TTS 模型）、
`language`（≤16 字符）、`instructions`（≤500 字符）、`response_format`（`mp3`/`opus`/`aac`/
`flac`/`wav`/`pcm`）、`speed`。成功时返回**音频二进制流**（`Content-Type` 随格式），不是 JSON，
应用按二进制响应处理。

**`POST /image/understanding`**（图片理解）：JSON 请求体
`{"instruction": "...", "model": "model-name", "attachments": [{"type": "image", "name": "a.png", "content": "<base64>"}]}`。
`attachments` 必须恰好 1 张、`type` 为 `image`、`content` 为纯 base64（不带 `data:` 前缀；支持
png/jpeg/webp/gif/bmp）；`instruction` 缺省用 Groot 默认描述指令；`model` 不传用默认视觉模型。
返回 `{"text": "...", "model": "...", "usage": {"prompt_tokens": ..., "completion_tokens": ..., "total_tokens": ...}}`
（`usage` 可能缺省）。

**`/plugins/<插件名>`**：Groot 托管插件的代理，任意方法，权限由 Groot 侧 `plugin.yaml` 控制；
插件路径不属于应用集成阶段的默认方案（需要时先走插件场景开发/发布，再由 Groot 配置权限）。

### 4.7 OpenAI SDK 兼容说明

Groot 的 `/chat/completions`、`/models` 与 OpenAI 兼容，但使用 SDK 时注意：

- **base URL 指向 `$GROOT_URL` 本身，不带 `/v1`**：把 SDK 的 `base_url`/`baseURL` 设为
  `GROOT_URL`（不要用默认的 `.../v1`），否则请求路径变成 `/v1/chat/completions` 返回 404。
- `api_key` 设为 `GROOT_API_KEY`。
- **扩展字段通过 SDK 的附加字段传入**：`user`、`session_id`、`agent_name`、`no_history` 不在
  OpenAI 标准字段里，用 SDK 的 `extra_body`（Python）或等价机制传递；`user` 是必填项。
- 流式沿用 OpenAI `stream` 语义，`data: [DONE]` 结束；错误信封同为 OpenAI 格式。
- 不要依赖 SDK 侧参数生效：`temperature`/`top_p`/`max_tokens`/`n`（只能 1）/`response_format`/
  `logprobs`/自定义 `tools` 在 Groot 侧被忽略或不生效，模型与采样由 Groot 配置决定；工具由 Agent
  侧 MCP 配置，请求可用 `tools: []`/`tool_choice: "none"` 关闭。
- 如果所用 SDK 无法去掉 `/v1` 或无法传扩展字段，直接使用 HTTP 客户端（见第 12 节 curl 示例）或
  在应用后端封装一层 Groot 客户端。

## 5. 错误格式与错误映射

所有接口的业务错误统一为 OpenAI 错误信封：

```json
{"error": {"message": "……", "type": "invalid_request_error", "param": "messages", "code": "invalid_request"}}
```

`param`、`code` 无值时为 `null`。常见 `type`：`invalid_request_error`、`authentication_error`、
`permission_error`、`rate_limit_error`、`api_error`。常见 `code` 与建议处理：

| code | HTTP | 含义 | 应用侧建议 |
|---|---|---|---|
| `invalid_request` | 400 | 请求校验失败（含缺少/非法 `user`） | 修请求/配置，不重试 |
| `unsupported_type` / `unsupported_file_type` | 400 | 不支持的片段/文件类型 | 校验附件类型与 MIME |
| `model_not_found` | 400 | 模型名错误、未启用或无默认模型（仅 Web 管理面 `/web/models` 返回 404） | 修配置，查 `/models` |
| `unknown_agent` | 400 | `agent_name` 不存在 | 修配置，确认已部署并重启 |
| `invalid_api_key` | 401 | Key 无效/未带 | 修凭证 |
| `insufficient_permissions` / `tenant_not_bound` | 403 | 权限不足 / API Key 未绑定租户 | 修 Key 配置 |
| `session_not_found` / `task_not_found` | 404 | 会话/对话记录不存在（他人会话也返回 404） | 提示或重建会话 |
| `chat_limit_exceeded` / `chat_still_running` | 409 | 同会话已有对话执行中 / 删除时会话仍在执行 | 按会话串行化、稍后重试 |
| `file_too_large` | 413 | 请求体/附件超上限 | 拒绝并提示大小上限 |
| `rate_limit_exceeded` | 429 | 触发限流（按 API Key 维度分桶，未认证按客户端 IP，另有全局限制） | 指数退避重试 |
| `client_closed_request` | 499 | 调用方已断开 | 无需处理 |
| `internal_error` / `upstream_error` | 500 / 502 | 服务内部错误 / 上游模型失败 | 可重试或降级提示 |
| `plugin_unavailable` | 503 | 插件不可用 | 稍后重试/降级 |

应用侧映射建议：把信封 `error.type`/`error.code` 映射成自己的业务错误（如 401/403 提示配置问题、
400 校验/配置错误、429 退避重试、5xx/`upstream_error` 降级重试、流式中的 `error` 事件按失败
结束本轮并保留已收到内容）；不要只看 HTTP 状态码：执行失败在非流式响应里是 HTTP 200 +
`finish_reason: "error"`，在流式响应里是 SSE 错误事件 + `data: [DONE]`。原始 `message` 面向
开发排查，应用面向前端用户的提示建议按 `code` 自行映射，不直接透传内部错误原文。

## 6. 会话、状态与并发设计

**`session_id` 生命周期**（`session_id` 与 `chat_id` 形如 `YYYYMMDDHHMMSSmmm_xxxx`，不要按固定
前缀或长度做格式校验）：

```text
首次调用（不传 session_id）
  → Groot 新建会话，响应/SSE chunk 返回新的 session_id（应用必须保存）
续聊（回传上次的 session_id）
  → 归属一致则继续同一会话，响应返回同一 session_id
  → 若 session_id 不存在/已被删除/不属于当前 user：Groot 静默新建会话并返回新的 session_id
     （不报 404）。应用每次都要用响应里的 session_id 覆盖本地值，避免“以为在续聊、其实已新开”。
删除会话 → DELETE /sess/:sid；删除后应清掉应用本地映射
```

**应用侧数据模型建议**（应用自己持久化，不要只依赖 Groot 历史查询）：

- `app_session(id, user_id, groot_session_id, title, created_at, updated_at)`：一次应用会话对应
  一个 Groot `session_id`。
- `app_message(id, app_session_id, chat_id, role, content, prompt_tokens, completion_tokens,
  total_tokens, created_at)`：`chat_id` 用于后续查详情/停止/执行树。
- 应用用户 → Groot `user` 的映射：由应用登录态推导（如内部用户 ID 的稳定编码），保证
  `[A-Za-z0-9_-]` 且长度 1..64；不要直接采用前端传入的任意字符串，也不要多个用户共用同一 `user`
  （会话归属按租户 + `user` 隔离，共用会互相看到/覆盖会话）。

**无状态调用**：每次独立请求（分类、摘要、抽取）用 `no_history: true`，不传 `session_id`。

**多轮历史的两种方式选一种**：

- 方式 A（推荐）：首次不传 `session_id`，后续回传 `session_id` 由 Groot 管理历史，应用只保存
  `session_id` 与展示用消息。
- 方式 B：应用自己保存完整历史并在 `messages` 里传入，同时 `no_history: true`。
- 不要既传完整历史又期望 Groot 续聊叠加，避免上下文重复；`system` 消息会被 Groot 拼接为系统提示，
  不进入历史。

**并发约束**：同一会话同时只允许一个对话在执行；重复请求返回 409 `chat_limit_exceeded`。应用按
会话串行化（前端按钮禁用/后端队列/加锁），或在收到 409 时提示“上一条还在生成”；删除正在执行的
会话可能返回 409 `chat_still_running`，应先 `stop` 再删或提示稍后重试。

**数据与隐私**：Groot 侧会保存会话与对话记录（表 `memory_sessions`/`memory_chats`）用于续聊与
查询；应用删除业务会话时应同时调 `DELETE /sess/:sid` 或保留策略对齐；不要把密钥、密码等敏感信息
放进 `messages`/附件；日志中不记录完整用户输入/输出（按合规要求裁剪或脱敏）。附件内容（图片/
音频/文件）在多模态调用时以 base64 进入当次请求体（请求体上限 200 MiB），不会写入对话历史；
对话历史只保存文本指令与结果。

## 7. 流式端到端设计

```text
前端 ──(POST /api/chat)──▶ 应用后端 ──(POST /chat/completions stream=true)──▶ Groot
   ◀── SSE chunk/事件 ──      ◀── SSE chunk/错误/[DONE] ──
```

- **后端透传**：应用后端读取 Groot 的 SSE（按行/按 `data:` 解析，注意 chunk 可能跨网络包拆分），
  把 `choices[0].delta`（首块含 `role: "assistant"`，正文在 `content`，推理模型可能有
  `reasoning_content`，还可能带 `tool_calls`/工具结果）、`finish_reason`、错误事件转发给前端
  （可直接 SSE 透传，也可转换为前端协议如 NDJSON/WebSocket 消息）；委派执行时 chunk 还可能带
  `agent_name`/`chat_id`/`parent_chat_id`。解析器遇到未知 delta 字段应忽略而不是报错；
  `data: [DONE]` 表示结束，不要当 JSON 解析。
- **前端/后端接收 `session_id`**：SSE chunk 携带 `session_id`；首个 chunk 拿到后就落库，避免
  中途断开后丢失映射。
- **客户端取消**：前端断开/点“停止”时，后端应中止对 Groot 的请求并调用
  `POST /chat/:sid/:cid/stop`（`cid` 取自 SSE chunk 的 `id`，`sid` 取自 `session_id`，请求头
  `user`），停止后把已生成内容落库并标记为 cancelled。
- **错误与半截流**：SSE 中的 `{"error":{...}}` 是终态错误事件（`type` 为 `api_error`，`code` 为
  终止类错误码如 `execution_error`/`llm_unavailable`/`context_length_exceeded`/
  `max_iterations_exceeded`/`agent_unavailable`），之后是 `[DONE]`；后端应保留已收到内容、把本
  轮标记失败并向前端下发错误事件，不要伪装成正常完成。HTTP 4xx/5xx 阶段（尚未开始流式）按 JSON
  错误信封处理。
- **超时**：流式场景设置空闲超时（长时间无 chunk）而不是总时长超时；超时后中止并调用 `stop`。
- **usage**：`stream_options.include_usage=true` 可在最后一个 usage chunk 拿到 token 用量，用于
  应用侧计量/限流核算。
- **降级**：前端不支持 SSE 或网关禁止长连接时，退化为 `stream: false` 一次性返回。

## 8. 安全、可观测性与运维

- **凭证**：`GROOT_API_KEY` 仅服务端，按环境/应用分别创建；不写仓库、不写前端、不打日志；泄露
  立即在 Groot Web 界面吊销重建。
- **应用自己的鉴权**：Groot API Key 是服务级凭证，不是终端用户登录态；应用仍需自己的登录鉴权，
  由后端校验登录态后推导 `user` 再调 Groot。
- **出站安全**：`GROOT_URL` 只来自服务端配置，不让前端/用户输入决定；跨主机走 HTTPS/内网。
- **可观测性**：每次调用记录请求 ID、`session_id`、`chat_id`、`user`（可脱敏）、耗时、
  `finish_reason`、token 用量、错误 `code`；不记录 Key、完整请求头、完整敏感正文。可监控成功率、
  首 token 延迟、流式中断率、429/5xx 比例。
- **部署依赖**：Groot 是独立服务，应用启动时应自检 `GET /web/health`（含 `llm` 组件状态；可再做
  `GET /models` 校验鉴权/权限与模型清单，注意 `/models` 只列已启用模型、不检查上游 LLM 连通性），
  失败时记录告警并按设计降级；Groot 侧需先配好模型（默认模型）、Agent（若用
  `agent_name`）、API Key；`/web/health` 可查看 `version` 与各组件状态用于版本核对。
- **限流与重试**：429 做指数退避；5xx/`upstream_error` 按业务幂等性重试；对话已开始流式后不
  自动重放整轮请求，改为提示重试。

## 9. 测试、验收与排错

### 9.1 测试策略

- **单元/集成测试用假 Groot**：在应用测试里起一个假 Groot HTTP 服务（返回固定 `/models`、
  非流式响应、SSE 分片、错误信封、409/429），覆盖客户端层：鉴权头、`user` 传递、路径不带 `/v1`、
  SSE 解析（含 `[DONE]`、错误事件、跨包拆分）、错误映射、超时与停止。
- **SSE 夹具**：保存真实 Groot 的流式输出样例（chunk、usage、错误事件、`[DONE]`）作为回归夹具；
  夹具放在测试目录，不放真实密钥/真实用户内容。
- **契约/联调测试对真实 Groot**：在不依赖真实模型结果的用例里用 `no_history`+短输入验证连通、
  续聊（`session_id` 返回并可续）、会话列表/详情/重命名/搜索/删除、停止生成、错误信封（如缺
  `user` 的 400）；真实模型回答质量用人工或回归集验证。
- 测试中不提交真实 `GROOT_API_KEY`，用环境变量/测试配置注入。

### 9.2 验收清单

应用集成实现完成后逐项核对：

- [ ] 应用后端通过 `GROOT_URL` + `GROOT_API_KEY` 调用，前端不持有 Key，路径不带 `/v1`。
- [ ] 非流式对话成功，能拿到 `session_id`、`choices[0].message.content`、`usage`。
- [ ] 流式对话逐块收到内容，正确处理 `data: [DONE]`、usage chunk 与错误事件。
- [ ] 续聊：回传 `session_id` 能继续同一会话，并用响应里的 `session_id` 更新本地映射。
- [ ] 指定 `agent_name` 可用；不存在的 Agent 返回 400 `unknown_agent` 并被正确映射。
- [ ] 缺少 `user` 返回 400 `invalid_request`：应用始终传对（请求体 `user` / 请求头 `user`）。
- [ ] 会话接口：`GET /sess/history`、`GET /sess/:sid`、`PATCH /sess/:sid`、`GET /sess/search`、
      `DELETE /sess/:sid` 可用；他人/不存在会话返回 404（状态查询返回 idle）。
- [ ] 对话接口：`GET /chat/status/:sid`、`GET /chat/:sid`、`GET /chat/:sid/:cid`、
      `GET /chat/:sid/:cid/executions` 可用。
- [ ] 停止生成：客户端取消/停止按钮触发 `POST /chat/:sid/:cid/stop`，本轮标记 cancelled 并保留
      已生成内容。
- [ ] 同会话并发请求收到 409 `chat_limit_exceeded` 时应用有串行化/提示策略。
- [ ] 错误信封映射：401/403/400/404/409/413/429/5xx 都有对应业务提示与降级。
- [ ] 健康检查：启动自检 `/web/health`（及 `/models`），Groot 不可用时应用有明确表现。
- [ ] 多模态（如使用）：图片/文件/音频片段格式正确；`/audio/transcriptions`、
      `/audio/speech`、`/image/understanding` 可用；附件大小/类型超限被正确处理。
- [ ] 安全：Key 不在前端/仓库/日志；日志不含完整敏感内容；按环境区分 `GROOT_URL`/Key。
- [ ] 测试：假 Groot 单元测试覆盖上述关键路径，真实 Groot 联调通过。

### 9.3 排错速查

| 症状 | 常见原因 | 处理 |
|---|---|---|
| 404（HTML 或错误信封） | 路径带了 `/v1`，或 `GROOT_URL` 带结尾斜杠/错误 | 直接调 `$GROOT_URL/chat/completions`，核对 `GROOT_URL` |
| 400 `invalid_request`（param `user`） | 没传 `user`（请求体或请求头）或格式非法（超 64 / 含非法字符） | `/chat/completions` 传请求体 `user`；会话/对话接口传请求头 `user` |
| 401 `invalid_api_key` | Key 未带、写错、已吊销 | 核对 `Authorization: Bearer <GROOT_API_KEY>` 与 Groot Web 端 Key |
| 403 `tenant_not_bound` | API Key 未绑定租户 | 在 Groot Web 界面检查 API Key 绑定 |
| 400 `model_not_found` | `model` 写错或模型未启用/无默认模型 | `GET /models` 核对启用模型，或省略 `model` 用默认 |
| 400 `unknown_agent` | `agent_name` 不存在或未加载 | 确认 Agent 已通过 Groot 校验并重启加载 |
| 403 `insufficient_permissions` | API Key 未勾选该接口所需权限点 | 按 3 节权限点表补权限并重启 Groot |
| 400 `unsupported_file_type` / `unsupported_type` | 文件非文本 MIME / 片段类型不支持 | 按 4.2 约束调整；图片/文件用 base64 data URL |
| 400 `invalid_request`（messages） | 末条不是 `user`、角色不支持、`content` 形状不对、`n≠1` | 按 4.2 校验请求体 |
| 409 `chat_limit_exceeded` | 同会话已有对话执行中 | 按会话串行化或提示稍后 |
| 409 `chat_still_running` | 删除会话时已有对话在跑或停止广播未完成；stop 时表示该对话未在执行 | 删除：先 `stop` 或稍后重试；stop：视为已结束，不重试 |
| 413 `file_too_large` | 请求体/附件超过上限（200 MiB 或附件配置） | 压缩/拆分附件 |
| 429 `rate_limit_exceeded` | 触发限流 | 退避重试，检查 Key 维度与并发量 |
| 502 `upstream_error` | 上游模型不可用/报错 | 稍后重试或降级，核对 Groot 模型配置 |
| 流式无任何数据或中断 | 网关缓冲/超时、未用流式解析、请求未设 `stream: true` | 关闭代理缓冲、设空闲超时、按 `data:` 行解析 |
| SSE 解析报错 | 把 `data: [DONE]` 或空行当 JSON | 跳过 `[DONE]` 与注释行，只解析以 `data: ` 开头的 JSON |
| 流式里出现 `{"error":{...}}` | 运行期执行失败（`execution_error`/`llm_unavailable` 等） | 按错误事件结束本轮并保留已收到内容 |
| 续聊变成新会话 / 上下文丢失 | 回传的 `session_id` 不属于当前 `user` 或已删除；Groot 静默新建 | 每次用响应里的 `session_id` 覆盖本地值；同一会话用同一 `user` |
| 历史里看不到刚失败/取消的一轮 | `/sess/:sid` 的 `history.messages` 与 `/chat/:sid` 只返回已完成顶层轮次 | 用 `GET /chat/:sid/:cid` 按 `chat_id` 查具体记录 |
| 传了采样参数不生效 | Groot 忽略 `temperature`/`top_p`/`max_tokens` 等 | 在 Groot 模型配置里设置 |
| `/models` 或对话 401 但 Web 能看 | Web 用 Cookie（`GROOT_SESSION`），应用要用 API Key | 用 `GROOT_API_KEY`，不要混用 Web Cookie |

## 10. 与 Agent/插件开发的衔接

- 顺序：**先做应用集成设计（本文件）→ 应用架构确定 → 再按需开发 Groot Agent/插件**。应用
  集成阶段不执行 `./gd agent ...` / `./gd plugin ...` 的创建动作。
- **升级到专属 Agent 的信号**：需要固定人设/系统提示与多步流程、需要 Groot 侧工具（MCP）、需要
  多 Agent 委派、需要控制模型/上下文策略；此时按 `SKILL.md` 的 Agent 场景开发、部署、校验，然后
  在应用的 `/chat/completions` 请求里传 `agent_name`（并写进应用配置项“默认 Agent”）。
- **升级到插件的信号**：需要 Groot 侧对外提供新的 HTTP 接口、给 Agent 提供业务能力；按插件场景
  开发、发布，权限由用户在 `plugin.yaml` 配置，应用再按 Groot 约定调用 `/plugins/<插件名>`。
- 应用侧改动：新增配置项（`agent_name`/插件地址/权限）、更新设计文档的「Groot 集成设计」与验收
  清单、回归测试（`/web/health`、`/web/agents`、`/web/tools` 由 Groot 侧核对）。

## 11. 版本核对

- 先确认 `$GROOT_URL/web/health` 可达，并从返回中记录 Groot `version`。
- 接口细节有疑问时，读源码只读缓存（路径见 `config.md` 的 `GROOT_SOURCE_CACHE_DIR`）中的
  `README.md`、`internal/api/router.go` 与 `internal/api/handler/`、`internal/agent/sse.go`、
  `internal/api/errbody/`。
- 本文件与源码缓存或实际服务版本冲突时，以源码缓存和当前 `groot --version` 的实际行为为准。

## 12. curl 示例

以下命令在工作区根执行（`eval "$(./gd env)"` 后 `GROOT_URL`、`GROOT_API_KEY` 只在 shell 里可用；
应用代码读取自己的配置/环境变量）。`user` 是请求体字段或请求头，两处不要混用：

```bash
eval "$(./gd env)"

# 健康检查（免认证）与模型列表
curl -s "$GROOT_URL/web/health"
curl -s -H "Authorization: Bearer $GROOT_API_KEY" "$GROOT_URL/models"

# 非流式对话（路径不带 /v1；API Key 调用 user 必填）
curl -s -X POST "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user":"app-user-123","messages":[{"role":"user","content":"用一句话介绍 Groot"}]}'

# 流式对话（SSE；-N 关闭输出缓冲，stream_options 要 usage chunk）
curl -sN -X POST "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user":"app-user-123","stream":true,"stream_options":{"include_usage":true},"messages":[{"role":"user","content":"用一句话介绍 Groot"}]}'

# 续聊：把上一步响应对象或 SSE chunk 里的 session_id 回传
curl -s -X POST "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user":"app-user-123","session_id":"<session_id>","messages":[{"role":"user","content":"继续展开"}]}'

# 指定 Agent 与模型（agent_name 须已部署，否则 400 unknown_agent）
curl -s -X POST "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"user":"app-user-123","agent_name":"my-agent","model":"model-name","messages":[{"role":"user","content":"你好"}]}'

# 会话接口：请求头 user（不是请求体 user）
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/sess/history?limit=20&offset=0"
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/sess/<session_id>"
curl -s -X PATCH "$GROOT_URL/sess/<session_id>" \
  -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  -H "Content-Type: application/json" -d '{"title":"新标题"}'
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/sess/search?q=<关键词>&limit=20"
curl -s -X DELETE "$GROOT_URL/sess/<session_id>" \
  -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123"

# 对话接口：cid 即响应对象或 SSE chunk 里的 id；stop 需请求头 user
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/chat/status/<session_id>"
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/chat/<session_id>"
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/chat/<session_id>/<cid>"
curl -s -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123" \
  "$GROOT_URL/chat/<session_id>/<cid>/executions"
curl -s -X POST "$GROOT_URL/chat/<session_id>/<cid>/stop" \
  -H "Authorization: Bearer $GROOT_API_KEY" -H "user: app-user-123"

# 图片理解（attachments.content 为纯 base64，不带 data: 前缀）
curl -s -X POST "$GROOT_URL/image/understanding" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"instruction":"描述图片","attachments":[{"type":"image","name":"a.png","content":"<base64>"}]}'

# 语音合成（返回音频二进制，用 -o 保存；voice 必填）
curl -s -X POST "$GROOT_URL/audio/speech" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"input":"你好","voice":"<voice>","response_format":"mp3"}' -o out.mp3

# 语音转文字（multipart 表单）
curl -s -X POST "$GROOT_URL/audio/transcriptions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -F "file=@audio.wav" -F "response_format=json"
```
