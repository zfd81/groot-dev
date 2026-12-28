# 工作区配置与工作区模型

工作区 = 包含 `.groot-dev.yaml` 的目录。脚本从当前目录 `$PWD` 向上逐级查找；也可用环境变量
`GROOT_DEV_WORKSPACE` 显式指定工作区根。`.groot-dev.yaml` 是唯一配置文件，已被 `.gitignore`
忽略，只填本机（含本机路径与 `GROOT_API_KEY`，不要提交）。

## 字段

```yaml
# 本机 Groot 工作目录（插件根 $GROOT_HOME/plugins，Agent 部署目标 $GROOT_HOME/agents/<agent>）
GROOT_HOME: ~/.groot

# 本机 Groot 服务地址（不带结尾斜杠）
GROOT_URL: http://localhost:8080

# Groot API Key（Web 界面「设置 → API Keys」创建）；为空表示未配置
GROOT_API_KEY: ""

# 资产变量（通用规则，没有固定清单）：
# 资产里每出现一个 __UPPER_SNAKE__ 占位符，就按占位符名字加同名 KEY: VALUE
MY_MCP_BIN: "/absolute/path/to/your-mcp"
```

- 默认值与必填：`GROOT_HOME` 默认 `~/.groot`、`GROOT_URL` 默认 `http://localhost:8080`、
  `GROOT_API_KEY` 默认空；缺少 `GROOT_HOME` 或 `GROOT_URL` 时脚本报错退出。`GROOT_URL` 不带
  结尾斜杠。
- `GROOT_API_KEY`：调 `/chat/completions`、`/models` 时需要；只写在本机 `.groot-dev.yaml`，
  不提交。
- `GROOT_SESSION`：Web 登录 Cookie，供 `./gd agent smoke` 的 Web 层使用；环境变量优先，也可写在
  本机 `.groot-dev.yaml`，`init.sh` 不生成该字段；不要写进仓库文件或 Agent 资产。
- 字段示例见技能目录 `templates/config.example.yaml`（仅参考模板，不会自动生成到工作区）。
- `.groot-dev.yaml` 是**唯一**配置文件：需要参考写法时看本文件或 `templates/config.example.yaml`。

## 解析规则（扁平 YAML）

- 只支持顶层 `KEY: value`；不支持嵌套、列表、锚点。
- 支持整行注释与行内 `#` 注释；值里不要出现 `#`（会被当作行内注释截断）。
- 值可加单引号或双引号，解析时去掉引号。
- 值中的 `~`、`$HOME`、`${HOME}` 会展开。
- 相对路径按工作区根目录解析（`GROOT_HOME` 等路径型字段；其他自定义变量请写绝对路径或
  `~/...`）。
- 读取时逐行解析，`config_get KEY` 可取出任意顶层键（用于 `__VAR__` 资产变量）。
- `.groot-dev.yaml` 只填本机：含本机路径与凭证，不要提交进仓库；`.gitignore` 已包含该条目。

## 占位符与资产变量（通用规则）

资产里机器相关或随本机变化的值一律写成 `__UPPER_SNAKE__` 占位符，并在 `.groot-dev.yaml` 用
**同名顶层 KEY** 定义，由 `./gd agent deploy` 在预检通过后渲染：

- 适用于会渲染的资产文件：`agents/<agent>/mcp/*.json` 的任意字符串字段（`command`、`args`、
  `env`、`baseUrl`、`headers` 等），以及 `agents/<agent>/agent.md`、
  `agents/<agent>/skills/*/SKILL.md`。
- **变量名由使用它的 MCP/资产决定，没有固定清单、没有预设参数表**：MCP 需要哪些参数，就在它
  的配置里写对应占位符，再在 `.groot-dev.yaml` 加同名变量。例如某 MCP 配置写
  `"command": "__MY_MCP_BIN__"`，就加 `MY_MCP_BIN: "/absolute/path/to/your-mcp"`；变量名可换成
  任何 `[A-Z][A-Z0-9_]*` 名字。`init.sh` 不预置任何资产变量；`.groot-dev.yaml` 不改脚本即可
  支持任意新变量。
- 渲染规则：只处理 `__UPPER_SNAKE__`（正则 `__[A-Z][A-Z0-9_]*__`），不改写 `${VAR}`；变量值按
  原样渲染（展开 `~`、`$HOME`、`${HOME}`）。
- 预检：所选 Agent 的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 引用的所有 `__VAR__` 都
  必须在配置中已定义且非空，缺失或为空时在写入任何文件前中止（报 `未定义的配置变量: X` /
  `配置变量为空: X`）。
- 凭证同样通过 `__VAR__` 渲染进部署目标，或由 MCP 的 `args`/`env`/`headers` 用 `${ENV}` 引用
  Groot 进程环境；两种方式都不要把真实密钥写进仓库资产。
- 谁判定：AI/开发者读 MCP 文档、`--help` 或源码后判定——随本机变化/敏感的路径与凭证用占位符，
  固定常量直接写在资产里；用户只需给 MCP 位置与文档，不需要指出哪些是占位符。

### 两种占位符（不要混淆）

| 写法 | 谁替换、何时 | 用途 |
|------|--------------|------|
| `__UPPER_SNAKE__`（如 `__MY_MCP_BIN__`） | `./gd agent deploy` 按 `.groot-dev.yaml` 同名变量渲染 | 机器路径、随本机变化的值与凭证（部署时） |
| `${ENV}`（如 `${REMOTE_MCP_TOKEN}`） | Groot 运行期展开 | 只用于 MCP 配置 `args`、`env`、`headers` 的值；凭证由 Groot 进程环境注入 |

- 占位符只有这两种，没有第三种写法；仓库资产里不写机器路径与真实密钥。
- `command` 字段（stdio MCP）对机器相关可执行文件写 `__VAR__` 占位符（自定义如
  `__MY_MCP_BIN__`）；标准系统命令可直接写绝对路径（如 `/bin/sh`，配合 `args` 里的占位符）或
  PATH 中的命令名。不能写 `~` 或相对路径；Groot 不对 `command` 做环境变量展开。

## 环境变量

- `GROOT_DEV_WORKSPACE`：显式指定工作区根（跳过向上查找）；目录里缺少 `.groot-dev.yaml` 时报错。
- `GROOT_DEV_SKILL`：覆盖 `gd` 查找技能目录。定位顺序：该变量 → 各 agent 标准技能目录
  `~/.agents/skills/groot-dev`、`~/.claude/skills/groot-dev`、`~/.codex/skills/groot-dev`、
  `~/.cursor/skills/groot-dev`、`~/.gemini/skills/groot-dev` → Claude 插件缓存
  `~/.claude/plugins/cache/*/groot-dev/*/skills/groot-dev`（按版本号取最新）→ `gd` 内嵌的绝对路径。
- `_common.sh` 设置 `skill_dir`、`templates_dir`、`workspace_root`、`config_file` 等 shell 变量（不
  导出），并导出解析后的 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY`、
  `GROOT_SOURCE_CACHE_DIR`、`GROOT_DEV_WORKSPACE`、`GROOT_DEV_SKILL`（仅 `GROOT_*`/`GROOT_DEV_*`
  导出）。
- `GROOT_URL`、`GROOT_API_KEY`、`GROOT_SESSION`：`./gd agent smoke` 中环境变量优先于
  `.groot-dev.yaml`（`GROOT_SESSION` 是 Web 登录 Cookie：环境变量优先，也可写在本机配置；不要写进
  仓库文件或 Agent 资产）。
- `eval "$(./gd env)"`：导出 `GROOT_HOME`、`GROOT_URL`、`GROOT_SOURCE_CACHE_DIR`，以及
  `GROOT_API_KEY` 非空时导出它（stdout 是终端时只打印注释，不显示 Key 值）。

## 目录规则

工作区根固定条目：`.groot-dev.yaml`、`gd`、`AGENTS.md` / `CLAUDE.md`、`.gitignore`、`plugins/`、
`agents/`、`_tests/`、`docs/` 以及 `.` 开头的隐藏目录；根目录不放插件或 Agent 目录。

- 插件容器 `plugins/`：`plugins/` 下不以 `_` 或 `.` 开头的子目录是插件；插件名 = 目录名。
  插件名匹配 `^[a-z0-9][a-z0-9_-]*$`，不能是 `healthz`；`-` 与 `_` 归一后重名不允许共存
  （`plugins/aa-bb` 与 `plugins/aa_bb` 不能同时存在，`./gd plugin new`、`./gd plugin publish` 与
  `--all` 都会检查）。`plugins/` 下 `_` / `.` 开头的目录不当插件枚举。
- Agent 容器 `agents/`：`agents/` 下直接包含 `agent.md` 的子目录是 Agent（不含 `agent.md` 的
  目录不当作 Agent）；Agent 名 = 目录名，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能是 `groot`。
- 插件与 Agent 分属两个独立命名空间，允许同名（`plugins/demo` 与 `agents/demo` 可共存，互不
  干扰）。
- Skill 目录名与 `SKILL.md` frontmatter `name` 一致，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`。
- `init.sh` 不创建 `plugins/`、`agents/`，由 `./gd plugin new` / `./gd agent new` 按需创建。

### Agent 目录结构（`agents/<agent>/`）

```text
agents/<agent>/
├── agent.md                 # 必需：frontmatter（description/agents/model）+ 系统提示词正文
├── README.md                # 必需：使用手册（给人和 AI 看，不随部署发布）
├── mcp/
│   └── <name>.json          # 可选：每个 MCP 一个文件，name 同 Agent 内唯一
└── skills/
    └── <name>/
        ├── SKILL.md         # 必需：frontmatter name 与目录名一致 + 操作指令
        └── ...              # 可选：该 Skill 的辅助文件（相对 SKILL.md 引用）
```

- 开发阶段才有的（留在工作区/仓库，不部署）：`agents/<agent>/README.md`、工作区
  `docs/superpowers/{specs,plans}/` 下的设计文档与计划、`.groot-dev.yaml`（变量只在本机，
  渲染后不落到宿主）、`gd`、`AGENTS.md` / `CLAUDE.md`、根 `.gitignore`。
- 部署到宿主 `$GROOT_HOME/agents/<agent>/` 的：`agent.md`、`mcp/*.json`、`skills/<name>/`
  下全部文件；`README.md` 只排除 Agent 根级这一个（`skills/*/README.md` 保留）。部署时对目标
  里的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 渲染 `__VAR__`，其余文件原样复制（排除
  `.DS_Store`、`.gitkeep`）。
- 生效方式：`agent.md`、`mcp/` 改动重启 Groot 生效；`skills/` 下一次请求即生效。

### 插件目录结构（`plugins/<插件名>/`）

```text
plugins/<插件名>/
├── app/
│   ├── __init__.py          # 必需（可为空）
│   ├── main.py              # 必需：handle / METHODS / startup / shutdown
│   └── ...                  # 可选：内部模块，一律相对导入
├── requirements.txt         # 必需：只列本插件业务依赖（不含 fastapi/uvicorn/python-multipart）
├── README.md                # 必需：用户手册（不随发布复制）
├── config.example.yaml      # 有配置时必需（或 config.example.json，不随发布复制）
├── config.yaml              # 本机实际配置（或 config.json，git 忽略，随发布复制）
└── models/                  # 可选：模型等重资源（git 忽略，随发布复制，__file__ 定位）
```

- 开发阶段才有的（不发布）：`README.md`、`config.example.yaml` / `.json`、工作区 `_tests/`
  （`<插件名>/test_*.py`、`conftest.py`、`pytest.ini`、`test_plugin_logging.py`、`.venv/`）、
  `docs/superpowers/{specs,plans}/`、`.groot-dev.yaml`、`gd`、规则文件。
- 发布到宿主 `$GROOT_HOME/plugins/<插件名>/` 的：`app/`、`requirements.txt`、有则
  `config.yaml` / `config.json` 与 `models/`；发布是真实复制（不是软链），排除 `.git`、
  `__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、`config.example.*`。
- 宿主共享、不在插件目录里也不随发布覆盖：`$GROOT_HOME/plugins/.venv`（共享 Python 环境）、
  `$GROOT_HOME/plugins/requirements.txt`（基础依赖 `fastapi` / `uvicorn` /
  `python-multipart`）、`$GROOT_HOME/plugins/.sdk/<最新版本>`（SDK，测试夹具自动注入）、
  `$GROOT_HOME/plugins/plugin.yaml`（权限与超时配置，用户手工维护，脚本不读写）。
- 插件不热加载，发布后必须重启 Groot。

## `init.sh` 生成的初始文件

`init.sh [--groot-home PATH] [--url URL] [--api-key KEY] [--skill-dir PATH] [--force]` 在当前
目录（工作区根）写出：

| 文件 | 说明 |
|------|------|
| `.groot-dev.yaml` | 唯一本机配置（`GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY` + 占位符说明注释）；已存在且未加 `--force` 时保留原文件，只补齐其余生成物 |
| `gd` | 可执行入口命令（755），转发到技能目录 `scripts/`；每次用模板重新生成，内嵌技能目录绝对路径 |
| `AGENTS.md`、`CLAUDE.md` | 带 `<!-- groot-dev:start -->` / `<!-- groot-dev:end -->` 标记的工作区规则片段；不存在则复制模板；存在但无标记则补换行后追加；已有标记块不重复追加 |
| `.gitignore` | 幂等追加并集条目（见下） |

`.gitignore` 条目：`.groot-dev.yaml`、`__pycache__/`、`*.py[cod]`、`.venv/`、`_tests/.venv/`、
`.pytest_cache/`、`models/`、`.env`、`.DS_Store`、`.superpowers/`、`plugins/*/config.yaml`、
`plugins/*/config.json`（插件在 `plugins/` 容器下是两级路径，不能写成单星号形式）。

`init.sh` 还检查 `groot` 命令与 Superpowers 是否可用（缺失时给出提示与安装方式：Claude Code 可装
`superpowers@claude-plugins-official`，其他 agent 按其 skills/plugins 机制；不绕过流程）。它
**不**创建 `_tests/`、**不**复制 `.venv`、**不**触碰 `$GROOT_HOME`（只提醒 `groot` 未安装）、
**不**建 `plugins/` 或 `agents/` 目录、**不**执行 `git init`、**不**自动 git commit。

## 插件测试环境（惰性准备）

- `./gd plugin new` 与 `./gd plugin test` 调用 `ensure_test_env()`：确保 `_tests/` 存在并补齐
  `conftest.py`、`pytest.ini`、`test_plugin_logging.py`（缺则从 `templates/plugin/` 复制）；
  若 `_tests/.venv` 不存在则从 `$GROOT_HOME/plugins/.venv` 复制（先 `cp -a` 到临时目录、校验
  解释器、缺 `pytest` / `httpx` 时用 `bin/python -m pip install` 补装、成功后原子替换、失败
  保留原环境）。
- 共享 `.venv` 不存在时明确提示先执行 `groot plugins init` 并报错退出；`./gd plugin new` 在建
  骨架前先检查共享 `.venv`，避免只建出一半。只用 Agent 的命令完全不受此影响。
- `./gd plugin sync-venv` 无条件重新复制 `_tests/.venv`（从 `$GROOT_HOME/plugins/.venv`，同样
  原子替换、失败保留旧环境）。
- 测试只跑工作区 `_tests/.venv`（共享 `.venv` 的副本，不可搬迁，入口脚本 shebang 指向原路径）；
  脚本一律用 `_tests/.venv/bin/python -m pip` / `-m pytest` 调用，不直接调用 `bin/pip`、
  `bin/pytest`；工作区不维护测试 `requirements.txt`。

## Groot 源码缓存

- 位置：`${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`（用户级固定路径，不写入配置）；
  `./gd env` 导出 `GROOT_SOURCE_CACHE_DIR` 指向它。
- 来源：`https://github.com/zfd81/groot.git` 的 `master`；浅克隆后用 `git archive` 生成不含
  `.git` 的覆盖式快照；由 `./gd plugin spull`（`sync-groot-source.sh`）维护，失败保留原缓存不变。
- 只读参考：不要在其中运行脚本、修改或推送。动手前读缓存中的 `docs/plugin-development.md`、
  `README.md` 7.8 节、`internal/plugin/`、`internal/plugin/sdk/`；与 `references/` 冲突时以缓存
  官方文档与当前 `groot --version` 为准。

## 工作区公共约束

- **必须使用 Superpowers 流程**（不得跳过或用自行发挥代替）：需求澄清/方案设计 `brainstorming`
  → 实施计划 `writing-plans` → 执行 `executing-plans` 或 `subagent-driven-development` → 写实现
  前失败测试 `test-driven-development` → 排查异常 `systematic-debugging` → 委派独立任务
  `dispatching-parallel-agents`（提示中写明子代理应加载的技能）→ 评审 `requesting-code-review`
  / `receiving-code-review` → 声称完成前 `verification-before-completion`；未安装 Superpowers 时
  提示用户在所用 agent 中安装（Claude Code 可装 `superpowers@claude-plugins-official`，其他
  agent 按其 skills/plugins 机制），不得绕过。
- **不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或删改
  规则、提示词、资产、文件或无关内容。设计文档写工作区根下 `docs/superpowers/{specs,plans}/`。
- 每个插件/Agent 都持有使用手册（`README.md`）；资产、配置或部署方式改动后必须同步更新手册，
  并在插件 README「变更记录」追加条目；手册与实际不一致按缺陷处理。用户手册读者既有人也可能
  有 AI：只读该手册与资产目录即可完成准备依赖、配置、部署、验证、排错。
- 安全：任何密钥、令牌不写进仓库资产、使用手册、日志、示例或对话记录；仓库资产里机器路径/
  凭证一律 `__VAR__` 占位符（在 `.groot-dev.yaml` 同名变量），或用 `${ENV}` 由 Groot 进程环境
  注入；手册只写变量名、含义、获取途径与 `<your-xxx>` 占位；不把 `.groot-dev.yaml` 提交进仓库。
- 不读写 `$GROOT_HOME` 下不属于本次部署/发布目标的内容（共享 `.venv` 只读复制到 `_tests/.venv`，
  不修改它；不自动触碰其它插件/Agent 目录与配置）。
- 技能内示例与模板只用通用占位（`<agent>`、`<插件名>`、`demo-agent` 等），不出现具体工程的
  Agent/插件资产、真实密钥或机器绝对路径。
- 脚本只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只提醒；用户确认后
  才重启 Groot（Web 界面「设置 → 集群管理 → 重启」，或命令行终止监督进程后按原方式启动
  `groot`，再用 `$GROOT_URL/web/health` 确认恢复）。
- 生效方式：插件不热加载，发布后必须重启 Groot；Agent 的 `agent.md`、`mcp/` 改动需重启 Groot，
  `skills/` 下一次请求即生效。

## 命令入口

命令总览：`./gd plugin new|dev|test|publish|remove|spull|sync-venv`、
`./gd agent new|check|deploy|smoke|remove`、`./gd env`、`./gd help`。具体流程见
`plugin-workflow.md` 与 `agent-workflow.md`。
