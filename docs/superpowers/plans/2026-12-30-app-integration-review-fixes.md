# 应用集成文档错误修复与去冗余 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修正 `references/app-integration.md` 的 3 处事实错误与若干措辞/指引问题，把与 Groot 官方文档重复的字段级细节收敛为设计/架构指南 + 接口摘要，精简 README 概览与打包关键词测试。

**Architecture:** 纯文档 + 打包测试改动：`app-integration.md` 保留 12 节编号与标题（SKILL.md 用节号引用），内容压缩为设计指引、接口清单与返回格式摘要，字段细节指向 Groot 源码缓存官方 README；`SKILL.md` 仅微调 description 触发描述；`README.md` 概览收敛；`_tests/test_packaging.py` 精简 app-integration 关键词并新增回归断言。

**Tech Stack:** Markdown + Python/pytest（无运行时依赖）。

**Spec:** `docs/superpowers/specs/2026-12-30-app-integration-review-fixes-design.md`

## Global Constraints

- 不修改 `scripts/`、`templates/`、`plugin-*.md`、`agent-*.md`、`mcp-cookbook.md`、`config.md`。
- `app-integration.md` 必须保留 `## 1.` ~ `## 12.` 与 `### 2.3 ` / `### 9.2 ` / `### 9.3 ` 标题（SKILL.md 按节号引用）。
- 接口事实以 Groot 源码缓存为准（`internal/api/router.go`、`internal/api/handler/`、`internal/api/middleware/auth.go`、`internal/agent/`、`README.md`）。
- 文档不出现机器绝对路径、禁用词（`test_skill_files_free_of_forbidden_tokens_and_machine_paths`）。
- 在 `master` 直接提交，不建分支。

## Review Focus

- 修正后的文档不得残留「修改权限后重启 Groot 生效」、流式「`finish_reason: "error"` 按取消处理」、`user` 被列为非 OpenAI 标准字段三类错误。
- 设计阶段阅读顺序必须包含第 4 节（接口清单与返回格式），并指向官方源码缓存；缓存缺失时提示 `./gd plugin spull`。
- `app-integration.md` 体积明显收敛（删除会话/对话/多模态接口的完整响应字段与逐字段约束表），但不丢失核心知识：是什么、接口有哪些、返回格式、注意事项。
- README 概览与 SKILL.md 摘要不得再复制大段细节。
- 既有插件/Agent 场景文件与 183 项既有测试不受影响。

---

### Task 1: 精简打包测试并加入回归断言（TDD 先行）

**Files:**
- Modify: `_tests/test_packaging.py`

**Interfaces:**
- Consumes: 现有 `EXPECTED_KEYWORDS["app-integration.md"]`、`test_references_complete_and_have_headings`、`test_skill_app_integration_section_refs_exist`。
- Produces: 新关键词集合（结构标题 + 核心事实 + 修正后的约束），供 Task 2 验证。

- [ ] **Step 1: 改写 `EXPECTED_KEYWORDS["app-integration.md"]`**

  保留 12 个章节标题、核心事实关键词；删除 `回落 20`、`≤64 字符`、`YYYYMMDDHHMMSSmmm`、`matched_field`、`GET /sess/history?limit=20&offset=0`、`PATCH /sess/:sid`、`GET /sess/search`、`/chat/:sid/:cid/executions`、`data:<mime>;base64,<payload>`、`仅包含已完成`、`OpenAI SDK` 等字段级细节断言；新增修正后必须存在的关键词：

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
      "前端不持有",
      "/web/health",
      "/chat/:sid/:cid/stop",
      "请求头 `user`",
      "data: [DONE]",
      "职责边界",
      "能力选型",
      "Groot 集成设计",
      "配置项",
      "会话、状态与并发",
      "流式端到端",
      "验收清单",
      "排错速查",
      "curl 示例",
      "## 1. 定位、职责边界与架构原则",
      "## 2. 架构设计与能力选型",
      "## 3. 配置与凭证",
      "## 4. 接口参考（API Key 鉴权、计入限流）",
      "## 5. 错误格式与错误映射",
      "## 6. 会话、状态与并发设计",
      "## 7. 流式端到端设计",
      "## 8. 安全、可观测性与运维",
      "## 9. 测试、验收与排错",
      "## 10. 与 Agent/插件开发的衔接",
      "## 11. 版本核对",
      "## 12. curl 示例",
      "API Key 权限点",
      "设置 → API Keys",
      "删除并重建",
      "无需重启",
      "流式没有",
      "`user` 是 OpenAI 标准字段",
      "./gd plugin spull",
      "README.md",
  ],
  ```

- [ ] **Step 2: 新增回归测试**

  在 `test_references_complete_and_have_headings` 后新增：

  ```python
  def test_app_integration_doc_has_no_known_wrong_statements():
      text = (REFERENCES_DIR / "app-integration.md").read_text(encoding="utf-8")
      for wrong in (
          "修改权限后重启 Groot 生效",
          "没有 `error` 事件且 `finish_reason: \"error\"` 时按取消处理",
          "`user`、`session_id`、`agent_name`、`no_history` 不在",
      ):
          assert wrong not in text, f"app-integration.md 仍含错误表述: {wrong}"
  ```

- [ ] **Step 3: 运行测试确认失败**

  Run: `python3 -m pytest _tests/test_packaging.py -q`
  Expected: FAIL（缺少新增关键词 `设置 → API Keys` / `删除并重建` / `无需重启` / `流式没有` / `\`user\` 是 OpenAI 标准字段` / `./gd plugin spull` 等）。

### Task 2: 重写 `references/app-integration.md`（保留 12 节编号，收敛冗余、修正错误）

**Files:**
- Modify: `skills/groot-dev/references/app-integration.md`

**Interfaces:**
- Consumes: Task 1 的关键词与回归断言。
- Produces: 设计/架构指南 + 接口摘要；接口细节指向源码缓存官方 README。

- [ ] **Step 1: 头部阅读顺序与权威来源说明**

  开头加一段：接口字段级细节（字段约束、完整响应字段与示例）以 Groot 源码只读缓存中的官方 `README.md` 与 `internal/api` 实现为准，本文件只保留设计与集成必需的核心知识；缓存缺失时运行 `./gd plugin spull`。阅读顺序改为：

  ```text
  阅读顺序建议：设计与架构阶段读第 1–8、10 节（重点是第 2 节能力选型与检查清单、第 4 节接口与
  返回格式）并完成第 2.2 节的「Groot 集成设计」；实现阶段读第 4、7、12 节；测试验收与排错读
  第 9 节；有疑问按第 11 节核对版本。
  ```

- [ ] **Step 2: 第 1–3 节保留设计内容，修正 API Key 权限段**

  保留：职责边界、架构原则、关键术语、能力选型表、2.2「Groot 集成设计」、2.3 检查清单、配置项清单、多环境与密钥管理。
  修正第 3 节：`设置 → API Keys`；“权限点创建后不可修改（Web UI 不可编辑、无更新接口），需删除并重建 Key；权限校验每次请求按库中 Key 实时进行，无需重启 Groot，删除立即失效”。权限点表保留。

- [ ] **Step 3: 第 4 节收敛为接口清单 + 返回格式摘要**

  保留：
  - 路径不带 `/v1`；`user` 必填范围（`/chat/completions` 与 `/sess/*`、`/chat/*`，`/models`、`/audio/*`、`/image/understanding` 不要求；请求体/请求头区别）。
  - 4.1 `GET /models` 响应形态一行。
  - 4.2 请求字段表（model/messages/stream/stream_options/session_id/no_history/agent_name/user）与约束要点（角色与末条 user、内容片段类型与 data URL、采样参数忽略、n=1、`tools: []`/`tool_choice: "none"` 关闭工具）。
  - 4.3 非流式响应示例与 `finish_reason: "error"` / `message.error` 说明（取消可缺省 `message.error`）。
  - 4.4 SSE 格式、`[DONE]`、usage chunk、错误事件与取消（修正为：**流式没有 `finish_reason: "error"`（仅非流式有）**；取消不写 error 事件，以可选 usage + `[DONE]` 结束；结合本地取消状态或「无 error 事件且无正常终态 finish_reason 就 [DONE]」判定中断，不要当成功完成）。
  - 4.5 接口清单表（10 个会话/对话接口：方法、路径、用途一句话）+ 请求头 `user`、归属 404/status idle 规则；删除完整响应 JSON 与字段逐条说明，注明字段细节见源码缓存官方 `README.md` / handler。
  - 4.6 四个接口一句话（transcriptions multipart、speech 返回音频二进制、image understanding 1 张纯 base64、`/plugins/<插件名>` 代理）；删除逐字段约束表。
  - 4.7 OpenAI SDK 兼容：base URL 不带 `/v1`；`session_id`/`agent_name`/`no_history` 用 `extra_body` 等附加字段；**`user` 是 OpenAI 标准字段**，SDK 通常直接传 `user=...`；采样参数忽略。
  保留 `data:<mime>;base64,<payload>` 说明时可简写为 data URL 要求，不必列完整片段字段表。

- [ ] **Step 4: 第 5–10 节保留设计/运维内容，去除重复**

  错误信封与错误码表、会话/并发设计、流式端到端设计、安全运维、测试验收排错、Agent/插件衔接保留；其中流式端到端里的 SSE 细节引用 4.4，不重复展开。第 9.1 测试策略可保留短版；9.3 排错速查保留关键行。

- [ ] **Step 5: 第 11 节补 `./gd plugin spull`，第 12 节精简 curl 示例**

  第 11 节明确：源码缓存路径见 `config.md` 的 `GROOT_SOURCE_CACHE_DIR`；缓存不存在或过旧时在工作区根运行 `./gd plugin spull`；读 `<缓存>/README.md` 的对外接口章节、`internal/api/router.go` 与 handler。第 12 节保留健康检查、`/models`、非流式对话、流式对话、续聊、会话列表、stop 等核心 curl，删除重复的逐接口示例。

- [ ] **Step 6: 运行相关测试确认通过**

  Run: `python3 -m pytest _tests/test_packaging.py -q`
  Expected: PASS。

- [ ] **Step 7: 提交**

  ```bash
  git add _tests/test_packaging.py skills/groot-dev/references/app-integration.md
  git commit -m "fix: correct and slim app integration reference"
  ```

### Task 3: 收敛 README 概览并修正 SKILL.md 触发描述

**Files:**
- Modify: `README.md`
- Modify: `skills/groot-dev/SKILL.md`

**Interfaces:**
- Consumes: Task 2 的 `app-integration.md` 新内容与标题。
- Produces: README 概览短摘要（指向 `references/app-integration.md`），SKILL.md 触发描述不再暗示所有“用 Groot 开发”都先走应用集成。

- [ ] **Step 1: 精简 README「应用集成（用 Groot 开发 AI 应用）概览」**

  保留：什么时候用、推荐接入方式图、核心接口/注意事项摘要（路径不带 `/v1`、`user` 规则、SSE `[DONE]`、错误信封、OpenAI SDK base_url 与扩展字段）、验证连通性 curl、Key 在 Groot Web 界面「设置 → API Keys」创建。删除与 `app-integration.md` 重复的实现清单、工作区细节、验收细节，改为一句「完整设计指引、接口摘要与验收/排错以 `references/app-integration.md` 为准」。修正 `user` 表述为：`session_id`/`agent_name`/`no_history` 等扩展字段通过附加字段传；`user` 按 SDK 标准参数传（Groot 要求 API Key 调用时必填）。保留测试要求的 `## 应用集成（用 Groot 开发 AI 应用）概览`、`Groot 集成设计` 等关键词。

- [ ] **Step 2: 调整 SKILL.md description 与第 4 条版本核对**

  description 把“用户说‘我要使用 Groot / 用 Groot 开发 / 用 Groot 做 AI 端 / 新建 AI 应用’时也必须使用本技能，先按应用集成场景在应用设计与架构阶段引入 Groot”改为保留相同触发词但明确先判断场景：`用户说“我要使用 Groot / 用 Groot 开发 / 用 Groot 做 AI 端 / 新建 AI 应用”时也必须使用本技能：先判断是应用集成还是插件/Agent 场景，应用集成在应用设计与架构阶段引入 Groot，并配合 Superpowers 流程完成设计与实现。`（触发词不变，`用 Groot 开发插件` 仍可按正文路由到插件场景）。
  应用集成场景第 4 条补充：源码缓存缺失时先在工作区根运行 `./gd plugin spull`，接口细节以缓存中的官方 `README.md` 与当前 Groot 版本为准。

- [ ] **Step 3: 运行全部测试确认通过**

  Run: `python3 -m pytest _tests -q`
  Expected: 全部 PASS。

- [ ] **Step 4: 提交**

  ```bash
  git add README.md skills/groot-dev/SKILL.md
  git commit -m "docs: slim app integration overview and clarify triggers"
  ```

### Task 4: 最终核对与提交设计/计划文档

**Files:**
- Create/Commit: `docs/superpowers/specs/2026-12-30-app-integration-review-fixes-design.md`
- Create/Commit: `docs/superpowers/plans/2026-12-30-app-integration-review-fixes.md`

- [ ] **Step 1: 核对改动范围与错误清理**

  Run: `git diff 94e54b0..HEAD --name-only` 确认只改 README、`_tests/test_packaging.py`、`skills/groot-dev/SKILL.md`、`skills/groot-dev/references/app-integration.md`（加本次 docs）。
  Run: `grep -n "修改权限后重启\|不在 OpenAI 标准字段\|回落默认 20（不封顶）" skills/groot-dev/references/app-integration.md README.md` → 无输出。

- [ ] **Step 2: 运行全量测试**

  Run: `python3 -m pytest _tests -q` → 全部 PASS。

- [ ] **Step 3: 提交文档**

  ```bash
  git add docs/superpowers/specs/2026-12-30-app-integration-review-fixes-design.md docs/superpowers/plans/2026-12-30-app-integration-review-fixes.md
  git commit -m "docs: add app integration review fixes design and plan"
  ```
