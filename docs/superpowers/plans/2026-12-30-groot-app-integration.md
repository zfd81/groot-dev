# Groot 应用集成能力 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在 `groot-dev` 技能里新增“用 Groot 开发 AI 应用（应用集成）”能力：用户说“我要使用 Groot / 用 Groot 做 AI 端”时即可触发，在应用建立前的设计与架构阶段就给出 Groot 对外接口、认证、格式、注意事项与架构原则（应用后端直接通过 HTTP API 调用 Groot），且不修改插件与 Agent 的既有能力。

**Architecture:** 纯文档 + 打包测试改动：新增 `skills/groot-dev/references/app-integration.md` 承载完整集成知识；`SKILL.md` 只加 description 触发词、一句话定位、场景入口与参考文档索引；`README.md` 补场景说明；`_tests/test_packaging.py` 增加文档存在与关键词断言。脚本、模板、插件/Agent references 不动。

**Tech Stack:** Markdown 文档 + Python/pytest 打包测试（无运行时依赖）。

**Spec:** `docs/superpowers/specs/2026-12-30-groot-app-integration-design.md`

## Global Constraints

- 不修改插件与 Agent 场景的任何既有能力：`plugin-*`、`agent-*`、`mcp-cookbook.md`、脚本、模板与既有硬约束保持原样；只在其旁边新增应用集成场景。
- 应用集成定位在**应用建立前、设计与架构阶段**；本阶段不创建 Agent/插件。
- 技能文档不出现具体工程资产、真实密钥、机器绝对路径（`/Users/`、`/Volumes/`、`/home/`、`/root/`）与 `_tests/test_packaging.py` 的禁用词列表。
- 直接在 `master` 分支提交，不建分支；每个任务完成后提交。
- 应用集成文档中的接口事实以本机 Groot 源码 `internal/api/router.go`、`internal/api/handler/`、`internal/agent/sse.go`、`internal/api/errbody/` 为准。

## Review Focus

- 用户只说“我要使用 Groot”但没说要建插件/Agent 时，技能应路由到应用集成而不是误走插件/Agent 流程（由 SKILL.md 入口判断覆盖）。
- 文档必须明确“应用后端直接调 Groot HTTP API、前端不持有 API Key”，避免 AI 另起一套直连模型实现（由 app-integration.md 架构原则一节覆盖）。
- 路径不带 `/v1` 要醒目标出，否则接入方按 OpenAI SDK 默认拼 `/v1` 会 404（由 app-integration.md 接口一节覆盖）。
- 错误信封、流式 `session_id`、停止生成接口必须有明确说明，避免接入方猜字段（由接口/注意事项一节覆盖）。
- 打包测试的禁词扫描必须仍然通过：新文档不得出现禁用词 tokens（由 `test_skill_files_free_of_forbidden_tokens_and_machine_paths` 覆盖）。

---

### Task 1: 打包测试先行（TDD）

**Files:**
- Modify: `_tests/test_packaging.py`

**Interfaces:**
- Consumes: 现有 `REFERENCES`、`EXPECTED_KEYWORDS`、`SKILL_MD_DESCRIPTION_KEYWORDS`、`SKILL_MD_ROUTING_KEYWORDS` 常量与 `test_references_complete_and_have_headings`、`test_skill_md_frontmatter_and_routing`、`test_readme_install_and_layout` 测试。
- Produces: 新文档 `app-integration.md` 的期望关键词清单与 SKILL.md/README 触发关键词断言（Task 2、Task 3 通过它们验证）。

- [ ] **Step 1: 在 `_tests/test_packaging.py` 中更新常量**

  - `REFERENCES` 末尾追加 `"app-integration.md"`。
  - `EXPECTED_KEYWORDS` 增加 `"app-integration.md"` 条目：

  ```python
  "app-integration.md": [
      "GROOT_URL",
      "GROOT_API_KEY",
      "./gd env",
      "/chat/completions",
      "/models",
      "session_id",
      "agent_name",
      "SSE",
      "invalid_request_error",
      "不带 `/v1`",
      "应用集成",
  ],
  ```

  - `SKILL_MD_DESCRIPTION_KEYWORDS` 追加 `"我要使用 Groot"`、`"AI 应用"`。
  - `SKILL_MD_ROUTING_KEYWORDS` 追加 `"应用集成"`、`"app-integration.md"`。
  - `test_readme_install_and_layout` 的 `required` 追加 `"应用集成"`、`"我要使用 Groot"`。

- [ ] **Step 2: 运行测试确认失败**

Run: `cd /Users/zhangfengda/workspace/groot-dev && python3 -m pytest _tests/test_packaging.py -q`
Expected: FAIL（`缺少 references 文档: ['app-integration.md']` 以及 SKILL.md/README 关键词缺失）。

- [ ] **Step 3: 暂不提交，进入 Task 2**

### Task 2: 编写 `references/app-integration.md`

**Files:**
- Create: `skills/groot-dev/references/app-integration.md`

**Interfaces:**
- Consumes: Task 1 的 `EXPECTED_KEYWORDS["app-integration.md"]`。
- Produces: 完整应用集成参考文档，供 SKILL.md 引用。

- [ ] **Step 1: 写文档，章节固定如下**

  1. **Groot 是什么、什么时候在应用架构里引入**：应用把 AI 能力交给 Groot（模型接入、Agent 编排、会话、工具/MCP、插件、语音/图片），应用自己只做业务；推荐架构「前端 → 应用后端 → Groot（`GROOT_URL`）」，**应用后端直接通过 HTTP API 调用 Groot**，不自行直连模型、不在应用里重写模型调度；前端不直连 Groot、不持有 API Key。
  2. **地址与凭证**：从工作区 `.groot-dev.yaml` 读 `GROOT_URL`、`GROOT_API_KEY`；`eval "$(./gd env)"` 后用 `curl` 验证；API Key 在 Groot Web 界面「设置 → API Keys」创建；应用配置里把 Groot 地址做成可配置项；`/web/*` 是管理面（Web 登录 Cookie `GROOT_SESSION`），应用只用 API Key 鉴权接口，`GET /web/health` 免认证可做健康检查。
  3. **对外接口清单（API Key 鉴权、计入限流、路径不带 `/v1`）**：
     - `GET /models`：OpenAI 列表格式 `{"object":"list","data":[{"id","object":"model","created","owned_by":"groot"}]}`，只列已启用模型。
     - `POST /chat/completions`：请求字段 `model`、`messages`、`stream`、`stream_options`（`include_usage`）、`session_id`、`no_history`、`agent_name`、`user`，以及 OpenAPI 兼容但被忽略的采样参数；`messages` 仅支持 `system`/`user`/`assistant`，最后一条必须是 `user`，仅 `user` 的 `content` 支持字符串或内容片段数组（文本 `text`、图片 `image_url.url`、音频 `input_audio.data/format`、文件 `file.filename/file_data`）；`n` 只接受缺省或 1；不传 `agent_name` 用默认 Agent；示例请求 JSON。
     - 非流式响应：OpenAI chat completion 对象，带扩展字段 `session_id`。
     - 流式响应：`text/event-stream`（SSE），每行 `data: <JSON>`，chunk 为 `chat.completion.chunk` 外层结构（`id`/`object`/`created`/`model`/`session_id`/`choices[].delta`/`finish_reason`/`usage`），`stream_options.include_usage=true` 时末尾有 usage chunk；错误也可能通过 SSE 以 `{"error":...}` 信封下发；示例若干行。
     - 会话与对话：`GET /sess/:sid`、`DELETE /sess/:sid`、`PATCH /sess/:sid`、`GET /sess/history`、`GET /sess/search`；`GET /chat/status/:sid`、`GET /chat/:sid`、`GET /chat/:sid/:cid`、`GET /chat/:sid/:cid/executions`、`POST /chat/:sid/:cid/stop`。
     - 多模态：`POST /audio/transcriptions`、`POST /audio/speech`、`POST /image/understanding`。
     - 插件代理：`/plugins/<插件名>`（任意方法，权限由 Groot 侧 `plugin.yaml` 控制）。
  4. **错误格式**：统一 OpenAI 错误信封 `{"error":{"message","type","param","code"}}`（`param`/`code` 可空）；列常见 `type`（`invalid_request_error`/`authentication_error`/`permission_error`/`rate_limit_error`/`api_error`）与 `code`（`invalid_request`、`model_not_found`、`invalid_api_key`、`insufficient_permissions`、`tenant_not_bound`、`session_not_found`、`task_not_found`、`chat_limit_exceeded`、`chat_still_running`、`file_too_large`、`rate_limit_exceeded`、`client_closed_request`、`internal_error`、`upstream_error`、`plugin_unavailable`、`unknown_agent`）及建议的应用侧 HTTP 状态映射。
  5. **注意事项**：路径不带 `/v1`；请求体大小上限（200 MiB，超限 413）；单候选 `n=1`；采样参数由 Groot 模型配置决定，请求里传了也不生效；`session_id` 由 Groot 生成并随响应/SSE chunk 返回，应用要自己持久化并在后续请求回传；多轮历史结合 `messages` 与 `session_id` 管理，`no_history` 可关历史；`agent_name` 必须已部署，否则 `unknown_agent`；流式要处理断流、客户端取消并调 `POST /chat/:sid/:cid/stop`；超时、重试与 429 限流退避；密钥只在后端与服务端环境变量/密钥管理里，不进仓库、不进日志、不下放前端。
  6. **架构设计检查清单（设计与架构阶段逐条确认）**：Groot 承担哪些 AI 能力；应用后端调用层与密钥保管；流式透传（SSE 原样转发/转换）；会话 ID 持久化与多用户隔离；错误映射与降级；健康检查（`/web/health`）；用默认 Agent 还是指定 `agent_name`；是否需要在应用架构定下来之后另行开发专属 Groot Agent/插件；`GROOT_URL` 等环境配置化。
  7. **与 Agent/插件开发的关系**：应用集成是应用建立前、设计架构阶段的能力；应用架构确定后，如需专属 Agent/插件，再按 `SKILL.md` 的 Agent/插件场景开发，并把 Agent 名/插件路径/权限写进应用配置。
  8. **版本核对**：先确认 `$GROOT_URL/web/health` 可达；接口细节有疑问时读源码缓存（见 `config.md` 的 `GROOT_SOURCE_CACHE_DIR`）中的 `README.md`、`internal/api/router.go` 与对应 handler；与本文档冲突时以源码缓存与实际服务版本为准。

- [ ] **Step 2: 运行 references 测试确认通过**

Run: `python3 -m pytest _tests/test_packaging.py::test_references_complete_and_have_headings _tests/test_packaging.py::test_skill_files_free_of_forbidden_tokens_and_machine_paths -q`
Expected: PASS。

### Task 3: SKILL.md 与 README.md 接入

**Files:**
- Modify: `skills/groot-dev/SKILL.md`
- Modify: `README.md`

**Interfaces:**
- Consumes: Task 1 的 `SKILL_MD_DESCRIPTION_KEYWORDS`、`SKILL_MD_ROUTING_KEYWORDS` 与 README `required` 断言；Task 2 的 `references/app-integration.md`。
- Produces: 技能触发与场景路由；README 场景说明。

- [ ] **Step 1: 更新 `SKILL.md`**

  - frontmatter `description`：保留原有内容，追加“使用 Groot 开发 AI 应用 / 接入 Groot 作为 AI 端时使用。用户说“我要使用 Groot / 用 Groot 做 AI 端 / 新建 AI 应用用 Groot”时也必须使用本技能，先按应用集成场景在设计架构阶段引入 Groot”。
  - 一句话定位：增加 Groot **AI 应用集成**（在应用设计与架构阶段引入 Groot）。
  - “动手前先读参考文档”列表新增：`app-integration.md`（应用集成：Groot 对外接口、认证、格式、SSE、错误信封、架构检查清单）。
  - “主要场景”在最前面新增“应用集成（用 Groot 开发 AI 应用）”：说明触发（“我要使用 Groot”等）、阶段（应用建立前、设计架构阶段）、要读 `references/app-integration.md`、架构原则（应用后端直接通过 HTTP API 调用 Groot、前端不持有 API Key）、不创建 Agent/插件；应用架构确定后需要专属 Agent/插件时再走下面的 Agent/插件场景；并注明插件与 Agent 场景流程不变。
  - 在“硬性约束摘要-公共”或场景说明中补一条：应用集成阶段只做设计与架构引入，不改动插件/Agent 开发规则。

- [ ] **Step 2: 更新 `README.md`**

  - 功能列表增加：**应用集成**（用 Groot 开发 AI 应用：在应用设计与架构阶段引入 Groot 的对外接口、认证、格式与注意事项）。
  - “首次使用与典型对话”增加场景与示例：“我要使用 Groot” / “新建一个 AI 应用，用 Groot 做 AI 端”，以及“应用建立前使用，架构确定后再按需开发 Groot Agent/插件”的说明。
  - 参考文档列表补 `app-integration.md`（如 README 中有 references 清单）。

- [ ] **Step 3: 运行全部测试**

Run: `python3 -m pytest _tests -q`
Expected: 全部 PASS。

- [ ] **Step 4: 提交**

```bash
git add skills/groot-dev/references/app-integration.md skills/groot-dev/SKILL.md README.md _tests/test_packaging.py
git commit -m "feat: add Groot app integration scenario to skill"
```

（如 docs/superpowers 下的设计与计划文档需一并提交，先 `git status` 确认后按仓库惯例提交。）
