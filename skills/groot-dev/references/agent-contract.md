# Groot Agent 资产契约

本文件是 Groot 读取 Agent 资产的格式与运行期行为约束。违反会导致「文件存在但模型看不到 /
加载失败」。以 Groot 官方文档与当前版本为准。

Agent 目录位于工作区 `agents/<agent>/`：

```text
agents/<agent>/
├── agent.md                 # 必需：frontmatter（description/agents/model）+ 系统提示词正文
├── README.md                # 必需：使用手册（仓库侧文档，不随部署发布）
├── mcp/
│   └── <name>.json          # 可选：每个 MCP 一个文件，name 同 Agent 内唯一
└── skills/
    └── <name>/
        ├── SKILL.md         # 必需：frontmatter name 与目录名一致 + 操作指令
        └── ...              # 可选：该 Skill 的辅助文件（相对 SKILL.md 引用）
```

部署时把 `agent.md`、`mcp/*.json`、`skills/<name>/` 下全部文件复制到
`$GROOT_HOME/agents/<agent>/`；只有 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 会渲染其中的
`__VAR__` 占位符，其它 Skill 辅助文件原样复制（不渲染）。Agent 根级 `README.md` 不部署
（`skills/*/README.md` 保留）。当多个 Agent 通过相对符号链接共用 MCP/Skill 文件时，被引用的
Agent 也需要一并部署（或运行 `./gd agent deploy` 部署全部），否则宿主中会出现悬空链接，且
deploy 会跳过渲染悬空链接。

## 1. Agent 定义 `agent.md`

```markdown
---
description: 一句话说明用途（出现在其他 Agent 的委派清单里，模型据此选择）
model: 模型名称（可选，必须是 Web 界面配置过的模型名）
agents: [可委派的 Agent 名单]   # 省略 = 可委派给所有其他 Agent；[]（或键存在但值为空）= 不委派；不需要委派时必须显式写 []
---

系统提示词正文（角色与目标 → 可用工具及何时用 → 工作步骤 → 输出格式 → 约束与失败处理）。
```

- 目录名即 Agent 名：匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`（最长 31 字符），不能叫 `groot`。
  插件与 Agent 分属 `plugins/` 与 `agents/` 两个独立命名空间，允许同名。
- 除默认 Agent `groot` 外，`description` **必填且非空**，否则启动时被跳过并记 ERROR。
- `agents` 中出现自身、`groot` 或未加载的名字时该项被忽略并记 ERROR。
- `agents` 是**唯一的委派声明**：**省略 `agents` 键 = 可委派给所有其他 Agent**；**不需要委派时
  必须显式写 `agents: []`**（写成 `agents:` 且值为空等同 `[]`）。可委派名单非空时，Groot 自动
  挂载 `call_agent` 工具（含 `agent_name`/`task` 参数与可委派名单），并把委派说明（可委派名单
  及各自的 description、使用时机、`task` 必须自带完整上下文的提醒）追加到系统提示词；名单为空
  时不挂工具、也不追加说明。
- **正文禁止写委派内容**：不要写 `call_agent`、`agent_name`/`task` 等调用机制，不要写可委派
  名单、按场景交给哪个 Agent 的路由说明、调用步骤、传参方式、上下文提醒或「委派要求」段落。
  这些都由 Groot 根据 `agents` 自动注入，写进正文会重复、冲突，诱导模型输出错误的工具调用或
  正文；`agents: []` 时更会诱导模型调用根本不存在的 `call_agent`。
- 正文只写自身角色与职责边界、可用工具/Skill、工作步骤、输出格式、约束与结果整合规则（如
  不编造、失败如实说明、保留来源标注）；不要写其他 Agent 的调用或分工说明。
- 正文拼接顺序：`agent.md` 正文 → 调用方 system 消息 → Groot 自动追加的委派说明（仅当有可委派
  对象时）；空段落跳过。
- 不写平台通用说明、寒暄；不重复 Skill 里会展开的细节；不写「新增/相比之前」这类对比措辞。
- **`agent.md` 只在启动时读取一次**：改动 `agent.md`、`agents`、`model` 都要重启 Groot；
  运行期删除/改名不影响已加载定义。新增 Agent 目录后必须重启才可见。
- 拆多 Agent 时调用链尽量浅，只在需要隔离上下文、专用模型或独立职责时才拆；被委派方看不到
  历史上下文（Groot 自动说明，不用写进正文）。

## 2. Skill `skills/<name>/SKILL.md`

```markdown
---
name: skill-name          # 必填、非空，与目录名一致；模型枚举 Skill 的唯一来源
description: "一句话写清什么时候必须使用本 Skill"  # 常驻模型上下文，决定模型是否加载
---

操作指令：什么时候用 → 输入 → 步骤 → 输出 → 失败处理。
```

- 只扫描 `skills/` 的**一级子目录**下的 `SKILL.md`（文件名固定）；嵌套目录不会加载。
- `name` 必填、非空，与目录名一致，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`；`description` 必填
  且写清触发场景（`name`、`description` 是模型可见信息，`description` 常驻模型上下文）。
- `dependencies` 字段不生效，需要依赖就写进正文步骤；`context`（`inline` 默认 / `fork` /
  `fork_with_context`）、`agent`、`model` 等字段按当前 Groot 版本文档使用；正文引用相对路径时
  以加载时返回的 BaseDirectory 转绝对路径。
- Skill 一律手写：操作指令、输入、步骤、输出与失败处理写进 `SKILL.md` 正文与辅助文件。
- **Skill 目录每次请求实时扫描**：新增/修改/删除下一次调用即生效，不需要重启。
- Skill 只对自己所属 Agent 可见；多个 Agent 共用时用相对符号链接，不要复制多份。
- 一个 Skill 只做一件事；多步骤流程在正文写顺序。

## 3. MCP 配置 `mcp/<name>.json`

```json
{
  "name": "my-mcp",
  "type": "stdio",
  "description": "自定义 MCP 服务器",
  "isActive": true,
  "error_policy": "report",
  "command": "__MY_MCP_BIN__",
  "args": ["serve"],
  "env": {},
  "tools": [{"name": "my_tool"}]
}
```

- `isActive` **必须显式写 `true`**；省略或 `false` 时不会连接、不出现在健康检查中。
- `type` 只支持 `stdio`、`sse`、`streamable_http`。
- `stdio`：`command` 对机器相关可执行文件写 `__VAR__` 占位符（部署时渲染为绝对路径，自定义
  MCP 如 `__MY_MCP_BIN__`；变量在 `.groot-dev.yaml` 加同名键）；标准系统命令可直接写绝对路径
  （如 `/bin/sh`，由 `args` 里的占位符传入实际参数）；也可写 PATH 中的命令名。不能写 `~` 或
  相对路径。Groot 不对 `command` 做环境变量展开。`args`、`env` 的值支持 `${VAR}` 环境变量展开。
- `sse` / `streamable_http`（远程 MCP）：写 `baseUrl`（必填，Groot 不对它做环境变量展开，随环境
  变化时用 `__VAR__` 占位符）、`headers`（值支持 `${VAR}`，凭证由 Groot 进程环境注入）。不要
  覆盖 `Content-Type`、`Mcp-Session-Id`、`Mcp-Protocol-Version` 等传输层必需请求头。示例见
  `templates/agent/mcp-remote.json`。
- `tools` 省略或 `[]` = 放行该 MCP 报告的全部工具；写了只放行列出的名字（精确、区分大小写）。
- 同一 Agent 内 `name` 唯一，建议文件名与 `name` 一致；不同 MCP 工具同名时后加载覆盖先加载。
- `env` 只能引用变量名或 `__VAR__` 占位符，禁止硬编码密钥。
- 若 MCP 依赖预先存在的本地目录或外部组件，在 `<agent>/README.md`「部署步骤」写明创建/对齐
  方式，并在设计文档记录依赖来源与失败表现。
- 新 MCP 涉及新的外部依赖、凭证或权限时，在设计文档写清来源、最小权限范围与失败表现。
- `error_policy`：`report`（默认）工具失败返回 `error: true` 的工具结果，本轮继续；
  `abort` 失败即终止整轮。另有 `timeout_seconds`、`max_consecutive_failures`。
  错误信封：`{"type":"groot_tool_error","code":"...","message":"...","detail":"..."}`，
  `code` 如 `tool_execution_error`、`tool_timeout`、`tool_unavailable`、`tool_not_found`、
  `tool_arguments_invalid`。
- **修改 `mcp/` 下任何文件都需要重启 Groot** 才生效。
- 多个 Agent 复用同一 MCP 配置时使用相对符号链接，不复制多份。

## 4. 运行期接口（验证用）

- `GET /web/health`：免认证，报告默认 Agent `groot` 的 LLM / MCP / Skills 状态，排查 MCP 是否
  连上的第一入口。
- `GET /web/agents`、`/web/tools`、`/web/skills`：需要 Web 登录 Cookie；`/web/tools`、
  `/web/skills` 用请求头 `X-Agent-Name: <agent>` 指定 Agent（默认 `groot`）。
- `POST /chat/completions`：OpenAI 兼容，路径**不带 `/v1`**；需要
  `Authorization: Bearer <API Key>`，请求体用 `user`、`messages`、`agent_name`、`session_id`。
