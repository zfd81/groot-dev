# 应用集成（用 Groot 开发 AI 应用）

本文件是**应用集成**场景的参考：当用户要新建或设计一个 AI 应用，并说“我要使用 Groot / 用 Groot 做
AI 端 / 接入 Groot”时，在**应用建立前、设计与架构阶段**读本文件，把 Groot 作为应用的 AI 端纳入
方案。应用集成不是插件/Agent 开发：本阶段只做设计与架构引入，不创建 Agent 或插件；应用架构
确定后若需要专属 Agent/插件，再按 `SKILL.md` 的 Agent/插件场景开发。

## 1. Groot 是什么、什么时候在应用架构里引入

Groot 是 AI 应用的服务端：统一接入模型、编排 Agent 与 Skill、管理会话与历史、提供工具/MCP、
托管插件，以及语音与图片能力。应用不必自己直连各家模型、也不在应用里重写模型调度与对话历史，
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

原则：

- **AI 端直接使用 Groot**：应用后端调用 Groot 的 `POST /chat/completions` 等接口获取模型与
  Agent 能力，不自行直连模型厂商、不重写会话与工具调度。
- **API Key 只在服务端**：前端不持有 `GROOT_API_KEY`（下放会泄露）；前端经应用后端间接调用
  Groot。
- **Groot 地址可配置**：应用配置里把 Groot 地址做成环境变量/配置项，本机开发默认取工作区
  `.groot-dev.yaml` 的 `GROOT_URL`。
- 应用只使用 API Key 鉴权的业务接口；`/web/*` 是管理面（Web 登录 Cookie，Cookie 名
  `groot_web_session`，技能环境变量 `GROOT_SESSION` 承载其值），属于 Groot Web 界面使用，不是
  应用接口。

## 2. 地址与凭证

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

- 安全：`GROOT_API_KEY` 不写进仓库文件、前端代码、日志、示例或对话记录；文档只写变量名与
  获取途径。应用后端到 Groot 的调用若跨主机，使用 HTTPS/内网可信链路。

## 3. 对外接口清单（API Key 鉴权、计入限流）

**路径不带 `/v1` 前缀**：Groot 对外路径是 `$GROOT_URL/chat/completions`、`$GROOT_URL/models`
等，不要用 OpenAI SDK 默认拼接的 `/v1/...`，否则 404。鉴权头 `Authorization: Bearer <GROOT_API_KEY>`。

**API Key 调用必须携带 `user`**：API Key 只绑定租户、不绑定用户，归属校验需要用户标识。格式
`[A-Za-z0-9_-]`、长度 1..64。`POST /chat/completions` 用请求体 `user`（未传时回落到请求头
`user`）；会话与对话类接口（`/sess/*`、`/chat/*`）用请求头 `user`。缺失或非法返回 400
`invalid_request`（`param: "user"`）。

### 3.1 模型列表

`GET /models`，OpenAI 列表格式，只列已启用模型：

```json
{"object": "list", "data": [{"id": "model-name", "object": "model", "created": 1700000000, "owned_by": "groot"}]}
```

### 3.2 对话：`POST /chat/completions`

OpenAI 兼容的请求体，Groot 扩展字段：

| 字段 | 说明 |
|---|---|
| `messages` | 必需；`system`/`user`/`assistant`，最后一条必须是 `user`；仅 `user` 的 `content` 支持内容片段数组（见下方“多模态片段”） |
| `model` | 可选；不传使用默认模型 |
| `stream` | 是否流式返回 |
| `stream_options` | `{"include_usage": true}` 时流式末尾下发 usage chunk |
| `session_id` | 续聊会话 ID（Groot 生成）；不存在或不属于当前调用者时静默新建会话 |
| `no_history` | 不携带会话历史 |
| `agent_name` | 指定 Groot Agent；不传用默认 Agent；不存在返回 400 `unknown_agent` |
| `user` | API Key 调用时**必填**；请求体 `user`，未传时回落到请求头 `user`；格式 `[A-Za-z0-9_-]`，长度 1..64；用于会话归属隔离，不同用户不共用会话。缺失或非法返回 400 `invalid_request`（`param: "user"`） |

多模态片段（仅 `user` 消息的 `content` 数组）：`{"type":"text","text":"..."}`；
`{"type":"image_url","image_url":{"url":"..."}}`；`{"type":"input_audio","input_audio":{"data":"...","format":"wav|mp3"}}`；
`{"type":"file","file":{"filename":"...","file_data":"..."}}`。约束：`image_url.url` 与
`file.file_data` 必须是 data URL `data:<mime>;base64,<payload>`（传 http(s) URL 返回 400）；
`file` 只接受文本类 MIME（否则 400 `unsupported_file_type`）；`input_audio.format` 仅支持
`wav`/`mp3`；其他片段类型返回 400 `unsupported_type`。

采样参数（`temperature`、`top_p`、`max_tokens`、`stop`、`seed` 等）接受但被忽略：采样由 Groot
模型配置决定。`n` 只接受缺省或 `1`（单候选）。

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

非流式响应：OpenAI `chat.completion` 对象，扩展字段 `session_id`；`choices[0].message` 含
`role`、`content`、可选 `reasoning_content`，`choices[0].finish_reason` 为 `stop`/`error` 等；
带 `usage`（`prompt_tokens`/`completion_tokens`/`total_tokens`）。执行失败或被取消时 HTTP 仍为
200，`finish_reason` 为 `"error"`，失败原因在 `choices[0].message.error`（`{message, code}`），
`content` 可能为空或固定提示文案，应用要按 `finish_reason`/`message.error` 判定失败。

流式响应：`text/event-stream`（SSE），每行 `data: <JSON>`，流以 `data: [DONE]` 结束（`[DONE]`
不是 JSON，不要直接解析）；chunk 为 `chat.completion.chunk` 外层结构（`id`/`object`/`created`/
`model`/扩展字段 `session_id`/`choices[].delta`/`choices[].finish_reason`/`usage`）。
`stream_options.include_usage=true` 时末尾额外一个 usage chunk。运行期错误以终态错误事件下发：
`data: {"error":{"message":...,"type":"api_error","param":null,"code":"..."}}`，其后紧跟
`data: [DONE]`；此时 `error.code` 取终止类错误码（如 `execution_error`、`llm_unavailable`、
`context_length_exceeded`、`max_iterations_exceeded`、`agent_unavailable` 等，不是 HTTP 错误码），
调用方按 `error` 字段结束本轮并保留已收到内容，不要把它当正文拼进结果。

```text
data: {"id":"...","object":"chat.completion.chunk","created":1700000000,"model":"model-name","session_id":"sid-xxx","choices":[{"index":0,"delta":{"content":"你"},"finish_reason":null}],"usage":null}
data: {"id":"...","object":"chat.completion.chunk",...,"choices":[{"index":0,"delta":{},"finish_reason":"stop"}],"usage":null}
data: [DONE]
```

`session_id` 由 Groot 生成并随响应对象、SSE chunk 返回（`session_id` 为项目扩展字段），应用要
自己持久化，并在后续请求中回传以续聊。

### 3.3 会话与对话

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

   `messages` 每项是一轮对话：`status` 取 `completed`/`failed`/`cancelled`，`agent_name` 可缺省，
   `error` 为 `{"code","message"}` 或 `null`，`timestamp` 为 ISO 时间；字段含义与 §3.2 的 token
   用量一致。

3. `PATCH /sess/:sid`：重命名会话。请求体 `{"title": "新标题"}`；`title` 去首尾空白后长度 1..100
   个字符，否则 400 `invalid_request`（`param: "title"`）。返回
   `{"status": "success", "session_id": "sid-xxx", "title": "新标题"}`；只改标题，不影响列表排序。

4. `DELETE /sess/:sid`：删除会话。若本机有活跃对话会先取消并等待退出（约 10 秒超时），超时返回
   409 `chat_still_running`，可稍后重试；成功返回 `{"status": "success", "session_id": "sid-xxx"}`。

5. `GET /sess/search?q=<关键词>&limit=20`：在历史对话轮次（主 Agent 已完成轮次）的 `instruction`/
   `result` 中模糊搜索。`q` 为空返回 `{"status": "success", "results": []}`；`limit` 默认 20、上限
   50（越界回落/封顶）。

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

7. `GET /chat/:sid`：最近一次对话详情。`{"status": "success", "session_id": "sid-xxx", "chat": {...}|null}`，
   无记录时 `chat` 为 `null`。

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
    该对话未在执行 409 `chat_still_running`。

### 3.4 多模态与插件

- `POST /audio/transcriptions`（语音转文字）、`POST /audio/speech`（文字转语音）、
  `POST /image/understanding`（图片理解）。
- `/plugins/<插件名>`：Groot 托管插件的代理，任意方法，权限由 Groot 侧 `plugin.yaml` 控制；
  插件路径不属于应用集成阶段的默认方案。

### 3.5 curl 示例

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
```

## 4. 错误格式

所有接口的业务错误统一为 OpenAI 错误信封：

```json
{"error": {"message": "……", "type": "invalid_request_error", "param": "messages", "code": "invalid_request"}}
```

`param`、`code` 无值时为 `null`。常见 `type`：`invalid_request_error`、`authentication_error`、
`permission_error`、`rate_limit_error`、`api_error`。常见 `code`：`invalid_request`（400 校验失败，
含缺少/非法 `user`）、`unsupported_type`（400）、`unsupported_file_type`（400）、
`model_not_found`（400，模型名错误或未启用；仅 Web 管理面 `/web/models` 返回 404）、
`invalid_api_key`（401）、`insufficient_permissions`（403）、`tenant_not_bound`（403，
API Key 未绑定租户）、`session_not_found`（404）、`task_not_found`（404）、
`chat_limit_exceeded`（409，同会话已有对话执行中）、`chat_still_running`（409）、
`file_too_large`（413）、`rate_limit_exceeded`（429）、`client_closed_request`、`internal_error`
（500）、`upstream_error`（上游模型/服务错误）、`plugin_unavailable`（503）、
`unknown_agent`（400，`agent_name` 不存在）。

应用侧建议：把信封 `error.type`/`error.code` 映射成自己的业务错误（如 401/403 提示配置问题、
400 校验/配置错误、429 退避重试、5xx/`upstream_error` 降级重试、流式中的 `error` 事件按失败
结束本轮并保留已收到内容）；不要只看 HTTP 状态码，执行失败在非流式响应里是 HTTP 200 +
`finish_reason: "error"`，在流式响应里是 SSE 错误事件 + `data: [DONE]`。

## 5. 注意事项

- **不带 `/v1`**；`Authorization: Bearer <GROOT_API_KEY>`；`/web/*` 不用于应用。
- **`user` 必填**：`/chat/completions` 传请求体 `user`；会话与对话类接口与 `POST /chat/:sid/:cid/stop`
  传请求头 `user`；同一用户的续聊与查询要使用同一个 `user`，不同用户用不同的 `user`。
- 请求体上限 200 MiB，超限返回 413 `file_too_large`；附件按需校验大小与类型（图片/文件用
  base64 data URL，文件仅文本类 MIME，音频仅 `wav`/`mp3`）。
- 单候选（`n=1`）；采样参数不生效，模型采样在 Groot 侧模型配置里设置。
- `session_id` 应用自存、续聊回传；多用户隔离用 `user` 字段，不同用户不共用会话。
- 多轮历史：`messages` 与 `session_id` 结合决定上下文；需要每次无历史可传 `no_history`。
- `agent_name` 必须是 Groot 已部署并加载的 Agent，否则 `unknown_agent`。
- 流式：处理断流、超时与客户端取消；以 `data: [DONE]` 结束，错误事件后也跟 `data: [DONE]`；
  取消时调用 `POST /chat/:sid/:cid/stop`（`sid` 取自 chunk/响应里的 `session_id`，`cid` 取自
  chunk/响应的 `id`，并带请求头 `user`）。
- 超时与重试：为 Groot 调用设置合理超时；429 做退避重试，5xx 按业务幂等性决定是否重试。
- 密钥与日志：`GROOT_API_KEY` 只在服务端；日志不打印 Key 与完整请求头。

## 6. 架构设计检查清单（设计与架构阶段逐条确认）

应用设计与架构阶段，在设计文档里逐条给出结论：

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

## 7. 与 Agent/插件开发的关系

- 顺序：**先做应用集成设计（本文件）→ 应用架构确定 → 再按需开发 Groot Agent/插件**。应用
  集成阶段不执行 `./gd agent ...` / `./gd plugin ...` 的创建动作。
- 若应用需要专属 Agent（人设/流程/工具/MCP），应用架构确定后按 `SKILL.md` 的 Agent 场景开发、
  部署，然后在应用的 `/chat/completions` 请求里传 `agent_name`。
- 若应用需要 Groot 侧的业务接口（Python 插件），按插件场景开发、发布，应用再按 Groot 的插件
  约定调用；插件权限由用户在 `plugin.yaml` 配置。

## 8. 版本核对

- 先确认 `$GROOT_URL/web/health` 可达。
- 接口细节有疑问时，读源码只读缓存（路径见 `config.md` 的 `GROOT_SOURCE_CACHE_DIR`）中的
  `README.md`、`internal/api/router.go` 与 `internal/api/handler/`、`internal/agent/sse.go`、
  `internal/api/errbody/`。
- 本文件与源码缓存或实际服务版本冲突时，以源码缓存和当前 `groot --version` 的实际行为为准。
