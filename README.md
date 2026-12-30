# groot-dev

Groot 开发技能（标准 Agent Skill）：在**同一个工作区**里开发 Groot **插件**与 Groot **Agent（智能体）**。
核心是 [`skills/groot-dev/SKILL.md`](skills/groot-dev/SKILL.md)，不依赖特定智能体：任何支持
Agent Skills（`SKILL.md` + `scripts/` + `references/` + `templates/` 目录约定）的 agent 都可以
使用（Claude Code、Codex、Cursor 等）。

安装后即可在**任意目录**用自然语言与 AI 对话，配合 Superpowers 完成：

- **应用集成**：用 Groot 开发 AI 应用——在应用建立前的设计与架构阶段引入 Groot（对外接口、
  认证、返回格式、SSE、错误信封、注意事项与架构检查清单）；
- **Groot 插件**：创建、修改、调试、测试、发布、删除；
- **Groot Agent（智能体）**：创建、修改、添加通用 MCP、校验、部署、冒烟、删除，以及维护使用手册；
- **公共**：初始化工作区、同步 Groot 官方源码、维护工作区规则。

工作区由本机配置 `.groot-dev.yaml` 标识，入口命令是工作区根目录的 `./gd`（`./gd plugin ...`
插件域、`./gd agent ...` Agent 域、`./gd env`）。工作区不再是某个专属工程：插件放
`plugins/<插件名>/`，Agent 放 `agents/<agent>/`，两者各在自己的容器里互不干扰。

下文把 **Groot 插件** 简称“插件”，把 **Groot Agent（智能体）** 简称“Agent”；两者是两类独立
资产，分别使用 `./gd plugin ...` 与 `./gd agent ...` 命令，目录、文件格式、发布/部署方式与
校验规则都不同。

## 前置条件

- 本机已安装 `groot` 命令（`groot --version` 可用），并可重启本地 Groot（Web 界面「设置 →
  集群管理 → 重启」或命令行重启）。
- 插件开发需先执行 `groot plugins init`，生成共享 `$GROOT_HOME/plugins/.venv` 与基础依赖
  （`fastapi` / `uvicorn` / `python-multipart`）；发布插件还需要 `rsync`。只用 Agent 命令不受
  共享 `.venv` 影响。
- Agent 校验 `./gd agent check` 需要 `jq`；冒烟 `./gd agent smoke` 需要 `curl` 与 `jq`。
- `bash` 与 `python3`（脚本入口与工作区测试用）。
- 所用 agent 已安装 Superpowers 或兼容技能集（Claude Code 可装
  `superpowers@claude-plugins-official`；Codex、Cursor 等按各自的 skills/plugins 机制安装），
  并启用对应的流程技能（brainstorming、writing-plans、test-driven-development 等）。未安装时
  技能会提示安装，不会绕过流程。
- 调用业务接口需要在 Groot Web 界面「设置 → API Keys」创建 API Key；核对 `/web/tools`、
  `/web/skills` 需要浏览器登录后的 Web 会话 Cookie。
- 使用 `npx skills` 安装需要 Node.js / `npx`；手动安装需要 `git`。

## 安装、升级与卸载

### 安装

用 [skills](https://github.com/vercel-labs/skills) CLI 安装（推荐全局安装，任意目录都能用）：

```bash
npx skills add zfd81/groot-dev -g          # 全局安装，按提示选择要安装到的 agent
npx skills add zfd81/groot-dev             # 不加 -g 时按 CLI 提示选择安装范围（如项目级）与 agent
npx skills list                            # 确认已安装
```

安装后在所用 agent 中新开会话即可加载本技能；若 AI 没有主动识别，在需求里明确说“使用
`groot-dev` 技能”。

也可以手动安装（`git clone` 后软链或复制到所用 agent 的技能目录）：

```bash
git clone https://github.com/zfd81/groot-dev.git
mkdir -p ~/.agents/skills
ln -s "$PWD/groot-dev/skills/groot-dev" ~/.agents/skills/groot-dev
# 其它 agent 按需再软链或复制到自己的技能目录，常见位置：
# ~/.claude/skills/groot-dev、~/.codex/skills/groot-dev、
# ~/.cursor/skills/groot-dev、~/.gemini/skills/groot-dev
```

技能目录自包含：`SKILL.md`、`scripts/`、`references/`、`templates/`。工作区入口 `./gd` 会自动
定位已安装的技能目录，顺序为：环境变量 `GROOT_DEV_SKILL` → 各 agent 标准技能目录
`~/.agents/skills/groot-dev`、`~/.claude/skills/groot-dev`、`~/.codex/skills/groot-dev`、
`~/.cursor/skills/groot-dev`、`~/.gemini/skills/groot-dev` → Claude 插件缓存
`~/.claude/plugins/cache/*/groot-dev/*/skills/groot-dev`（按版本取最新）→ `gd` 内嵌的绝对路径。
下文命令里的 `<技能目录>` 指已安装的技能目录；装在非常规位置时设 `GROOT_DEV_SKILL=<路径>` 即可。

### 升级

```bash
npx skills update groot-dev                # 只升级本技能（全局安装时可加 -g）
npx skills update                          # 或更新全部已安装技能
# 手动安装（软链/复制自 git 仓库）时，在仓库里拉取最新代码：
# git -C <groot-dev 克隆目录> pull --ff-only
```

升级只更新技能本身的脚本、参考文档与模板：

- 已有工作区的 `.groot-dev.yaml`、各插件/Agent 源文件、`docs/` 不受影响；已发布的插件与已部署
  的 Agent 也不会自动变化。
- 新的骨架/模板只对之后新建的插件/Agent 生效；已有资产建议升级后跑一次 `./gd agent check` 与
  `./gd plugin test`，按需修改后再 `./gd plugin publish` / `./gd agent deploy`。
- 如果技能目录位置变了（或用了非常规安装目录），重新运行一次 `init.sh`（会保留已有
  `.groot-dev.yaml`，重写 `./gd`、补齐缺失的规则块并幂等追加 `.gitignore` 条目；已有
  `<!-- groot-dev:start -->` 规则块不会覆盖）或设置 `GROOT_DEV_SKILL`。
- 已有工作区 `AGENTS.md`/`CLAUDE.md` 里的 `<!-- groot-dev:start -->` 到 `<!-- groot-dev:end -->`
  规则块不会随升级自动刷新（`init.sh` 只补新块，不覆盖已有标记块）；需要同步时删除旧块内容后
  重跑 `init.sh` 或按技能目录 `templates/workspace-rules.md` 手工更新（保留块外原文）。

### 卸载

```bash
npx skills remove groot-dev                # 或直接删除技能目录 / 软链
```

卸载技能只删除技能本身，不会删除工作区与已发布/部署的资产：

- 工作区里的 `.groot-dev.yaml`、`./gd`、`AGENTS.md`/`CLAUDE.md`、`plugins/`、`agents/`、`_tests/`、
  `docs/` 仍在；但 `./gd` 会因为找不到技能目录而无法继续使用，不需要时可自行删除。
- 已发布到 `$GROOT_HOME/plugins/<插件名>/` 的插件与已部署到 `$GROOT_HOME/agents/<agent>/` 的
  Agent 继续留在 Groot 中运行。希望一并清理时，先在卸载前运行 `./gd plugin remove <插件名> --yes`
  或 `./gd agent remove <agent> --yes`；卸载后则手工删除对应宿主目录并重启 Groot。
- `.gitignore` 里追加的条目可以保留，不影响工作区。

## 首次使用与典型对话

在任意目录（新建空目录或已有工程目录）对 AI 说。**应用集成、创建插件与创建 Agent 是不同任务**：
需求里说清是“用 Groot 开发 AI 应用”、“插件”还是“Agent（智能体）”，技能会进入对应流程
（应用集成读 `references/app-integration.md` 做设计与架构引入，不创建资产；插件与 Agent 走
`./gd plugin ...` / `./gd agent ...`）。

**场景一：用 Groot 开发 AI 应用（应用集成）**

> 我要使用 Groot
>
> 新建一个 AI 应用，用 Groot 做 AI 端，功能是……

应用集成是**建立应用前、设计与架构阶段**使用、并贯穿实现与验收的能力：AI 会读
`references/app-integration.md`，把 Groot 的职责边界与能力选型、对外接口（`/chat/completions`、
`/models`、会话 `/sess/*`、流式 SSE、错误信封等）、配置与权限点（`GROOT_URL`/`GROOT_API_KEY`
取自 `.groot-dev.yaml`）、会话/并发/流式设计写进设计与架构，并在设计文档写一节「Groot 集成
设计」；默认“应用后端直接通过 HTTP API 调用 Groot、前端不持有 API Key”。实现完成后按文档的
验收清单核对。应用架构确定后如需专属 Groot Agent/插件，再进入下面的创建 Agent / 创建插件流程。

**场景二：创建 Groot 插件**

> 我要创建一个 Groot 插件，叫 my-search，作用是……

**场景三：创建 Groot Agent（智能体）**

> 我要创建一个叫 my-agent 的 Groot Agent（智能体），作用是……

技能会先定位或初始化工作区：当前目录向上能找到 `.groot-dev.yaml` 就直接使用该工作区；找不到
时向用户确认 `GROOT_HOME`（默认 `~/.groot`）、`GROOT_URL`（默认 `http://localhost:8080`）、
`GROOT_API_KEY`（可空）三项，再运行 `bash <技能目录>/scripts/init.sh --groot-home ... --url ...
--api-key ...`，在当前目录生成 `.groot-dev.yaml`、`gd`、`AGENTS.md`、`CLAUDE.md` 与
`.gitignore` 条目。之后按 Superpowers 流程走完整个开发：

- **插件**：设计 → 计划 → 实现 → 测试 → 插件用户手册 → 发布到宿主（`./gd plugin publish`）；
- **Agent**：设计 → 计划 → 写 `agent.md` / `skills/` / `mcp/` → 静态校验 → 使用手册 → 部署到
  宿主（`./gd agent deploy`）→ 冒烟。

需要重启 Groot 时会提醒你。其他变量不预置、没有固定清单：资产里用到什么 `__VAR__` 占位符，
就在 `.groot-dev.yaml` 追加同名变量。

常见说法示例（按应用集成、插件与 Agent 分开列出）：

**应用集成（用 Groot 开发 AI 应用，建立应用前使用）**

| 你想做的事 | 可以直接说 |
|---|---|
| 用 Groot 做应用 AI 端 | “我要使用 Groot” / “新建一个 AI 应用，用 Groot 做 AI 端” |
| 在架构里接入 Groot | “设计这个应用的架构，AI 端用 Groot” |
| 设计阶段核对接口 | “用 Groot 调对话和流式，接口怎么接、返回什么格式” |

**公共（工作区与源码）**

| 你想做的事 | 可以直接说 |
|---|---|
| 初始化工作区 | “把当前目录初始化为 Groot 开发工作区，`GROOT_HOME` 是 `~/.groot`” |
| 同步 Groot 官方源码 | “同步 Groot 官方源码” |

**Groot 插件**

| 你想做的事 | 可以直接说 |
|---|---|
| 创建插件 | “创建一个 `my-search` 插件，功能是……” |
| 修改插件 | “给 `my-search` 增加时间范围参数，并更新插件 README” |
| 本地调试插件 | “用 dev 模式启动 `my-search`” |
| 测试插件 | “跑一下 `my-search` 的测试” |
| 发布插件 | “发布 `my-search` 到本地 Groot 并帮我验证” |
| 更新插件手册 | “更新 `my-search` 的插件 README” |
| 删除插件 | “删掉 `my-search` 插件” |

**Groot Agent（智能体）**

| 你想做的事 | 可以直接说 |
|---|---|
| 创建 Agent | “创建一个叫 `my-agent` 的 Groot Agent（智能体），作用是……” |
| 修改 Agent | “修改 `my-agent`：调整……，并更新使用手册” |
| 新增 MCP | “给 `my-agent` 加一个 MCP，位置是 `<可执行文件/地址>`，文档是 `<地址>`” |
| 校验/部署/冒烟 Agent | “校验 `my-agent`，部署到本地 Groot，跑冒烟和真实对话” |
| 更新使用手册 | “更新 `my-agent` 的使用手册” |
| 删除 Agent | “删除 `my-agent`” |

你需要配合提供的信息很少：需求目标、要使用的 MCP 位置与文档（如果有）、本机 Groot 的
`GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY`，以及重启 Groot 的确认。

`init.sh` 生成的文件：

| 文件 | 说明 |
|---|---|
| `.groot-dev.yaml` | 唯一的本机配置（git 忽略）：`GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY` 与资产变量；已存在且未加 `--force` 时保留原文件 |
| `gd` | 工作区入口命令（755），转发到技能目录 `scripts/`；每次用模板重新生成并内嵌技能目录绝对路径 |
| `AGENTS.md`、`CLAUDE.md` | 带 `<!-- groot-dev:start -->` / `<!-- groot-dev:end -->` 标记的工作区规则片段；已有文件保留原文并追加，不重复追加 |
| `.gitignore` | 幂等追加 `.groot-dev.yaml`、`__pycache__/`、`*.py[cod]`、`.venv/`、`_tests/.venv/`、`.pytest_cache/`、`models/`、`.env`、`.DS_Store`、`.superpowers/`、`plugins/*/config.yaml`、`plugins/*/config.json` |

`init.sh` **不**创建 `_tests/`、`plugins/`、`agents/`，**不**复制 `.venv`，**不**触碰
`$GROOT_HOME`（只检查 `groot` 命令与 Superpowers 是否存在并提示），**不**执行 `git init`，
**不**自动 git commit。

## 工作区目录结构

```text
<工作区根>/
├── .groot-dev.yaml          # 唯一本机配置（git 忽略，只填本机）
├── gd                       # 入口命令，转发到技能目录 scripts/
├── AGENTS.md / CLAUDE.md    # 带 <!-- groot-dev:start/end --> 标记的规则片段
├── .gitignore
├── plugins/                 # 插件容器（首次 plugin new 时按需创建）
│   └── <插件名>/            # 插件源码（插件名 = 目录名，逐字一致）
│       ├── app/
│       │   ├── __init__.py  # 必需，可为空
│       │   ├── main.py      # 必需：handle / METHODS / startup / shutdown
│       │   └── ...          # 可选内部模块，一律相对导入
│       ├── requirements.txt # 必需：只列本插件业务依赖
│       ├── README.md        # 必需：插件用户手册（不随发布复制）
│       ├── config.example.yaml / .json  # 有配置时必需（不随发布复制）
│       ├── config.yaml / .json          # 本机实际配置（git 忽略，随发布复制）
│       └── models/          # 可选：模型等重资源（git 忽略，随发布复制）
├── agents/                  # Agent 容器（首次 agent new 时按需创建）
│   └── <agent>/             # 含 agent.md 的目录才是 Agent（目录名 = Agent 名）
│       ├── agent.md         # 必需：frontmatter（description/agents/model）+ 系统提示词正文
│       ├── README.md        # 必需：使用手册（不随部署发布）
│       ├── mcp/
│       │   └── <name>.json  # 可选：每个 MCP 一个文件，name 同 Agent 内唯一
│       └── skills/
│           └── <name>/
│               └── SKILL.md # 必需：frontmatter name 与目录名一致 + 操作指令
├── _tests/                  # 插件测试与测试环境（按需惰性准备）
│   ├── .venv/               # 共享 $GROOT_HOME/plugins/.venv 的副本，仅用于 pytest（git 忽略）
│   ├── conftest.py          # 夹具：client_for(name)、internal_token 等，注入最新 SDK
│   ├── pytest.ini           # --import-mode=importlib、testpaths = _tests
│   ├── test_plugin_logging.py  # 结构测试：插件日志必须用 SDK get_logger
│   └── <插件名>/            # 该插件的测试
└── docs/superpowers/{specs,plans}/  # 设计文档与实施计划
```

**目录规则**

- 工作区根只放固定条目：`gd`、`AGENTS.md`/`CLAUDE.md`、`plugins/`、`agents/`、`_tests/`、
  `docs/`，以及 `.` 开头的文件/目录（如 `.groot-dev.yaml`、`.gitignore`、`.git`、`.superpowers/`）；
  根目录不放插件或 Agent 目录。
- 插件在 `plugins/<插件名>/`：`plugins/` 下不以 `_` 或 `.` 开头的子目录才是插件，插件名 = 目录名，
  匹配 `^[a-z0-9][a-z0-9_-]*$`、不能是 `healthz`、`-` 与 `_` 归一后重名不允许共存。
- Agent 在 `agents/<agent>/`：目录必须直接包含 `agent.md` 才是 Agent，Agent 名 = 目录名，匹配
  `^[A-Za-z][A-Za-z0-9_-]{0,30}$`、不能是 `groot`。
- 插件与 Agent 是两个独立命名空间，允许同名（`plugins/demo` 与 `agents/demo` 互不干扰）。

**插件：开发阶段文件与发布文件**

- 开发阶段才有的（留在工作区，不发布）：`plugins/<插件名>/README.md`、
  `config.example.yaml`/`.json`、工作区 `_tests/` 全部（测试文件、`conftest.py`、`pytest.ini`、
  `test_plugin_logging.py`、`.venv/`）、`docs/superpowers/{specs,plans}/`、`.groot-dev.yaml`、
  `gd`、规则文件。
- 发布到宿主 `$GROOT_HOME/plugins/<插件名>/` 的：`app/`、`requirements.txt`，有则
  `config.yaml`/`.json` 与 `models/`。发布是真实复制（非软链），排除 `.git`、`__pycache__`、
  `*.pyc`、`.DS_Store`、`.venv`、`README.md`、`config.example.*`。工作区是唯一源码，宿主目录是
  独立副本，直接改宿主会被下次发布覆盖。
- 宿主共享、不在插件目录里也不随发布覆盖：`$GROOT_HOME/plugins/.venv`（共享 Python 环境）、
  `$GROOT_HOME/plugins/requirements.txt`（基础依赖 `fastapi`/`uvicorn`/`python-multipart`）、
  `$GROOT_HOME/plugins/.sdk/<最新版本>`（SDK，测试夹具自动注入）、
  `$GROOT_HOME/plugins/plugin.yaml`（权限与超时配置，用户手工维护，脚本不读写）。
- 插件不热加载：发布后必须重启 Groot；唯一访问路径 `/plugins/<插件名>`，插件目录名 = 插件名 =
  宿主目录名 = URL 段 = `plugin.yaml` 权限键，逐字一致。

**Agent：开发阶段文件与部署文件**

- 开发阶段才有的（留在工作区，不部署）：`agents/<agent>/README.md`、工作区
  `docs/superpowers/{specs,plans}/`、`.groot-dev.yaml`、`gd`、规则文件。
- 部署到宿主 `$GROOT_HOME/agents/<agent>/` 的：`agent.md`、`mcp/*.json`、`skills/<name>/` 下全部
  文件。只排除 Agent 根级 `README.md`（`skills/*/README.md` 保留），同时排除 `.DS_Store`、
  `.gitkeep`。
- 部署时对目标中的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 渲染 `__VAR__`；其它文件原样
  复制。增量覆盖，不删除目标目录里多出的文件；运行目录若有旧的根级 `README.md` 需人工删除。
- 生效方式：`agent.md`、`mcp/` 改动需重启 Groot；`skills/` 下一次请求即生效，无需重启。

**本机配置 `.groot-dev.yaml`**

扁平 YAML（顶层 `KEY: value`，不支持嵌套/列表/锚点；支持整行与行内 `#` 注释、单/双引号；
`#` 一律按注释起点处理，所以值里不要出现 `#`；`~`、`$HOME`、`${HOME}` 会展开；相对路径按
工作区根解析）：

```yaml
# 本机 Groot 工作目录（插件根 $GROOT_HOME/plugins，Agent 部署目标 $GROOT_HOME/agents/<agent>）
GROOT_HOME: ~/.groot

# 本机 Groot 服务地址（不带结尾斜杠）
GROOT_URL: http://localhost:8080

# Groot API Key（Web 界面「设置 → API Keys」创建）；为空表示未配置
GROOT_API_KEY: ""

# 资产变量（通用规则，没有固定清单）：
# 资产里每出现一个 __UPPER_SNAKE__ 占位符，就按占位符名字加同名 KEY: VALUE
# MY_MCP_BIN: "/absolute/path/to/your-mcp"
```

`GROOT_HOME`、`GROOT_URL` 缺失时脚本报错退出；`GROOT_API_KEY` 可空；`GROOT_SESSION`（Web 登录
Cookie，供冒烟 Web 层用）环境变量优先，也可写在本机配置（`init.sh` 不生成），不要写进仓库文件或
Agent 资产。`.groot-dev.yaml` 已被 `.gitignore` 忽略，只填本机，不要提交（含本机路径与 API Key）。

**两种占位符（不要混淆）**

| 写法 | 谁替换、何时 | 用途 |
|---|---|---|
| `__UPPER_SNAKE__`（如 `__MY_MCP_BIN__`） | `./gd agent deploy` 按 `.groot-dev.yaml` 同名变量渲染 | 机器路径、随本机变化的值与凭证（部署时） |
| `${ENV}`（如 `${REMOTE_MCP_TOKEN}`） | Groot 运行期展开 | 只用于 MCP 配置 `args`/`env`/`headers` 的值；凭证由 Groot 进程环境注入 |

占位符只有这两种写法。哪些值要写成占位符由 AI 读 MCP 文档/`--help`/源码后判定（见
`skills/groot-dev/references/mcp-cookbook.md`）；仓库资产里不写机器路径与真实密钥。变量缺失或为
空时 `./gd agent deploy` 在预检阶段中止。

## `./gd` 命令表

在工作区根执行（`./gd` 只做分发，脚本位于技能目录 `scripts/`）：

| 命令 | 作用 |
|---|---|
| `./gd plugin new <插件名>` | 创建插件骨架：调 `groot plugins create`、移入 `plugins/<插件名>/`、真实复制回宿主、建 `_tests/<插件名>/` 与 README 骨架；保留旧别名 `create` |
| `./gd plugin dev <插件名> [--log-level ...] [--log-levels JSON] [--log-format ...]` | SDK dev 模式启动单个插件（调试路径 `/<插件名>`，不校验 API Key/权限、不经过 Groot 代理） |
| `./gd plugin test [pytest 参数...]` | 用 `_tests/.venv` 运行 `_tests` 下测试；带路径参数时不自动附加 `_tests` |
| `./gd plugin publish <插件名>` / `./gd plugin publish --all` | 真实复制到 `$GROOT_HOME/plugins/<插件名>`（`--all` 枚举 `plugins/` 下所有插件）；单名与 `--all` 都会先校验 `-`/`_` 归一重名 |
| `./gd plugin remove <插件名> [--yes]` | 删除插件：默认只打印将删路径，`--yes` 才执行 |
| `./gd plugin spull` | 同步 Groot 官方源码（`zfd81/groot.git` 的 `master`）到只读缓存 |
| `./gd plugin sync-venv` | 重新复制共享 `.venv` 到 `_tests/.venv` |
| `./gd agent new <agent>` | 创建 Agent 骨架：`agents/<agent>/` 下的 `agent.md`、`README.md`、`mcp/`、`skills/`；工作区或宿主已有同名目标时报错 |
| `./gd agent check [agent...]` | 静态校验 Agent 资产与使用手册（无凭证也可跑） |
| `./gd agent deploy [--dry-run] [agent...]` | 预检并渲染 `__VAR__`，同步到 `$GROOT_HOME/agents/<agent>/`；省略 Agent 名 = 部署全部 |
| `./gd agent smoke [agent]` | 三层冒烟：健康检查 / API 层 / Web 层（默认 `groot`） |
| `./gd agent remove <agent> [--yes]` | 删除 Agent：默认只打印将删路径，`--yes` 才执行 |
| `./gd env` | 输出可 `eval` 的 export 语句：`eval "$(./gd env)"` |
| `./gd help` | 打印用法 |

常用组合：

```bash
# 插件
./gd plugin new <插件名>
./gd plugin dev <插件名> [--log-level debug] [--log-levels '{"<插件名>":"debug"}'] [--log-format json]
./gd plugin test -v
./gd plugin publish <插件名>
./gd plugin publish --all
./gd plugin remove <插件名>            # 只打印将删除路径；加 --yes 执行
./gd plugin sync-venv
./gd plugin spull
# Agent
./gd agent new <agent>
./gd agent check <agent>
./gd agent deploy --dry-run <agent>
./gd agent deploy <agent>
./gd agent smoke <agent>
./gd agent remove <agent>              # 只打印将删除路径；加 --yes 执行
# 公共
./gd env
```

## 应用集成（用 Groot 开发 AI 应用）概览

**什么时候用**：新建或设计一个 AI 应用，说“我要使用 Groot / 用 Groot 做 AI 端 / 用 Groot 开发
AI 应用”时。定位在**应用建立前、设计与架构阶段**：让 AI 在设计里就把 Groot 作为应用的 AI 端，
而不是写代码时再临时对接。本阶段**不创建 Agent 或插件**；应用架构确定后如需专属 Groot
Agent/插件，再走下面的插件/Agent 流程。

**技能会做什么**：

1. 定位或初始化工作区，读取 `.groot-dev.yaml` 的 `GROOT_URL`、`GROOT_API_KEY`；
2. 读 `references/app-integration.md`（职责边界、能力选型、配置项、接口参考、错误映射、会话/
   并发/流式设计、安全与运维、测试验收与排错、Agent/插件衔接、curl 示例）；
3. 用 `brainstorming` 完成应用设计与架构：按能力选型决策表选接口/Agent/插件，并在设计文档里写
   一节「Groot 集成设计」，按架构设计检查清单逐条确认 Groot 承担哪些 AI 能力、调用层与 Key
   保管、配置项、流式透传与取消、会话 ID 持久化与并发、默认 Agent 还是指定 `agent_name`、错误
   映射与降级、健康检查等；
4. 应用实现时由应用后端按文档对接 Groot，实现完成后按文档的验收清单逐项核对、按排错速查排查；
   架构定了之后若需要专属 Agent/插件，再按对应流程开发，并把 Agent 名、插件路径与权限写进
   应用配置。

**推荐接入方式**：

```text
前端 → 应用后端（持有 GROOT_API_KEY，通过 HTTP 调 Groot）→ Groot（GROOT_URL）
```

- 应用后端直接使用 Groot 作为 AI 端（`/chat/completions`、`/models`、`/sess/*`、`/chat/*`、
  `/audio/*`、`/image/understanding` 等），不自行直连模型；前端不持有 API Key；应用后端封装一层
  Groot 客户端统一处理鉴权、`user`、超时重试、SSE 解析与错误映射。
- 路径不带 `/v1`；`/chat/completions` 与会话/对话类接口必须带 `user`（前者用请求体，后者用
  请求头；`/models`、`/audio/*`、`/image/understanding` 不要求）；API Key 需勾选对应权限点；
  流式 SSE 以 `data: [DONE]` 结束；错误统一为 OpenAI 错误信封
  `{"error":{message,type,param,code}}`；用 OpenAI SDK 时 `base_url` 设为 `GROOT_URL`（不带
  `/v1`），扩展字段（`user`/`session_id`/`agent_name`）通过附加字段传。
- 接口细节、字段表、错误码、会话/并发/流式设计、配置项清单、测试与验收清单、排错速查以
  `references/app-integration.md` 为准；有疑问时以 Groot 源码只读缓存与当前服务版本为准。

**工作区会增加什么**：缺 `.groot-dev.yaml` 时先运行 `init.sh`，生成 `.groot-dev.yaml`、
`./gd`、`AGENTS.md`/`CLAUDE.md` 规则片段与 `.gitignore` 条目；不创建 `plugins/`、`agents/`、
`_tests/`，不触碰 `$GROOT_HOME`，不自动 git commit。已有 `.groot-dev.yaml` 时只读取，不重复
初始化。

**验证连通性**：

```bash
eval "$(./gd env)"
curl -s "$GROOT_URL/web/health"                                  # 免认证健康检查
curl -s -H "Authorization: Bearer $GROOT_API_KEY" "$GROOT_URL/models"
```

`GROOT_API_KEY` 在 Groot Web 界面「设置 → API Keys」创建后写入本机 `.groot-dev.yaml`（不提交）。

## 插件与 Agent 工作流程概览

所有开发与修改都先按 Superpowers 流程走：需求澄清/设计 `brainstorming` → 实施计划
`writing-plans` → 执行 `executing-plans` 或 `subagent-driven-development` → 写实现前先写失败
测试 `test-driven-development` → 排查异常 `systematic-debugging` → 委派独立任务
`dispatching-parallel-agents` → 评审 `requesting-code-review` / `receiving-code-review` → 声称
完成前 `verification-before-completion`。未安装 Superpowers 时先安装，不得跳过或绕过；也不得
随意添加或修改需求和已确认设计/计划之外的内容。

### 插件

1. **创建**：`brainstorming` 确定接口、参数、错误语义、配置（`config.example.yaml`/`.json`）、
   权限点、是否需要流式 → `writing-plans` → `./gd plugin new <插件名>` → 在 `_tests/<插件名>/`
   先写失败测试 → 实现 `plugins/<插件名>/app/main.py` → 按 `plugin-readme-spec.md` 完成
   `README.md` → `./gd plugin test` 与 `./gd plugin dev <插件名>` 冒烟 → `./gd plugin publish
   <插件名>` → 提醒用户按 README 手工配置 `$GROOT_HOME/plugins/plugin.yaml` 权限并重启 Groot。
2. **修改**：读插件 README 与代码 → 改代码并同步 README、配置模板与「变更记录」→ 测试 →
   `./gd plugin publish <插件名>` → 提醒重启与权限复核。
3. **调试**：`./gd plugin dev <插件名>`，日志参数 `--log-level` / `--log-levels` / `--log-format`
   映射 `GROOT_PLUGIN_LOG_LEVEL` / `LEVELS` / `FORMAT`；端口以 stderr 或 stdout
   `GROOT_PLUGIN_READY` 为准；看运行日志用 `groot tail -n 100 -k <插件名>`。dev 不校验 API
   Key/权限、不经过 Groot 代理，不能替代真实联调。
4. **测试**：测试放 `_tests/<插件名>/`；`_tests/conftest.py` 读取配置、注入最新 SDK，提供
   `client_for(name)`（需 `with`，路径 `/<名>`）、`internal_token`、`groot_base_url`、
   `groot_api_key`、`_clean_log_env`；`_tests/pytest.ini` 用 `--import-mode=importlib`、
   `testpaths = _tests`；必须替换真实模型后端（不下载模型、不依赖 GPU、不访问外网）；缺
   `pytest`/`httpx` 时 `test.sh` 用 `bin/python -m pip install` 自动补装；共享 `.venv` 不存在时
   先 `groot plugins init`，更新共享环境后用 `./gd plugin sync-venv` 刷新测试副本。
5. **发布**：`./gd plugin publish <插件名>` 或 `--all` 真实复制到 `$GROOT_HOME/plugins/`，脚本
   只提醒不自动重启；重启后以 `$GROOT_URL/web/health` 与 Groot 日志确认，不要只看目录存在。
6. **删除**：`./gd plugin remove <插件名>` 先打印将删的三处路径（`plugins/<插件名>`、
   `$GROOT_HOME/plugins/<插件名>`、`_tests/<插件名>`），确认后加 `--yes`；随后手工删
   `plugin.yaml` 权限键、清理共享 `.venv` 中该插件新装的依赖、重启 Groot。
7. **同步源码**：`./gd plugin spull` 同步到 `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`
   （不含 `.git`，失败保留原缓存）；只读参考，不运行其中脚本、不修改、不推送。插件任务动手前读
   缓存中的 `docs/plugin-development.md`、`README.md` 7.8 节、`internal/plugin/`、
   `internal/plugin/sdk/`；与技能参考冲突时以缓存官方文档与当前 `groot --version` 为准。

### Agent

1. **创建**：`brainstorming` 定边界（解决什么、不解决什么、输入输出；只是某条固定流程优先做成
   Skill；需要外部能力时用自定义通用 MCP；能用现有工具组合解决的不新增 MCP；定是否拆分多 Agent
   与委派范围）→ 设计文档写 `docs/superpowers/specs/`、`writing-plans` 写计划到
   `docs/superpowers/plans/` → `./gd agent new <agent>` → 按 `agent-contract.md` 写 `agent.md`
   与 `skills/<name>/SKILL.md` → 需要 MCP 时按 `mcp-cookbook.md` 写 `agents/<agent>/mcp/<name>.json`
   （AI 判定 `__VAR__`/`${ENV}`，变量加到 `.groot-dev.yaml` 并写进 `README.md` 第 4 节）→
   `./gd agent check <agent>` → 按 `agent-readme-spec.md` 写完 `README.md` → 再 `./gd agent check`
   → `./gd agent deploy <agent>` → 提醒重启 Groot → `./gd agent smoke <agent>` 与真实对话。
2. **修改**：读该 Agent 的 `README.md` 与资产 → 更新设计文档 → 改 `agent.md`/`skills/`/`mcp/` →
   `./gd agent check` → `./gd agent deploy` → 提醒重启 Groot → `./gd agent smoke <agent>` → 同步
   README 对应章节。
3. **新增 MCP**：`agents/<agent>/mcp/<name>.json`（模板 `templates/agent/mcp-generic.json` 与
   `mcp-remote.json`）：同 Agent 内 `name` 唯一（建议文件名 = name）、`isActive` 必须显式
   `true`、`type` 只支持 `stdio`/`sse`/`streamable_http`；stdio 的 `command` 机器相关路径用
   `__VAR__` 占位符（标准系统命令可直接写 `/bin/sh` 等绝对路径或 PATH 命令名，不能写 `~` 或相对
   路径），`args`/`env` 可用 `${VAR}`；远程 MCP 必填 `baseUrl`、`headers` 可用 `${VAR}`；`tools`
   省略或 `[]` 放行全部，写了则精确区分大小写放行；`error_policy` 支持 `report`（默认）/`abort`，
   可设 `timeout_seconds`、`max_consecutive_failures`，错误信封为 `groot_tool_error` 及 `code`
   列表。新增变量只加到 `.groot-dev.yaml`，不改脚本。
4. **校验**：`./gd agent check [agent...]` 输出 `[PASS]`/`[FAIL]` 行，全部通过输出 `结果: 通过`，
   否则 `结果: 失败` 并退出 1；覆盖 Agent 命名、`agent.md` frontmatter（description 非空、
   `agents` 不含自身/`groot`、列表形式）、Skill 目录/name/description、MCP JSON 语法/顶层对象/
   name 唯一/`isActive` 显式 true/type/stdio `command` 合规/远程 `baseUrl` 非空、README 7 个核心
   章节、`TODO`/`@AGENT_NAME@`/`@SKILL_NAME@` 残留（`agent.md`、`README.md`、`skills/*/SKILL.md`）、
   占位符在配置中已定义、密钥特征与机器绝对路径扫描。
5. **部署**：`./gd agent deploy --dry-run <agent>` 只预览；`./gd agent deploy <agent>` 预检所有
   `__VAR__` 已定义且非空后 rsync 到 `$GROOT_HOME/agents/<agent>/` 并渲染目标中的 `agent.md`、
   `mcp/*.json`、`skills/*/SKILL.md`。未知目标（无 `agent.md`）与 `GROOT_HOME` 不存在报错；不自动
   重启。
6. **冒烟**：`./gd agent smoke [agent]`（默认 `groot`）三层——健康检查（免认证
   `GET /web/health`，任一 MCP 带 `error` 即失败）/ API 层（`GROOT_API_KEY`：`GET /models`、
   `POST /chat/completions` 带 `agent_name`）/ Web 层（`GROOT_SESSION`：`GET /web/tools`、`GET
   /web/skills` + `X-Agent-Name`）。凭证优先级：环境变量 > `.groot-dev.yaml`。缺凭证的层打印
   「跳过」，输出 `结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）` 退出 0；全部层执行且通过才是
   `结果: 通过`；任一层失败 `结果: 失败` 退出 1。也可手动真实对话（路径不带 `/v1`）：

   ```bash
   curl -s "$GROOT_URL/chat/completions" \
     -H "Authorization: Bearer <你的 API Key>" \
     -H 'Content-Type: application/json' \
     -d '{"user":"manual-verify","agent_name":"<agent>","messages":[{"role":"user","content":"你好"}]}'
   ```

7. **删除**：`./gd agent remove <agent>` 默认只打印将删路径（工作区 `agents/<agent>` 与
   `$GROOT_HOME/agents/<agent>`），确认后 `--yes` 才删；`groot` 与非法名拒绝；删除后重启 Groot。

## 常见问题

| 现象 | 处理 |
|---|---|
| AI 没识别到技能 | 确认已安装且新开会话；在需求中明确提到 `groot-dev` 技能 |
| 提示找不到工作区 / `.groot-dev.yaml` | 在要作为工作区根的目录运行 `bash <技能目录>/scripts/init.sh`；或设置环境变量 `GROOT_DEV_WORKSPACE` 指向含 `.groot-dev.yaml` 的目录（脚本从 `$PWD` 向上查找） |
| `./gd` 找不到技能目录 | 设置 `GROOT_DEV_SKILL=<技能目录>`；或运行 `bash <技能目录>/scripts/init.sh` 重写 `./gd`（不覆盖已有配置） |
| 发布/部署后不生效 | 插件不热加载：发布后需重启 Groot；Agent 的 `agent.md`、`mcp/` 需重启 Groot，`skills/` 下一次请求即生效；确认是否重新 publish/deploy，以及工作区是否唯一源码（宿主改动会被覆盖） |
| `/chat/completions` 或 `/models` 返回 401 | 检查 `GROOT_API_KEY` 是否有效、是否放进环境变量或本机 `.groot-dev.yaml`；请求路径不要加 `/v1` |
| `/web/tools`、`/web/skills` 返回 401 | 这两个接口需要 Web 登录 Cookie（`GROOT_SESSION`），API Key 不能替代；从浏览器 `/ui/` 登录复制，环境变量优先，也可写在本机 `.groot-dev.yaml`，不要写进仓库文件或 Agent 资产 |
| 部署报 `未定义的配置变量` / `配置变量为空` | 在 `.groot-dev.yaml` 补齐资产实际用到的 `__VAR__` 同名变量且非空；先跑 `./gd agent check` 可提前发现；不要把密钥写入仓库 |
| 占位符未定义或渲染不对 | 确认写的是 `__UPPER_SNAKE__`（对应 `.groot-dev.yaml` 同名 `KEY: VALUE`），`${ENV}` 只用于 MCP 的 `args`/`env`/`headers` 并由 Groot 进程环境提供；配置值里不要有 `#` |
| 冒烟显示 `部分通过（跳过 N 层：<层名列表>）` | 对应层缺凭证：设置 `GROOT_API_KEY` 或 `GROOT_SESSION`；跳过不等于通过 |
| `/web/health` 中某 MCP 有 `error` 或 `tools_count: 0` | 检查 MCP 的 `command` 是否渲染为可执行路径、`args`/`env` 引用的本地目录或外部组件是否就绪、`${ENV}` 变量是否注入 Groot 进程环境；改完重启 Groot |
| 插件测试提示共享环境不存在 | 先执行 `groot plugins init`；共享环境更新后运行 `./gd plugin sync-venv` 刷新 `_tests/.venv` |
| 插件权限不生效或 403 | 按插件 README 的片段手工修改 `$GROOT_HOME/plugins/plugin.yaml` 的 `permission` 键与超时并重启 Groot（脚本不读写该文件） |
| 修改 `.groot-dev.yaml` 后不生效 | Agent 改动后重新 `./gd agent deploy`；插件改动后重新 `./gd plugin publish` 并重启；`skills/` 无需重启 |
| 删除后运行中的 Agent/插件还在 | 删除脚本不改 Groot 运行态，重启 Groot 后才生效 |

更多细节见技能目录 `references/` 下的各文档。

## 技能目录结构

```text
skills/groot-dev/
├── SKILL.md                       # 技能入口：工作区定位/初始化、Superpowers 流程、主要场景、命令与硬性约束摘要
├── references/
│   ├── app-integration.md         # 应用集成：职责边界/选型/配置/接口/错误/会话并发/流式/运维/验收排错/curl
│   ├── config.md                  # 统一配置、扁平 YAML、占位符、环境变量、目录规则、测试环境、源码缓存
│   ├── plugin-contract.md         # 插件目录/入口/请求响应/并发流式/日志/一致性
│   ├── plugin-workflow.md         # 插件开发调试、装依赖、权限超时、测试、排错、发布前清单
│   ├── plugin-readme-spec.md      # 插件用户手册固定骨架与自检
│   ├── agent-contract.md          # agent.md / SKILL.md / mcp 契约与运行期行为
│   ├── agent-workflow.md          # Agent 命令、部署、校验、冒烟、删除、排错、清单
│   ├── agent-readme-spec.md       # Agent 使用手册 7 节规范与自检
│   └── mcp-cookbook.md            # 通用 MCP 配置手册
├── scripts/
│   ├── _common.sh                 # 公共：技能/工作区定位、配置加载、占位符预检与渲染、目录规则辅助
│   ├── init.sh                    # 初始化工作区
│   ├── env.sh                     # 输出 export 语句
│   ├── plugin/
│   │   ├── _env.sh                # 插件域公共：确保 _tests/ 脚手架与 _tests/.venv（惰性准备）
│   │   ├── new-plugin.sh
│   │   ├── dev.sh
│   │   ├── test.sh
│   │   ├── publish-plugin.sh
│   │   ├── remove-plugin.sh
│   │   ├── sync-groot-source.sh
│   │   └── sync-venv.sh
│   └── agent/
│       ├── new-agent.sh
│       ├── check.sh
│       ├── deploy.sh
│       ├── smoke.sh
│       └── remove-agent.sh
└── templates/
    ├── gd                         # 入口命令模板
    ├── workspace-rules.md         # 工作区规则片段（<!-- groot-dev:start/end -->）
    ├── config.example.yaml        # .groot-dev.yaml 字段示例
    ├── plugin/
    │   ├── conftest.py
    │   ├── pytest.ini
    │   ├── test_plugin_logging.py
    │   └── plugin-readme.md
    └── agent/
        ├── agent.md
        ├── agent-readme.md
        ├── skill.md
        ├── mcp-generic.json
        └── mcp-remote.json
```

仓库自身结构：

```text
groot-dev/
├── CLAUDE.md                      # 开发约定（master 直接提交、使用 Superpowers 流程）
├── README.md                      # 本文件
├── .gitignore
├── skills/groot-dev/              # 技能本体（自包含）
├── _tests/                        # 技能脚本的 pytest 套件
└── docs/superpowers/              # 设计文档与计划
```

## 范围边界

- 同时覆盖 Groot 应用集成（用 Groot 开发 AI 应用，应用建立前设计架构阶段使用）、Groot 插件与
  Groot Agent（智能体）开发，一个工作区、一个入口命令 `./gd`、一份配置 `.groot-dev.yaml`。
- 是标准 Agent Skill，不绑定特定智能体或具体工程；技能目录不包含任何具体工程的插件/Agent
  资产、真实密钥或机器绝对路径，示例只用 `<agent>`、`<插件名>`、`demo-agent` 等通用占位。
- MCP 采用 Groot 通用配置（`agents/<agent>/mcp/<name>.json`，`stdio`/`sse`/`streamable_http`），
  由你自己的可执行文件或服务提供，不绑定任何特定 MCP 实现；Skill 为手写 Skill，由
  `skills/<name>/SKILL.md` 直接维护。
- 技能只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只在需要时提醒；
  用户确认后才重启 Groot。
- 冒烟脚本验证平台链路与资产加载；回答质量需要真实对话回归。

## 开发自测

仓库根 `_tests/` 是技能自身的 pytest 套件（用真实子进程 + 假 `GROOT_HOME`、假 `groot`、假
`curl` 夹具，不触碰本机真实 `$GROOT_HOME`、不访问网络）。需要有 `python3` 与 `pytest`：

```bash
python3 -m pytest _tests -q
```

套件覆盖公共配置与工作区发现、`init.sh`、`./gd` 分发、插件与 Agent 全部脚本，以及打包检查
（`SKILL.md` frontmatter 与路由关键词、`references/`/`scripts/`/`templates/` 完整性与可执行位、
仓库 README 必要内容、技能文件无禁用词与机器路径）。
