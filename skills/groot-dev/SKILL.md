---
name: groot-dev
description: 创建、修改、调试、测试、发布、删除 Groot 插件与 Groot Agent（智能体），写或更新使用手册，配置通用 MCP，把插件或 Agent 部署到本地 Groot，同步 Groot 官方源码，或用 Groot 开发 AI 应用（接入 Groot 作为 AI 端）时使用。用户说“创建一个 xxx 插件 / 做个 Groot 插件 / 改插件 / 调试插件 / 发布插件 / 删插件 / 创建一个 xxx 智能体 / 做个 Groot Agent / 改 agent / 发布 agent / 删 agent / 测 agent / 同步 Groot 源码”时必须使用本技能；用户说“我要使用 Groot / 用 Groot 开发 / 用 Groot 做 AI 端 / 新建 AI 应用”时也必须使用本技能：先判断是应用集成还是插件/Agent 场景，应用集成在应用设计与架构阶段引入 Groot，并配合 Superpowers 流程完成设计与实现。
---

# Groot 开发（groot-dev）

一句话定位：在**任意目录**配合 Superpowers 完成 Groot **AI 应用集成**（在应用设计与架构阶段引入
Groot）、Groot **插件**与 Groot **Agent（智能体）**的创建、修改、调试、测试、发布、部署、删除、
手册维护与官方源码同步。

本技能是标准 Agent Skill（`SKILL.md` + `scripts/` + `references/` + `templates/`），任何支持
Agent Skills 的智能体（Claude Code、Codex、Cursor 等）都可以加载；技能目录与工作区路径相互
独立。

**对话驱动**：用户用自然语言提需求即可，由你读本技能后通过 shell 调用工作区根 `./gd` 与技能
目录 `scripts/` 下的脚本完成；`./gd ...` 同时也是用户可手工复现的命令，会写进插件/Agent 的
使用手册。

## 第一步：定位或初始化工作区

1. 从当前目录 `$PWD` 向上逐级查找 `.groot-dev.yaml`（也可用环境变量 `GROOT_DEV_WORKSPACE` 显式
   指定工作区根）。
2. 找不到时，向用户确认三项本地 Groot 配置，再于要作为工作区根的目录（`cwd`）运行 `init.sh`：
   - `GROOT_HOME`：本机 Groot 工作目录，默认 `~/.groot`（插件发布到 `$GROOT_HOME/plugins/`，
     Agent 部署到 `$GROOT_HOME/agents/<agent>/`）
   - `GROOT_URL`：本机 Groot 访问地址，默认 `http://localhost:8080`（不带结尾斜杠）
   - `GROOT_API_KEY`：Groot API Key（Web 界面「设置 → API Keys」创建），可先留空

   ```bash
   bash <本技能目录>/scripts/init.sh \
     --groot-home ~/.groot --url http://localhost:8080 --api-key ""
   ```

   `init.sh` 生成 `.groot-dev.yaml`（唯一本机配置，git 忽略）、`./gd`（入口命令）、`AGENTS.md`
   与 `CLAUDE.md`（带 `<!-- groot-dev:start -->` / `<!-- groot-dev:end -->` 规则片段）和
   `.gitignore` 条目。它不创建 `_tests/`、`plugins/`、`agents/`，不触碰 `$GROOT_HOME`，不执行
   `git init`，不自动 git commit。
3. 已有 `.groot-dev.yaml` 时直接读取，不要重复初始化；若工作区还没有 `./gd` 或规则片段，同样
   运行一次 `init.sh` 接入（已有配置保留，覆盖配置需 `--force`）。
4. 配置变量：`.groot-dev.yaml` 是扁平 YAML（顶层 `KEY: value`，值里不要有 `#`），只填本机、
   不要提交。除三项基础配置外，**资产变量不预置、没有固定清单**：任何资产（`mcp/*.json`、
   `agent.md`、`skills/*/SKILL.md` 等）里每出现一个 `__UPPER_SNAKE__` 占位符，就在
   `.groot-dev.yaml` 追加同名 `KEY: VALUE`，不改脚本即可支持任意新变量。字段、解析规则、占位符、
   目录规则详见 `references/config.md`。

## 动手前先读参考文档

按任务读取本技能目录 `references/`（详细规则与清单在各自文档中）：

- 应用集成（用 Groot 开发 AI 应用、接入 Groot 作为 AI 端）：`app-integration.md`（职责边界、
  能力选型、配置与权限点、接口参考、错误映射、会话/状态/并发与流式设计、安全与运维、测试验收
  与排错、Agent/插件衔接、curl 示例；应用建立前设计与架构阶段读，实现、验收与排错也按它执行）
- 通用（配置字段、扁平 YAML 解析、两种占位符、环境变量、目录规则、测试环境、源码缓存）：
  `config.md`
- 插件任务：`plugin-contract.md`（目录/入口/请求响应/并发流式/日志/一致性，写代码与评审前必读）、
  `plugin-workflow.md`（开发调试、测试、发布、排错、检查清单）、`plugin-readme-spec.md`
  （插件用户手册固定骨架与自检）
- Agent 任务：`agent-contract.md`（写或改任何资产前必读）、`agent-workflow.md`（命令、部署、
  校验、冒烟、删除、排错、清单）、`agent-readme-spec.md`（Agent 使用手册 7 节规范与自检）、
  `mcp-cookbook.md`（通用 MCP 配置步骤与模板）

插件任务还要先确认 Groot 源码只读缓存 `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`：
不存在时在工作区根运行 `./gd plugin spull`。动手前读缓存中的官方资料：

- `<缓存>/docs/plugin-development.md`（插件开发手册）
- `<缓存>/README.md` 第 7.8 节（插件托管与 `/plugins/<插件名>`）
- `<缓存>/internal/plugin/`、`<缓存>/internal/plugin/sdk/`（宿主与 SDK 实现）

与 `references/` 冲突时，以缓存中的官方文档与当前 `groot --version` 为准。缓存只读：不在其中
运行脚本、不修改、不推送。

## 强制 Superpowers 流程

所有 Groot 应用集成、插件与 Agent 的开发、修改都必须使用 Superpowers 流程，**凡能用 Superpowers 的必须
使用对应技能，不得跳过、不得绕过或用自行发挥代替**：

| 场景 | 技能 |
|---|---|
| 需求澄清、接口/方案/边界设计 | `superpowers:brainstorming` |
| 写实施计划 | `superpowers:writing-plans` |
| 执行计划 | `superpowers:executing-plans` 或 `superpowers:subagent-driven-development` |
| 写实现前先写失败测试（脚本/校验/规则等可自动化产物） | `superpowers:test-driven-development` |
| 排查 bug、MCP 起不来、模型不按预期行为 | `superpowers:systematic-debugging` |
| 委派独立任务 | `superpowers:dispatching-parallel-agents`（提示里写明子代理应加载的技能） |
| 提交前评审 / 收到评审意见 | `superpowers:requesting-code-review`、`superpowers:receiving-code-review` |
| 声称完成前 | `superpowers:verification-before-completion` |

默认顺序：brainstorming → writing-plans →（按需 executing-plans / subagent-driven-development）
→ test-driven-development → systematic-debugging → verification-before-completion → 更新使用手册
→ requesting-code-review。各 agent 加载技能方式不同（Claude Code 用 `Skill` 工具按名称加载；
其他 agent 用其自身 skills 机制），以 `superpowers:brainstorming` 等名称为准。**未安装
Superpowers 时**提示用户在所用 agent 中安装（Claude Code 可装
`superpowers@claude-plugins-official`；其他 agent 按其 skills/plugins 机制），不得绕过流程。
同时**不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或
删改规则、提示词、资产、文件或无关内容。

## 主要场景

### 应用集成（用 Groot 开发 AI 应用）

先判断用户在做什么：要**新建或设计一个 AI 应用**、说“我要使用 Groot / 用 Groot 开发 /
用 Groot 做 AI 端 / 新建 AI 应用”时，走应用集成；要创建/修改/发布 Groot 插件或 Agent 时，走
下面的插件/Agent 场景（两者的流程不受应用集成影响）。

**核心要点速览**（触发后即用；细节、字段表与约束以 `references/app-integration.md` 为准）：

- **是什么**：Groot 是应用的 AI 端服务（模型接入、Agent/Skill、MCP 工具、插件、会话历史、语音与
  图片）；应用后端直接通过 HTTP API 调 Groot，不自行直连模型，前端不持有 `GROOT_API_KEY`。
- **地址与凭证**：`GROOT_URL`、`GROOT_API_KEY` 取自工作区 `.groot-dev.yaml`；API Key 需绑定租户
  并勾选权限点（`chat`/`status`/`detail`/`history`/`session`/`delete`/`all`）。
- **主要接口**：`POST /chat/completions`（对话、SSE 流式）、`GET /models`、`/sess/*`（会话）、
  `/chat/*`（状态/详情/停止）、`/audio/*`、`/image/understanding`、`GET /web/health`（健康检查）。
- **路径不带 `/v1`**；`POST /chat/completions` 与会话/对话类接口必须带 `user`（前者用请求体，
  后者用请求头）；`/models`、`/audio/*`、`/image/understanding` 不要求 `user`。
- **返回格式**：非流式是 OpenAI `chat.completion` 对象（扩展字段 `session_id`）；流式是 SSE
  `chat.completion.chunk`，以 `data: [DONE]` 结束；错误统一为 OpenAI 错误信封
  `{"error":{"message","type","param","code"}}`。
- **注意事项**：采样参数不生效（由 Groot 模型配置决定）；同一会话并发返回 409；`session_id`
  由 Groot 生成、每次以响应里的值为准；客户端取消要调 `/chat/:sid/:cid/stop`；Key 只在服务端，
  日志脱敏。

应用集成是**应用建立前、设计与架构阶段**的能力：

1. 先读 `references/app-integration.md`，再用 `brainstorming` 把 Groot 作为应用的 AI 端纳入
   设计与架构：明确应用后端直接通过 HTTP API 调用 Groot（`GROOT_URL` / `GROOT_API_KEY` 取自
   工作区 `.groot-dev.yaml`，前端不持有 API Key），按文档的能力选型决策表选接口/Agent/插件，
   并在设计文档里写一节「Groot 集成设计」：按文档第 2.3 节架构设计检查清单逐条确认接口选择、
   配置项、流式、会话与并发、错误映射与降级、健康检查、是否指定 `agent_name` 等。
2. 实现阶段按 `references/app-integration.md` 的接口参考、配置项、会话/流式/安全设计落地；
   实现完成后按第 9.2 节验收清单逐项核对，并按第 9.3 节排错速查排查问题。
3. 本阶段**不创建 Agent 或插件**；应用架构确定后，如果应用需要专属 Groot Agent 或插件，再按
   下面的 Agent / 插件场景开发，并把 Agent 名、插件路径与权限写进应用配置。
4. 源码只读缓存缺失或过旧时，在工作区根运行 `./gd plugin spull`；接口细节以缓存中的 Groot
   官方 `README.md`、实现与当前 Groot 版本为准（见 `references/app-integration.md` 第 11 节）。

### 插件

1. **创建插件**：用户只给名字与大致功能时，先 `brainstorming` 设计（接口、配置
   `config.example.yaml`/`.json`、权限点、是否需要流式，确认插件名）；用 `writing-plans` 写
   实施计划；`./gd plugin new <插件名>` 建骨架（`plugins/<插件名>/`、`_tests/<插件名>/` 与
   `README.md` 骨架）；先在 `_tests/<插件名>/` 写失败测试再实现 `plugins/<插件名>/app/main.py`；
   按 `plugin-readme-spec.md` 完成 `plugins/<插件名>/README.md`；`./gd plugin test` 与
   `./gd plugin dev <插件名>` 冒烟；`./gd plugin publish <插件名>` 发布到本地 Groot；提醒用户按
   README 手工配置 `$GROOT_HOME/plugins/plugin.yaml` 的权限并重启 Groot 后联调验证。
2. **修改插件**：读插件 README 与代码 → 改代码并同步 README、配置模板与「变更记录」→ 测试 →
   `./gd plugin publish <插件名>` → 提醒重启与权限复核。
3. **删除插件**：先 `./gd plugin remove <插件名>` 给用户看将删路径，确认后
   `./gd plugin remove <插件名> --yes`；提示手工删 `plugin.yaml` 权限键、清理共享 `.venv` 中该
   插件的依赖、重启 Groot。
4. **同步源码**：`./gd plugin spull`。
5. **调试/排错**：`./gd plugin dev <插件名>`（`--log-level`、`--log-levels`、`--log-format`）；
   日志用 `groot tail -n 100 -k <插件名>`；排错先查 `plugin-workflow.md` 的排错速查，用
   `systematic-debugging`，不凭猜测修。

### Agent

1. **创建 Agent**：先 `brainstorming` 定边界（解决什么、不解决什么、输入输出；只是某条流程
   优先做成 Skill；需要外部能力时用自定义通用 MCP（`mcp/*.json`）；能用现有工具组合解决的不
   新增 MCP；定是否拆分多 Agent 与委派范围）；写设计文档到 `docs/superpowers/specs/`，用
   `writing-plans` 写计划到 `docs/superpowers/plans/`；`./gd agent new <agent>` 建骨架；按
   `agent-contract.md` 写 `agent.md`、`skills/<name>/SKILL.md`；需要 MCP 时按 `mcp-cookbook.md`
   写 `agents/<agent>/mcp/<name>.json`，由你读 MCP 文档/`--help`/源码判定哪些值用 `__VAR__` 或
   `${ENV}`，并把变量名、含义、获取方式同步到 `<agent>/README.md` 第 4 节；`./gd agent check`
   通过；按 `agent-readme-spec.md` 写完 `README.md` 再 `./gd agent check`；`./gd agent deploy`；
   提醒用户重启 Groot；`./gd agent smoke <agent>` 与真实对话验证。
2. **修改 Agent**：先读该 Agent 的 `README.md` 与资产 → 在设计文档记录改动 → 改
   `agent.md`/`skills/`/`mcp/` → `./gd agent check` → `./gd agent deploy` → 提醒重启 Groot →
   `./gd agent smoke <agent>` → 同步 README 对应章节。
3. **新增 MCP**：按 `mcp-cookbook.md` 写 `<agent>/mcp/<name>.json`（`isActive` 显式 `true`、
   `name` 同 Agent 唯一，模板 `templates/agent/mcp-generic.json` 与 `mcp-remote.json`）；新占位符
   对应的变量只加到 `.groot-dev.yaml`，不改脚本；`./gd agent deploy <agent>` 后提示重启
   Groot，核对 `/web/health`、`/web/tools`。
4. **校验与冒烟**：`./gd agent check [agent...]` 无凭证静态校验；`./gd agent smoke [agent]`
   （默认 `groot`）三层冒烟（健康检查 / `GROOT_API_KEY` 的 API 层 / `GROOT_SESSION` 的 Web
   层），缺凭证的层标「跳过」不算通过；`eval "$(./gd env)"` 后可手动 `curl
   $GROOT_URL/chat/completions`（路径不带 `/v1`）做真实对话。
5. **删除 Agent**：`./gd agent remove <agent>` 先打印将删路径，确认后 `./gd agent remove
   <agent> --yes`；提醒重启 Groot。
6. **排错**：按 `agent-workflow.md` 的排错速查核对 `/web/health`、`/web/tools`、`/web/skills`、
   MCP 的 `command` 渲染路径、配置变量与 Groot 重启状态；用 `systematic-debugging`。

## 命令总览

在工作区根执行 `./gd ...`（脚本位于本技能目录 `scripts/`，`./gd` 只做分发）：

| 命令 | 作用 |
|---|---|
| `./gd plugin new <插件名>`（别名 `create`） | 建插件骨架：`plugins/<插件名>/`、`_tests/<插件名>/`、README 骨架并真实复制到宿主 |
| `./gd plugin dev <插件名> [--log-level ...] [--log-levels JSON] [--log-format ...]` | SDK dev 模式启动单个插件 |
| `./gd plugin test [pytest 参数...]` | 用 `_tests/.venv` 运行 `_tests` 测试 |
| `./gd plugin publish <插件名>` / `./gd plugin publish --all` | 真实复制到 `$GROOT_HOME/plugins/<插件名>` |
| `./gd plugin remove <插件名> [--yes]` | 删除插件（默认只打印将删路径，`--yes` 执行） |
| `./gd plugin spull` | 同步 Groot 官方源码到只读缓存 |
| `./gd plugin sync-venv` | 重新复制共享 `.venv` 到 `_tests/.venv` |
| `./gd agent new <agent>` | 建 Agent 骨架（`agents/<agent>/`） |
| `./gd agent check [agent...]` | 静态校验 Agent 资产与使用手册 |
| `./gd agent deploy [--dry-run] [agent...]` | 预检并渲染 `__VAR__`，同步到 `$GROOT_HOME/agents/<agent>/`（省略 Agent 名 = 全部） |
| `./gd agent smoke [agent]` | 三层冒烟（默认 `groot`） |
| `./gd agent remove <agent> [--yes]` | 删除 Agent（默认只打印，`--yes` 执行） |
| `./gd env` | 输出可 `eval` 的 export 语句 |
| `./gd help` | 打印用法 |

## 硬性约束摘要

### 公共

- 工作区由工作区根的 `.groot-dev.yaml` 标识（`GROOT_DEV_WORKSPACE` 指定或从 `$PWD` 向上查找）；
  配置是扁平 YAML、已被 `.gitignore` 忽略、只填本机；缺少 `GROOT_HOME` 或 `GROOT_URL` 时脚本
  报错退出；值中的 `~`、`$HOME`、`${HOME}` 会展开，相对路径按工作区根解析。
- 目录规则：插件在 `plugins/<插件名>/`（`plugins/` 下以 `_`/`.` 开头的目录不是插件），Agent 在
  `agents/<agent>/`（目录必须直接包含 `agent.md` 才是 Agent）；工作区根固定条目只有
  `.groot-dev.yaml`、`gd`、`AGENTS.md`/`CLAUDE.md`、`.gitignore`、`plugins/`、`agents/`、
  `_tests/`、`docs/` 与 `.` 开头的隐藏目录，根目录不放资产目录。
- 命名：插件 `^[a-z0-9][a-z0-9_-]*$`、不能是 `healthz`、`-` 与 `_` 归一后重名不允许共存；Agent
  `^[A-Za-z][A-Za-z0-9_-]{0,30}$`、不能是 `groot`；Skill 目录名与 `SKILL.md` frontmatter
  `name` 一致且匹配 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`；插件与 Agent 命名空间独立，允许同名。
- **必须使用 Superpowers 流程**（见上表，不得跳过或用自行发挥代替）；未安装时提示用户安装
  （Claude Code 可装 `superpowers@claude-plugins-official`，其他 agent 按其 skills/plugins
  机制），不得绕过。
- **不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或删改
  规则、提示词、资产、文件或无关内容；设计文档写工作区根 `docs/superpowers/{specs,plans}/`。
- 每个插件与 Agent 都必须有使用手册 `README.md`（仓库侧文档，不随发布/部署进入运行目录），
  资产/配置/部署方式改动后必须同步更新手册，并在插件「变更记录」追加条目；手册与实际不一致按
  缺陷处理。读者既有人也可能有 AI：只读该手册与资产目录即可完成准备依赖、配置、部署、验证、
  排错。
- 安全：任何密钥、令牌不写进仓库资产、使用手册、日志、示例或对话记录；仓库资产（`mcp/*.json`、
  `agent.md`、`skills/*/SKILL.md`）里机器路径与凭证一律写 `__VAR__` 占位符（在 `.groot-dev.yaml`
  同名变量），或用 `${ENV}` 由 Groot 进程环境注入；手册只写变量名、含义、获取途径与
  `<your-xxx>` 占位；不把 `.groot-dev.yaml` 提交进仓库。
- 两种占位符不可混淆：`__UPPER_SNAKE__` 由 `./gd agent deploy` 按 `.groot-dev.yaml` 同名变量
  渲染（只处理 `__[A-Z][A-Z0-9_]*__`，不改 `${VAR}`，值按原样渲染）；`${ENV}` 由 Groot 运行期
  展开，只用于 MCP 配置的 `args`/`env`/`headers` 值；机器路径、随本机变化的值与凭证由 AI 判定用
  `__VAR__`（凭证也可用 `${ENV}`），协议常量、子命令、固定 flag、固定超时等固定参数直接写死，
  拿不准按「随本机变化/需保密」处理，不用问用户“哪些字段保密”。
- 不读写 `$GROOT_HOME` 下不属于本次部署/发布目标的内容（共享 `.venv` 只读复制到 `_tests/.venv`，
  不修改它；不自动触碰其它插件/Agent 目录与配置）。
- 本技能内的示例与模板只用通用占位（`<agent>`、`<插件名>`、`demo-agent` 等），不出现具体
  工程的 Agent/插件资产、真实密钥或机器绝对路径。
- 脚本只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只提醒；用户确认后
  才重启 Groot（Web 界面「设置 → 集群管理 → 重启」，或命令行终止监督进程后按原方式启动
  `groot`，再用 `$GROOT_URL/web/health` 确认恢复）。
- 生效方式：插件不热加载，发布后必须重启 Groot；Agent 的 `agent.md`、`mcp/` 改动需重启 Groot，
  `skills/` 下一次请求即生效。

### 插件硬约束

- 新建：`./gd plugin new <插件名>` 调 `groot plugins create` 建骨架、移入 `plugins/<插件名>/`
  并真实复制回宿主，建 `_tests/<插件名>/` 与 `README.md` 骨架（由 `templates/plugin/plugin-readme.md`
  替换 `<插件名>`）；`config.example.yaml`/`.json` 在设计确认需要配置时按需创建；
  `plugins/<插件名>/config.yaml`/`.json` 被 git 忽略但随发布复制。
- 工作区是唯一源码；`./gd plugin publish` 真实复制到 `$GROOT_HOME/plugins/<插件名>`（宿主是
  独立副本，直接改宿主会被下次发布覆盖）；插件目录名 = 插件名 = 宿主目录名 = URL 段 =
  `plugin.yaml` 权限键，逐字一致，不做 `-`/`_` 换算；唯一访问路径 `/plugins/<插件名>`（子路径
  不注册）；`healthz` 保留。
- 目录契约：`app/__init__.py`（必需，可空）、`app/main.py`（必需）、`requirements.txt`、
  `README.md`（必需，不随发布复制）、有配置时 `config.example.yaml`/`.json`（必需，不随发布
  复制）、本机 `config.yaml`/`.json`（git 忽略，随发布复制）、可选 `models/`（git 忽略，随发布
  复制，用 `__file__` 定位）；插件目录不建 `.venv`、不放测试（测试在 `_tests/<插件名>/`）；
  发布排除 `.git`、`__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、
  `config.example.*`。
- 依赖：`fastapi`/`uvicorn`/`python-multipart` 由共享 `$GROOT_HOME/plugins/requirements.txt` 与
  `$GROOT_HOME/plugins/.venv` 提供，插件 `requirements.txt` 不重复声明；所有插件共享同一
  `.venv` 与进程，依赖版本必须互相兼容；业务依赖装进共享 `.venv`（`bin/python -m pip`），
  Groot 进程与 `./gd plugin dev` 都用它运行插件；测试只跑工作区 `_tests/.venv`（共享 `.venv`
  的副本，不可搬迁，入口脚本 shebang 指向原路径），脚本一律用 `_tests/.venv/bin/python -m pip`
  / `-m pytest` 调用，不直接调用 `bin/pip`、`bin/pytest`；工作区不维护测试 `requirements.txt`；
  SDK 取 `$GROOT_HOME/plugins/.sdk/<最新版本>`，由 `_tests/conftest.py` 自动注入。
- 入口契约：`app/main.py` 只允许 `handle`（必需）、`METHODS`、`startup`、`shutdown` 四个顶层
  成员；`handle` 可同步/异步、按 FastAPI 规则处理参数与返回；`METHODS` 缺省 `["POST"]`；
  `startup`/`shutdown` 无参数，重资源只在 `startup` 创建与校验、`shutdown` 释放；禁止
  `@app.get`/自建 FastAPI、绑端口、起 uvicorn、操作 stdin、实现 `/healthz`、改根 logger/信号
  处理器/进程级环境；内部模块一律相对导入。
- 请求/响应契约：参数作用域覆盖 query/header/cookie/JSON body/form/file 与身份
  `Depends(groot_identity)`；Pydantic 模型 → JSON body、裸基础类型 → 查询参数；校验失败 400；
  业务接口返回 `dict` 或 Pydantic；需状态码/响应头/Cookie 时用 `Response`/`JSONResponse`；
  业务错误一律抛 `APIError`（400 `invalid_request_error`、404、409、503
  `code="plugin_unavailable"`）；调用方身份用 `Depends(groot_identity)` 读
  `caller`/`tenant_id`/`user_id`/`request_id`/`plugin`，不自行验签或查 API Key，不把
  `X-Groot-*` 声明为业务参数；不手动设 `Content-Length`、不用 `X-Groot-*` 自定义头、响应头值
  必须 ASCII；请求体上限 200 MiB，大文件校验声明大小并限制读取量。
- 并发/流式：共享 GIL/CPU，不无限扩线程/子进程；CPU 密集用 `await asyncio.to_thread(...)`；
  流式用 `StreamingResponse`（SSE/NDJSON/分块），主动写结束事件并在 `finally` 清理，SSE 带
  `Cache-Control: no-cache`、`X-Accel-Buffering: no`；不支持 WebSocket，不声明 `Upgrade`、不
  伪装 WS。
- 日志：必须 `from groot_plugin_sdk import get_logger`、`log = get_logger(__name__)`；禁止标准库
  logging/`basicConfig`/`addHandler`/`print`/自建 logger/改根 logger 或处理器；日志级别与格式
  由 Groot `logging` 配置与 dev 参数控制；查日志用 `groot tail -n 100 -k <插件名>`；
  `_tests/test_plugin_logging.py` 做 AST 检查。
- 一致性：同一含义的标识符在 Python 字段、JSON 属性、请求参数中同名。
- 权限与超时：脚本不读写 `$GROOT_HOME/plugins/plugin.yaml`；权限由用户按插件 README 片段手工
  配置（默认 `all`，按最小权限），权限点 `chat`/`status`/`detail`/`history`/`delete`/`session`/`all`；
  `startup_timeout`/`request_timeout`/`stop_timeout` 缺省 180s/120s/30s；改动后重启 Groot。
- 开发调试：`./gd plugin dev <插件名>`（`--log-level`/`--log-levels`/`--log-format`，映射
  `GROOT_PLUGIN_LOG_LEVEL`/`LEVELS`/`FORMAT`），调试路径 `/<插件名>`；dev 不校验 API Key/权限、
  不经过 Groot 代理，不能替代真实联调；端口以 stderr 或 stdout `GROOT_PLUGIN_READY` 为准；日志
  默认 `[<插件名>]` 前缀、JSON 格式每行 `GROOT_PLUGIN_LOG {...}`。
- 测试：测试放 `_tests/<插件名>/`；`_tests/conftest.py` 读取配置、注入最新 SDK，提供
  `client_for(name)`（需 `with`，路径 `/<名>`）、`internal_token`、`groot_base_url`、
  `groot_api_key`、`_clean_log_env`；`pytest.ini` 用 `--import-mode=importlib`、
  `testpaths = _tests`；必须替换真实模型后端（不下载模型、不依赖 GPU、不访问外网）；缺
  `pytest`/`httpx` 时 `test.sh` 用 `bin/python -m pip install` 自动补装；测试环境缺共享 `.venv`
  时提示先 `groot plugins init`；`./gd plugin test` 带路径参数时不自动附加 `_tests`，便于只跑
  单个文件。
- 发布/删除：发布后必须重启 Groot（脚本只提醒）；`./gd plugin remove <插件名>` 默认只打印将删
  路径（`plugins/<插件名>`、`$GROOT_HOME/plugins/<插件名>`、`_tests/<插件名>`），`--yes` 才
  执行，并提醒手工删 `plugin.yaml` 权限键、清理共享 `.venv` 依赖、重启 Groot。
- 源码缓存：只读参考，不在其中运行脚本、不修改/推送；`./gd plugin spull` 从
  `zfd81/groot.git` 的 `master` 同步（不含 `.git`，失败保留原缓存）；动手前读
  `docs/plugin-development.md`、`README.md` 7.8 节、`internal/plugin/`、`internal/plugin/sdk/`；
  与 `references/` 冲突时以缓存官方文档与当前 `groot --version` 为准。
- 插件用户手册：按 `plugin-readme-spec.md` 固定骨架（标题逐字、顺序固定）：速查、认证与权限、
  入参、出参、错误、流式协议（如适用）、安装与部署（前置条件、安装业务依赖、配置、模型/资源
  （如适用）、发布与重启、部署后自检、权限与超时）、本地调试、限制与注意事项、排错、示例与
  验收、变更记录；每节必答问题与写作规则/自检清单整体保留；代码改了手册没改视为任务未完成。

### Agent 硬约束

- `agent.md`：目录名即 Agent 名；非默认 Agent 的 `description` 必填非空（否则启动时跳过并
  ERROR）；`model` 可选且必须是 Web 界面配置过的模型名；`agents` 是唯一委派声明（省略 = 可
  委派给所有其他 Agent，不需要委派必须显式 `agents: []`，空值等同 `[]`；含自身、`groot` 或
  未加载名字的项被忽略并 ERROR）；**正文禁止写委派内容**（`call_agent`、`agent_name`/`task`、
  可委派名单、路由说明、调用步骤、上下文提醒、「委派要求」等），正文只写自身职责/工具/Skill/
  步骤/输出/约束/结果整合；正文拼接顺序为 `agent.md` 正文 → 调用方 system 消息 → Groot 自动追加
  的委派说明（仅当有可委派对象时）；不写平台通用说明、寒暄、重复 Skill 细节、“新增/相比之前”
  对比措辞；`agent.md` 只在启动时读取，改动/新增需重启 Groot；
  运行期删除/改名不影响已加载定义；拆多 Agent 调用链尽量浅、仅必要拆分；被委派方看不到历史
  上下文。
- Skill：只扫描 `skills/` 一级子目录的 `SKILL.md`；frontmatter `name` 必填非空且与目录名一致
  （正则见公共）；`description` 常驻模型上下文、必须写清触发场景；`dependencies` 不生效；
  `context`（`inline` 默认/`fork`/`fork_with_context`）、`agent`、`model` 按当前 Groot 版本文档
  使用；正文引用相对路径以 BaseDirectory 转绝对路径；Skill 每次请求实时扫描（增删改下一请求即
  生效，无需重启）；只对所属 Agent 可见，多 Agent 共用用相对符号链接不复制；一个 Skill 只做
  一件事；一律手写 Skill（操作指令写进 `SKILL.md` 与辅助文件），无生成物规则。
- MCP：文件 `<agent>/mcp/<name>.json`，同 Agent 内 `name` 唯一（建议文件名 = name）；
  `isActive` **必须显式 `true`**；`type` 只支持 `stdio`/`sse`/`streamable_http`；`tools` 省略或
  `[]` 放行全部、写了则精确区分大小写放行；`error_policy` `report`（默认）/`abort`、
  `timeout_seconds`、`max_consecutive_failures`、错误信封 `groot_tool_error` 及 `code` 列表；
  多 Agent 共用 MCP 配置用相对符号链接；改 `mcp/` 任何文件需重启 Groot；若 MCP 依赖预先存在的
  本地目录/外部组件，在手册「部署步骤」写明创建/对齐方式、设计文档记录依赖来源与失败表现；新
  MCP 涉及新依赖/凭证/权限时在设计文档写清来源、最小权限范围与失败表现。
- stdio MCP：机器相关 `command` 必须 `__VAR__` 占位符（自定义如 `__MY_MCP_BIN__`），标准
  系统命令可直接写绝对路径（如 `/bin/sh`，参数用占位符）或 PATH 命令名；不能写 `~` 或相对路径；
  Groot 不对 `command` 做环境变量展开；`args`/`env` 值支持 `${VAR}`；`env` 只引用变量名或
  `__VAR__` 占位符，禁止硬编码密钥。
- 远程 MCP：`baseUrl` 必填（Groot 不展开环境变量，随环境变化用 `__VAR__`）；`headers` 值支持
  `${VAR}`（凭证由 Groot 进程环境注入）；不覆盖 `Content-Type`/`Mcp-Session-Id`/
  `Mcp-Protocol-Version` 等传输层必需头。
- 占位符判定规则（AI 负责，不问用户“哪些字段保密”）：读 MCP 文档/`--help`/源码判定——机器
  路径、随本机变化的地址/端口/凭证 → `__VAR__`（并在 `.groot-dev.yaml` 加同名变量）；凭证也可
  在 `args`/`env`/`headers` 用 `${ENV}`；协议常量、子命令、固定 flag、固定超时、非敏感固定参数
  → 直接写死；拿不准按「随本机变化/需保密」处理；把变量名、含义、获取方式告诉用户并同步到
  `<agent>/README.md` 第 4 节（只写变量名与获取途径，不写值）；`.groot-dev.yaml` 不改脚本即可
  支持任意新变量。
- 校验（`./gd agent check`）：输出 `[PASS]`/`[FAIL]` 行，全部通过输出 `结果: 通过`，否则
  `结果: 失败` 并退出 1；覆盖 Agent 命名、`agent.md` frontmatter（description 非空、`agents`
  不含自身/`groot`、列表形式）、Skill 目录/name/description、MCP JSON 语法/顶层对象/name 唯一/
  `isActive` 显式 true/type/stdio `command` 合规/远程 `baseUrl` 非空、README 7 个核心章节、
  `TODO`/`@AGENT_NAME@`/`@SKILL_NAME@` 残留（`agent.md`、`README.md`、`skills/*/SKILL.md`）、
  占位符在配置中已定义、密钥特征（JWT、`sk-`、长十六进制）与机器
  绝对路径（用户主目录、卷挂载、系统 home 目录形态）扫描；`./gd agent check <agent>` 只校验
  指定 Agent，指定未知 Agent 报错。
- 部署（`./gd agent deploy`）：`--dry-run` 只预览（rsync itemize）；预检所选 Agent 的
  `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 所有 `__VAR__` 已定义且非空，失败在写入前中止；
  rsync 到 `$GROOT_HOME/agents/<agent>/`（`--exclude '/README.md'` 只排除根级 README，
  `skills/*/README.md` 保留），随后渲染目标中的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md`；
  增量覆盖不删除目标多出的文件，目标里旧的根级 `README.md` 需人工删除；未知目标（无
  `agent.md`）报错退出；`GROOT_HOME` 不存在报错；不自动重启，打印生效提示与健康命令，向用户
  确认后重启。
- 冒烟（`./gd agent smoke [agent]`，默认 `groot`）：三层——健康检查（免认证，`GET /web/health`，
  任一 MCP 带 `error` 即失败）/ API 层（`GROOT_API_KEY`：`GET /models`、`POST
  /chat/completions` 带 `agent_name`）/ Web 层（`GROOT_SESSION`：`GET /web/tools`、`GET
  /web/skills` + `X-Agent-Name`）；凭证优先级环境变量 > `.groot-dev.yaml`（`GROOT_URL`/
  `GROOT_API_KEY`/`GROOT_SESSION`）；缺凭证的层打印「跳过」，输出 `结果: 部分通过（跳过 N 层：
  <层名列表>；跳过不等于通过）` 退出 0，全部层执行且通过才是 `结果: 通过`，任一层失败 `结果: 失败` 退出 1；
  依赖 `curl`/`jq`；Web 登录 Cookie 从浏览器 `/ui/` 登录复制，环境变量优先，也可写在本机
  `.groot-dev.yaml`，不要写进仓库文件或 Agent 资产（`agent.md`、`skills/*/SKILL.md`、`mcp/*.json`）。
- 删除（`./gd agent remove`）：默认只打印将删路径（工作区 `agents/<agent>` 与
  `$GROOT_HOME/agents/<agent>`），`--yes` 才删；先确认含 `agent.md`；`groot` 与非法名拒绝；
  提示重启 Groot。
- 运行期接口（验证用）：`/web/health` 免认证；`/web/agents`、`/web/tools`、`/web/skills` 需
  Web 登录 Cookie，后两者用 `X-Agent-Name:<agent>`；`POST /chat/completions` 路径不带 `/v1`，
  需 `Authorization: Bearer <API Key>`，请求体 `user`/`messages`/`agent_name`/`session_id`。
- Agent 使用手册：7 个核心章节骨架（标题允许同义与额外小节）、每节必答问题、写作规则（事实
  来自资产、示例必须验证或标注未执行、不写密钥/机器路径、变量名用反引号裸写不用
  `__UPPER__` 语法、面向人和 AI、中文、不写内部提示词取舍）、自检清单整体保留；自定义 MCP
  写自己的可执行文件/参数。
