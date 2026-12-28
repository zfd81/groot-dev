# groot-dev 技能设计

日期：2026-12-28
仓库：`zfd81/groot-dev`（本地工作区 `/Users/zhangfengda/workspace/groot-dev`）

## 1. 意图与为什么

把现有的两个独立技能 `groot-plugin-dev` 与 `groot-agent-dev` 合并为一个专门服务 Groot 开发的技能
`groot-dev`，在一个工作区、一个入口命令下同时管理 Groot 插件（Python 插件）和 Groot Agent（智能体）
两类开发资产；旧工作区不做迁移兼容（用户以后人工处理），这是一个全新的技能。

合并的原因：两个技能的"底座"高度重复且已经分叉——强制 Superpowers 流程表、扁平 YAML 配置解析、
工作区发现、`init.sh` 的初始化套路（写配置、生成入口命令、向 `AGENTS.md`/`CLAUDE.md` 注入带标记
规则、幂等追加 `.gitignore`、检测 Superpowers）、入口命令里的技能目录查找、`env.sh` 输出逻辑，都是
同一套代码写了两遍；而真正不同的业务层（插件契约/流程/手册规范 vs Agent 契约/流程/手册规范/MCP 手册）
适合继续分开。

## 2. 目标 / 非目标 / 反目标

### 目标

- 一个标准 Agent Skill：`skills/groot-dev/`（`SKILL.md` + `scripts/` + `references/` + `templates/`），
  可在任意支持 Agent Skills 的 agent（Claude Code、Codex、Cursor 等）中加载，可用
  `npx skills add zfd81/groot-dev` 安装。
- 一个工作区：以一个配置文件和目录结构标识，插件与 Agent 资产可在同一工作区根目录下并存。
- 一个入口命令：工作区根目录的 `./gd`，用 `plugin` / `agent` 两个子命令组承载原 `./gp`、`./ga`
  的全部能力。
- 公共底座一份：配置解析（含 `__VAR__` 预检与渲染）、工作区发现、初始化、环境变量导出、
  入口命令分发、Superpowers 强制流程文档、工作区规则片段。
- 保留原有全部行为中**标准通用**的部分：插件的创建/开发调试/测试/发布/删除/源码同步；Agent 的
  创建/校验/部署/冒烟/删除；两类资产各自的契约、流程、用户手册规范、通用 MCP 手册。只做标准
  Agent Skill / 通用 MCP / 手写 Skill，不引入 limbs 这类特定实现的配置与命令。
- 仓库自带一套 pytest 测试（合并自两个旧仓库的 `_tests/`），覆盖公共底座与两个域脚本。

### 非目标

- 不兼容、不迁移旧工作区（`gplugins.yaml`、`.groot-agent.yaml`、`gp`、`ga`、旧工作区环境变量
  `GP_WORKSPACE`/`GAGENTS_WORKSPACE`、`GROOT_PLUGIN_DEV_SKILL`/`GROOT_AGENT_DEV_SKILL` 全部弃用）。
- 不改变 Groot 宿主行为、插件契约、Agent 资产契约、两类用户手册规范的实质内容。
- 不编写 Groot 平台或 limbs 本身的代码；Groot 上游源码只是只读参考。
- 不自动重启 Groot、不自动 git commit、不读写 `$GROOT_HOME/plugins/plugin.yaml`。
- 去除 limbs 专属能力：`apis/` 目录、`gd agent gen-skills`、配置变量 `LIMBS_BIN`/`API_DIR`/
  `CMD_ALLOWED_DIRS`、四个 limbs MCP 模板、`$${ENV}` 占位符规则、`check.sh` 的 `apis/*.json`
  校验与 `deploy.sh` 的 `apis` 同步分支（旧技能里这些都是特定实现的附带项）。

### 反目标

- 不做成一份超长 `SKILL.md` 让做 Agent 时也要加载整套插件手册：`SKILL.md` 只做路由与硬约束摘要，
  细节按需进 `references/`。
- 不把插件专用的重初始化（复制 `_tests/.venv`）强加给只用 Agent 的工作区。

## 3. 约束

- 技能目录自包含（`SKILL.md`、`scripts/`、`references/`、`templates/`），不依赖仓库里其他目录。
  技能不依赖任何具体工程里已有的 Agent、MCP、插件或脚本；文档、模板与示例只用通用占位
  （`<agent>`、`<插件名>`、`demo-agent` 等），不出现具体工程资产、真实密钥或机器绝对路径。
- 脚本为 bash + python3，无第三方依赖（扁平 YAML 自解析，不用 yq/PyYAML）；沿用旧脚本的
  macOS/Linux 兼容写法。
- 仓库约定：直接在 `master` 分支提交，不建分支；开发过程使用 Superpowers 技能。
- 本机运行时依赖不变：插件的共享 `.venv`（`groot plugins init` 生成）、`rsync`、`groot` 命令、
  `jq`（`gd agent check` 校验 JSON 用）、`curl`/`jq`（`gd agent smoke` 冒烟用）等，沿用旧技能的前置条件。

## 4. 方案对比与选择

- **方案 A：共用底座，两个入口并存**。仍用 `gplugins.yaml` + `./gp` 和 `.groot-agent.yaml` + `./ga`，
  只合并技能目录与公共脚本。旧工作区零改动，但仍是两个配置文件、两个命令，"一个技能"只停留在
  复用层。
- **方案 B（已选）：一个工作区、一个命令**。统一 `.groot-dev.yaml` + `./gd`，子命令分
  `plugin` / `agent` 两组，插件与 Agent 资产同工作区并存。最干净、最贴合"专门为 Groot 开发服务的
  一个技能"；代价是旧工作区不兼容（用户已确认不需要迁移）。
- **方案 C：单一命令 + 兼容旧配置**。命令统一为 `./gd`，但识别旧配置文件并沿用。新旧皆可用，
  但配置解析要同时兼容三套格式，复杂度最高，且用户明确不需要迁移。

选择 B，原因：用户明确要一个全新的、专为 Groot 开发服务的技能，不接受迁移负担，且存在插件与
Agent 在同一工程里协同的场景。

## 5. 设计

### 5.1 技能与命令命名

- 技能名：`groot-dev`；`SKILL.md` frontmatter `name: groot-dev`。
- 工作区入口命令：`./gd`（工作区根目录，755）。
- 工作区配置：工作区根目录的 `.groot-dev.yaml`（git 忽略）。
- 工作区显式指定环境变量：`GROOT_DEV_WORKSPACE`（替代旧的 `GP_WORKSPACE`/`GAGENTS_WORKSPACE`）。
- 技能目录显式指定环境变量：`GROOT_DEV_SKILL`（替代旧的 `GROOT_PLUGIN_DEV_SKILL`/
  `GROOT_AGENT_DEV_SKILL`）。
- `SKILL.md` 的 `description` 必须同时覆盖两类触发词：创建/修改/调试/测试/发布/删除 Groot 插件、
  创建/修改/调试/测试/发布/删除 Groot Agent（智能体）、写或更新使用手册、配置 MCP、部署到本地
  Groot、同步 Groot 源码；触发说法覆盖常见中英文关键词（"创建一个 xxx 插件 / 做个 Groot 插件 /
  改插件 / 调试插件 / 发布插件 / 删插件 / 创建一个 xxx 智能体 / 做个 Groot Agent / 改 agent /
  发布 agent / 删 agent / 测 agent / 同步 Groot 源码"等），并写明"必须配合 Superpowers 流程"。

### 5.2 工作区模型与目录规则

工作区 = 包含 `.groot-dev.yaml` 的目录（从 `$PWD` 向上查找，或 `GROOT_DEV_WORKSPACE` 指定）。
两类资产各放一个明确的容器目录：插件在 `plugins/<插件名>/`，Agent 在 `agents/<agent>/`，与宿主侧
`$GROOT_HOME/plugins/`、`$GROOT_HOME/agents/` 对称；不再把两类目录平铺在工作区根靠特征猜类型。

```text
<工作区根>/
├── .groot-dev.yaml          # 唯一本机配置（git 忽略）
├── gd                       # 入口命令，转发到技能目录 scripts/
├── AGENTS.md / CLAUDE.md    # 带 <!-- groot-dev:start/end --> 标记的规则片段
├── .gitignore
├── plugins/                 # 插件容器（新建插件时按需创建）
│   └── <插件名>/            # 插件源码目录（插件名 = 目录名）
├── agents/                  # Agent 容器（新建 Agent 时按需创建）
│   └── <agent>/             # 含 agent.md 的 Agent 目录（Agent 名 = 目录名）
├── _tests/                  # 插件测试（按需惰性生成）
│   ├── .venv/               # $GROOT_HOME/plugins/.venv 的副本（git 忽略）
│   ├── conftest.py、pytest.ini、test_plugin_logging.py
│   └── <插件名>/            # 该插件的测试
└── docs/superpowers/{specs,plans}/   # 设计文档与实施计划
```

**目录规则（脚本统一使用）：**

- 插件：`plugins/` 下不以 `_` 或 `.` 开头的子目录（沿用旧插件工作区"非插件目录以 `_`/`.` 开头"
  的约定，`plugins/` 内的这类目录不当插件枚举）。插件名 = 目录名。
- Agent：`agents/` 下直接包含 `agent.md` 的子目录（`agents/` 内不含 `agent.md` 的目录不当作
  Agent，例如将来的辅助目录）。Agent 名 = 目录名。
- 工作区根只允许出现上述固定条目（配置、`gd`、规则文件、`.gitignore`、`plugins/`、`agents/`、
  `_tests/`、`docs/` 以及 `.` 开头的隐藏目录）；根目录不放插件或 Agent 目录。
- 命名：插件名仍匹配 `^[a-z0-9][a-z0-9_-]*$` 且不能是 `healthz`，并保留旧规则"`-` 与 `_` 归一后
  重名不允许共存"（`gd plugin new` 检查 `plugins/` 下归一后重名的已有插件，旧脚本漏了这条检查，
  合并后补上）；Agent 名仍匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$` 且不能是 `groot`。旧规则里为平铺
  布局服务的保留名 `apis`、`docs` 不再需要（容器目录已隔离命名空间）。
- 插件与 Agent 在两个独立命名空间（`plugins/` 与 `agents/`），允许同名；新建时各自检查
  `plugins/<插件名>`（或 `agents/<agent>`）与宿主目标目录是否已存在。
- `init.sh` 不创建 `plugins/`、`agents/`，由 `new` 命令按需创建。


**单个 Agent 的目录结构（`agents/<agent>/`）：**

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

- **开发阶段才有的（留在工作区/仓库，不部署）**：`agents/<agent>/README.md`、工作区
  `docs/superpowers/{specs,plans}/` 下的设计文档与计划、`.groot-dev.yaml`（变量只在本机，渲染后
  不落到宿主）、`gd`、`AGENTS.md`/`CLAUDE.md`、根 `.gitignore`。
- **部署到宿主 `$GROOT_HOME/agents/<agent>/` 的**：`agent.md`、`mcp/*.json`、
  `skills/<name>/` 下全部文件；`README.md` 只排除 Agent 根级这一个（`skills/*/README.md` 保留）。
  部署时对目标里的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 渲染 `__VAR__`，其余文件原样复制。
- **生效方式**：`agent.md`、`mcp/` 改动重启 Groot 生效；`skills/` 下一次请求即生效。
- **仓库侧手册与运行期分离**：`README.md` 写明准备依赖、变量清单、部署步骤、验证与排错，不进入
  运行期目录；设计文档属于工作区级 `docs/`，不在 `<agent>/` 里。

**单个插件的目录结构（`plugins/<插件名>/`）：**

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

- **开发阶段才有的（不发布）**：`plugins/<插件名>/README.md`、`config.example.yaml`/`.json`、
  工作区 `_tests/`（`<插件名>/test_*.py`、`conftest.py`、`pytest.ini`、`test_plugin_logging.py`、
  `.venv/` 全部是开发/测试用，不进插件目录也不发布）、`docs/superpowers/{specs,plans}/`、
  `.groot-dev.yaml`、`gd`、规则文件。
- **发布到宿主 `$GROOT_HOME/plugins/<插件名>/` 的**：`app/`、`requirements.txt`、有则
  `config.yaml`/`config.json` 与 `models/`。发布是真实复制（不是软链），排除 `.git`、
  `__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、`config.example.*`；宿主里直接改动
  会被下次发布覆盖，工作区是唯一源码。
- **宿主共享、不在插件目录里也不随发布覆盖**：`$GROOT_HOME/plugins/.venv`（共享 Python 环境）、
  `$GROOT_HOME/plugins/requirements.txt`（基础依赖 `fastapi`/`uvicorn`/`python-multipart`）、
  `$GROOT_HOME/plugins/plugin.yaml`（权限与超时配置，用户手工维护，脚本不读写）。
  `requirements.txt` 里的业务依赖装进共享 `.venv`；工作区 `_tests/.venv` 只是它的副本，仅用于
  pytest。
- **生效方式**：插件不热加载，发布后必须重启 Groot；插件唯一访问路径 `/plugins/<插件名>`。

### 5.3 统一配置文件 `.groot-dev.yaml`

扁平 YAML（顶层 `KEY: value`，不支持嵌套/列表/锚点；支持整行/行内 `#` 注释与单/双引号；
`~`、`$HOME`、`${HOME}` 展开；相对路径按工作区根解析）。字段：

- `GROOT_HOME`（必填，默认 `~/.groot`）：本机 Groot 工作目录。插件根目录为
  `$GROOT_HOME/plugins`，Agent 部署目标为 `$GROOT_HOME/agents/<agent>`。
- `GROOT_URL`（必填，默认 `http://localhost:8080`）：Groot 服务地址，不带结尾斜杠。统一旧插件
  的 `GROOT_BASE_URL` 与旧 Agent 的 `GROOT_URL` 为 `GROOT_URL`。
- `GROOT_API_KEY`（可空，默认 `""`）：Groot API Key，只写本机配置，不提交。
- 资产变量（通用规则，沿用旧 Agent 技能）：凡 Agent 资产（`mcp/*.json`、`agent.md`、
  `skills/*/SKILL.md`）中出现的 `__UPPER_SNAKE__` 占位符，都在 `.groot-dev.yaml` 用同名顶层
  `KEY: VALUE` 定义，由 `gd agent deploy` 在预检后渲染；变量名与数量没有固定清单，由所用 MCP/
  资产决定（例如某 MCP 写 `"command": "__MY_MCP_BIN__"` 就加同名 `MY_MCP_BIN`）。变量缺失或为空
  时预检中止。不预置 limbs 变量，资产用到什么变量就定义什么变量。
- 两种占位符规则：`__VAR__`（`gd agent deploy` 部署时渲染；只写机器路径与随本机变化的值/凭证）、
  `${ENV}`（Groot 运行期展开，只用于 MCP 配置 `args`/`env`/`headers` 的值；凭证由 Groot 进程
  环境注入）。`$${ENV}` 是 limbs 专用写法，不引入。
- 渲染规则：只处理 `__UPPER_SNAKE__`，不改写 `${VAR}`；变量值按原样渲染（展开 `~`、`$HOME`、
  `${HOME}`）；配置为扁平 YAML，值里不要出现 `#`（会被当作行内注释截断）。
- Groot 源码只读缓存：`${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`（用户级固定路径，
  不写入配置；来源 `https://github.com/zfd81/groot.git` 的 `master`，不含 `.git`；由
  `gd plugin spull` 维护）。`gd env` 导出 `GROOT_SOURCE_CACHE_DIR` 指向它。
- 缺少 `GROOT_HOME` 或 `GROOT_URL` 时脚本报错退出；`.groot-dev.yaml` 已被 `.gitignore` 忽略、
  只填本机（含本机路径与 `GROOT_API_KEY`，不要提交）。

### 5.4 命令面 `./gd`

```text
./gd plugin new <插件名>                # 创建插件骨架（含 _tests/<插件名>/ 与 README 骨架）
./gd plugin dev <插件名> [--log-level ...] [--log-levels JSON] [--log-format ...]
./gd plugin test [pytest 参数...]       # 运行 _tests 下测试
./gd plugin publish <插件名> | --all
./gd plugin remove <插件名> [--yes]
./gd plugin spull                       # 同步 Groot 官方源码到缓存
./gd plugin sync-venv                   # 重新复制共享 .venv 到 _tests/.venv
./gd agent new <agent>
./gd agent check [agent...]
./gd agent deploy [--dry-run] [agent...]  # 省略 Agent 名 = 部署全部
./gd agent smoke [agent]
./gd agent remove <agent> [--yes]
./gd env                                # 输出可 eval 的 export 语句
./gd help
```

- 无参数打印用法；`gd plugin` / `gd agent` 后没有子命令时打印该组用法并退出 0；未知子命令组或未知命令报错 + 用法并退出非 0。
- `gd` 分发：`plugin` 组转发到 `scripts/plugin/<实现>.sh`，`agent` 组转发到
  `scripts/agent/<实现>.sh`，`env` 转发到 `scripts/env.sh`；实现脚本文件名沿用旧名
  （`plugin/{new-plugin,dev,test,publish-plugin,remove-plugin,sync-groot-source}.sh`、
  `agent/{new-agent,check,deploy,smoke,remove-agent}.sh`），另新增 `plugin/sync-venv.sh`。
- `plugin new` 保留旧别名 `create`（与旧 `gp create` 行为一致）。
- 技能目录定位顺序（`gd` 内）：`GROOT_DEV_SKILL` → 各 agent 标准技能目录
  `~/.agents/skills/groot-dev`、`~/.claude/skills/groot-dev`、`~/.codex/skills/groot-dev`、
  `~/.cursor/skills/groot-dev`、`~/.gemini/skills/groot-dev` → Claude 插件缓存
  `~/.claude/plugins/cache/*/groot-dev/*/skills/groot-dev`（按版本取最新）→ `gd` 内嵌的绝对路径。

### 5.5 脚本结构

```text
skills/groot-dev/scripts/
├── _common.sh              # 公共：技能/工作区定位、配置加载、占位符预检与渲染、目录规则辅助
├── init.sh                 # 初始化工作区
├── env.sh                  # 输出 export 语句
├── plugin/
│   ├── _env.sh             # 插件域公共：确保 _tests/ 脚手架与 _tests/.venv（惰性准备）
│   ├── new-plugin.sh  dev.sh  test.sh  publish-plugin.sh  remove-plugin.sh
│   ├── sync-groot-source.sh  sync-venv.sh
└── agent/
    ├── new-agent.sh  check.sh  deploy.sh  smoke.sh  remove-agent.sh
```

- `_common.sh` 以 `BASH_SOURCE[0]` 定位自身所在 `scripts/` 再取上一级为技能目录，因此被
  `scripts/plugin/*.sh`、`scripts/agent/*.sh` source 都能正确解析技能目录；导出 `skill_dir`、
  `templates_dir`、`workspace_root`、`config_file`，以及 `GROOT_HOME`、`GROOT_URL`、
  `GROOT_API_KEY` 等解析后的变量。
- 配置解析以旧 Agent 版 `_common.sh`（支持 `$HOME` 展开等更完善细节）为准，合并进
  `preflight_files` / `render_file`；`config_get` 等函数统一一份。`config_get` 需能取到任意
  `KEY`（用于 `__VAR__` 变量）。
- 插件域各脚本移植自 `groot-plugin-dev`，改动项：source `../_common.sh`；插件源码位置改为
  `plugins/<插件名>/`（`new-plugin.sh` 按需创建 `plugins/`，`mv` 目标与 `publish`/`dev`/`remove`
  的源路径相应调整）；配置文件名与字段（`GROOT_BASE_URL` → `GROOT_URL`）；源码缓存路径改为
  `groot-dev/groot-src`；用户可见提示中的 `./gp` 改为 `./gd plugin ...`；`publish --all` 与 `new`
  的插件枚举按 `plugins/` 下非 `_`/`.` 开头的子目录进行。
- Agent 域各脚本移植自 `groot-agent-dev`，改动项：source `../_common.sh`；Agent 源码位置改为
  `agents/<agent>/`（`new-agent.sh` 按需创建 `agents/`，`check`/`deploy`/`smoke`/`remove-agent`
  的源路径相应调整）；配置文件名改为 `.groot-dev.yaml`；提示中的 `./ga` 改为 `./gd agent ...`；
  模板路径改为 `templates/agent/...`；`docs/` 仍在工作区根；删除 `gen-skills.sh`，`deploy.sh`
  去掉 `apis` 元素与 `CMD_ALLOWED_DIRS` 校验分支，`check.sh` 去掉 `apis/*.json` 校验与
  `CMD_ALLOWED_DIRS`/`LIMBS_BIN` 相关规则；`new-agent.sh` 检查 `agents/` 下目标不存在（旧规则中
  的 `apis`/`docs` 禁名与"不得与插件重名"在新布局下不再需要）。
- `env.sh`：一次导出统一配置的 `GROOT_HOME`、`GROOT_URL`、`GROOT_SOURCE_CACHE_DIR`；`GROOT_API_KEY`
  在 stdout 非终端时输出、终端时只打注释（沿用旧行为）。用法注释写 `eval "$(./gd env)"`。

### 5.6 初始化（`init.sh`）与惰性测试环境

`init.sh [--groot-home PATH] [--url URL] [--api-key KEY] [--skill-dir PATH] [--force]`
（`cwd` 即工作区根）：

1. `.groot-dev.yaml`：不存在或带 `--force` 时写入（含三项配置与占位符说明注释）；已存在且未
   `--force` 时保留原文件并提示。
2. `gd`：每次都用模板重新生成（内嵌技能目录绝对路径，755）。
3. `AGENTS.md` / `CLAUDE.md`：不存在则复制合并后的规则模板；存在但没有 `<!-- groot-dev:start -->`
   标记则补换行后追加；已有标记块不重复追加。合并规则模板内容涵盖：工作区两类资产与目录规则、
   `./gd` 命令、必须走 Superpowers 流程且不得擅自增改需求/设计外的内容、插件硬约束（命名/日志/
   权限不改 `plugin.yaml`/源码缓存/测试环境）、Agent 硬约束（命名/委派只写 `agents`/MCP `isActive`
   显式 true/占位符与密钥规则/README 必须有/重启生效规则）、不自动重启 Groot、不自动 git commit。
4. `.gitignore`：幂等追加并集条目 `.groot-dev.yaml`、`__pycache__/`、`*.py[cod]`、`.venv/`、
   `_tests/.venv/`、`.pytest_cache/`、`models/`、`.env`、`.DS_Store`、`.superpowers/`、
   `plugins/*/config.yaml`、`plugins/*/config.json`（插件移到 `plugins/` 容器后路径变为两级，
   旧条目的 `*/config.yaml` 匹配不到，必须写成 `plugins/*/...`）。
5. 检测 `groot` 命令（PATH 里找不到时警告，提示创建/发布插件前需安装并初始化 Groot）与
   Superpowers 是否安装（未检测到给出提示与安装方式：Claude Code 可装
   `superpowers@claude-plugins-official`，其他 agent 按其 skills/plugins 机制，不绕过流程）。
6. **不**创建 `_tests/`、**不**复制 venv、不触碰 `$GROOT_HOME`、不建插件/Agent 目录、不执行
   `git init`（工作区可能已属于某个 git 仓库）、不自动 git commit。

**插件测试环境惰性准备（`scripts/plugin/_env.sh`）：**

- `ensure_test_env()`：确保 `_tests/` 存在并补齐 `conftest.py`、`pytest.ini`、
  `test_plugin_logging.py`（缺则从 `templates/plugin/` 复制）；若 `_tests/.venv` 不存在则从
  `$GROOT_HOME/plugins/.venv` 复制（先 `cp -a` 到临时目录、校验解释器、缺 pytest/httpx 时用
  `bin/python -m pip install` 补装、成功后原子替换、失败保留原环境——沿用旧插件 `init.sh` 的逻辑），
  共享 `.venv` 不存在时明确提示先执行 `groot plugins init`。
- `gd plugin new` 与 `gd plugin test` 调用 `ensure_test_env()`；`gd plugin sync-venv` 强制重新复制
  `_tests/.venv`（对应旧的 `init.sh --sync-venv`）。共享 `.venv` 不存在或 `ensure_test_env()` 失败时
  报错退出（`gd plugin new` 在建骨架前先检查共享 `.venv`，避免只建出一半），与旧插件 `init.sh` 的
  强校验一致；只用 Agent 的命令完全不受此影响。

### 5.7 `SKILL.md` 与 `references/` 组织

`SKILL.md` 保持短、做路由：

1. 一句话定位 + 标准 Agent Skill 说明 + **对话驱动**：用户用自然语言提需求，由 AI 读本技能后
   通过 shell 调用 `./gd` 与脚本完成；`./gd ...` 同时也是用户可手工复现的命令，会写进使用手册。
2. 第一步：定位或初始化工作区——从当前目录向上找 `.groot-dev.yaml`（或 `GROOT_DEV_WORKSPACE`）；
   找不到时向用户确认 `GROOT_HOME`（默认 `~/.groot`）、`GROOT_URL`（默认 `http://localhost:8080`）、
   `GROOT_API_KEY`（可空）三项后，在 `cwd` 运行 `init.sh`。
3. 动手前按任务读参考：读插件或 Agent 前分别读对应契约；插件任务先确认并读 Groot 源码缓存
   （不存在则 `./gd plugin spull`）。与 `references/` 冲突时以缓存中的官方文档与当前 `groot
   --version` 为准。
4. 强制 Superpowers 流程表（合并一份，含 `dispatching-parallel-agents`）。
5. 主要场景（按 `plugin` / `agent` 分小节，每场景几行：步骤与对应参考文档）。
6. 命令总览（`./gd` 两组子命令）。
7. 硬性约束摘要（公共 + 插件 + Agent 三块）。

`references/` 文件（按域分文件，避免上下文负担）：

```text
references/
├── config.md               # 统一配置、占位符、解析规则、env 变量、init 产物、目录规则、源码缓存、测试环境
├── plugin-contract.md      # 插件目录/入口/请求响应/并发流式/日志/一致性（移植，命令与配置名更新）
├── plugin-workflow.md      # 插件开发调试、装依赖、权限超时、测试、排错、发布前清单（移植，命令更新）
├── plugin-readme-spec.md   # 插件用户手册骨架与自检（移植）
├── agent-contract.md       # agent.md / SKILL.md / mcp 契约与运行期行为（移植，删 apis 一节）
├── agent-workflow.md       # Agent 命令、部署、校验、冒烟、删除、排错、清单（移植，删 gen-skills 一节）
├── agent-readme-spec.md    # Agent 使用手册 7 节骨架与自检（移植，删 limbs/apis 表述）
└── mcp-cookbook.md         # 通用 MCP 配置手册（移植，删末节 limbs MCP 附录）
```

旧两个 `references/readme-spec.md` 重命名为 `plugin-readme-spec.md` 与 `agent-readme-spec.md`；
旧 `workflow.md` 拆为 `plugin-workflow.md` 与 `agent-workflow.md`；`config.md` 合并为一份（删除旧
插件独有配置名，统一到 `.groot-dev.yaml`）。删除所有 limbs/apis 相关规则段落（`agent-contract.md`
第 4 节、`mcp-cookbook.md` 末节、`agent-workflow.md` 第 5 节与排错/清单中的 `gen-skills`、
`api-proxy`、`LIMBS_BIN`、`API_DIR`、`CMD_ALLOWED_DIRS`、`$${ENV}` 条目），把旧文中的
`./gp`/`./ga`/`gplugins.yaml`/`.groot-agent.yaml`/`GROOT_BASE_URL` 机械替换为新名字。

### 5.8 `templates/` 组织

```text
templates/
├── gd                      # 入口命令模板（@SKILL_DIR@ 占位；技能目录查找逻辑合并一份）
├── workspace-rules.md      # 合并后的工作区规则片段（<!-- groot-dev:start/end -->）
├── config.example.yaml     # .groot-dev.yaml 字段示例（合并旧 gplugins.example.yaml 与 groot-agent.example.yaml）
├── plugin/
│   ├── conftest.py  pytest.ini  test_plugin_logging.py  plugin-readme.md
└── agent/
    ├── agent.md  agent-readme.md  skill.md
    └── mcp-generic.json  mcp-remote.json
```

模板内容原则上原样移植，只改其中引用的命令（`./gp`→`./gd plugin`、`./ga`→`./gd agent`）、
配置文件名/字段名与规则标记。

### 5.9 仓库结构与文档

```text
groot-dev/
├── CLAUDE.md               # master 分支直接提交；必须使用 Superpowers 流程
├── README.md               # 项目说明：定位、前置条件、安装/升级/卸载、首次使用、工作区结构、
│                           #   ./gd 命令、插件与 Agent 流程、常见问题、技能目录结构、范围边界、
│                           #   开发自测（仓库自身测试的运行方式）
├── .gitignore              # 并集：.DS_Store、__pycache__/、*.py[cod]、.pytest_cache/、.venv/、_tests/.venv/、.superpowers/
├── skills/groot-dev/       # 技能本体（见上）
├── _tests/                 # 技能仓库自身的测试（见 5.10）
└── docs/
    ├── superpowers/specs/2026-12-28-groot-dev-design.md
    └── superpowers/plans/  # 实施计划（下一步 writing-plans 产出）
```

`README.md` 合并旧两仓库 README 的内容：范围边界改为"同时覆盖 Groot 插件与 Groot Agent 开发"，
不再写"不负责另一类"；删去 limbs 相关安装说明与 `gen-skills`/`apis` 章节，MCP 部分只讲通用
MCP（`mcp/<name>.json` + 通用模板）。

### 5.10 测试

- 仓库根 `_tests/` 一套 pytest，夹具集中在 `_tests/conftest.py`：`REPO_ROOT`、
  `SKILL_DIR = skills/groot-dev`、`SCRIPTS_DIR`、`TEMPLATES_DIR`、`run_script()`、
  插件测试用的 `make_fake_groot`（假 `GROOT_HOME`、`groot` 命令、`.venv`）、Agent 测试用的
  `fake_groot`、`fake_curl`（删 `fake_limbs`）。`run_script` 清除 `GROOT_DEV_WORKSPACE`、
  `GROOT_DEV_SKILL` 及 `GROOT_URL`/`GROOT_API_KEY`/`GROOT_SESSION` 等环境变量。
- 测试文件平铺，按域加前缀，避免跨目录 import 问题：

```text
_tests/
├── conftest.py
├── test_common.py          # 工作区发现、扁平 YAML 解析、preflight/render、目录规则、env.sh
├── test_init.py            # init.sh：生成物、幂等、配置保留/--force、规则标记、.gitignore
├── test_gd.py              # ./gd 分发：子命令路由、help、未知命令退出码
├── test_packaging.py       # SKILL.md frontmatter、references/scripts/templates 完整性、可执行位、README、
│                           #   技能文件无真实密钥/机器绝对路径/具体工程资产、示例用通用占位
├── test_plugin_new.py  test_plugin_dev_test.py  test_plugin_publish.py  test_plugin_remove_sync.py
└── test_agent_new.py  test_agent_check.py  test_agent_deploy.py
    test_agent_smoke.py  test_agent_remove.py
```

- 原两个 `_tests` 的用例按上述归类迁移，断言中的命令名、配置名、模板路径、缓存路径同步更新；
  删除 `test_gen_skills.py` 及所有 limbs/apis 用例；新增：`plugins/`/`agents/` 容器布局下的枚举与
  命名校验（含同名插件/Agent 可在各自容器共存、`-`/`_` 归一重名拒绝）、`gd plugin test` 惰性准备
  测试环境、`gd plugin sync-venv`、`test_gd.py`。
- TDD：实现脚本时先迁移/新增对应失败测试，再实现。

### 5.11 规则清单（合并后必须完整保留）

以下规则来自两个旧技能的 `SKILL.md` 硬性约束、`references/`（contract/workflow/readme-spec/
mcp-cookbook）、工作区规则模板、以及脚本校验（`check.sh`/`_tests/test_plugin_logging.py`/
`init.sh`/脚本参数校验）。合并技能必须全部保留（limbs/apis 专属条目除外），并做旧技能之间的
不对称补齐；实施时 `SKILL.md` 硬性约束摘要、工作区规则模板、各 `references/` 文档与脚本校验
都要与本节一致。

**公共（写入 `SKILL.md` 硬性约束、工作区规则模板与 `config.md`）：**

- 工作区由 `.groot-dev.yaml` 标识（`GROOT_DEV_WORKSPACE` 指定或向上查找），配置为扁平 YAML、
  git 忽略、只填本机；缺少 `GROOT_HOME`/`GROOT_URL` 报错；变量值里的 `~`/`$HOME`/`${HOME}` 展开、
  相对路径按工作区根解析。
- 目录规则（见 5.2）：插件在 `plugins/<插件名>/`、Agent 在 `agents/<agent>/`；`plugins/` 内非
  插件目录以 `_`/`.` 开头；Agent 目录必须直接含 `agent.md`；工作区根不放资产目录。
- 命名规则：插件 `^[a-z0-9][a-z0-9_-]*$`、不能是 `healthz`、`-`/`_` 归一重名不允许共存；Agent
  `^[A-Za-z][A-Za-z0-9_-]{0,30}$`、不能是 `groot`；Skill 目录名与 `SKILL.md` frontmatter `name`
  一致且 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`。
- **必须使用 Superpowers 流程**（不得跳过或用自行发挥代替）：需求澄清/方案设计 `brainstorming` →
  实施计划 `writing-plans` → 执行 `executing-plans` 或 `subagent-driven-development` → 写实现前
  失败测试 `test-driven-development` → 排查异常 `systematic-debugging` → 委派独立任务
  `dispatching-parallel-agents`（提示中写明子代理应加载的技能）→ 评审 `requesting-code-review`/
  `receiving-code-review` → 声称完成前 `verification-before-completion`；未安装 Superpowers 时
  提示用户在所用 agent 中安装（Claude Code 可装 `superpowers@claude-plugins-official`，其他 agent
  按其 skills/plugins 机制），不得绕过。
- **不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或删改
  规则、提示词、资产、文件或无关内容（旧 Agent 技能有此条，旧插件没有；合并后公共生效）。
- 设计文档写 `docs/superpowers/{specs,plans}/`（工作区根下）；每个插件/Agent 都持有使用手册，
  资产/配置/部署方式改动后必须同步更新手册并在插件变更记录追加条目；手册与实际不一致按缺陷处理。
- 安全：任何密钥、令牌不写进仓库资产、使用手册、日志、示例或对话记录；仓库资产里机器路径/凭证
  一律 `__VAR__` 占位符（在 `.groot-dev.yaml` 同名变量），或用 `${ENV}` 由 Groot 进程环境注入；
  手册只写变量名、含义、获取途径与 `<your-xxx>` 占位；不把 `.groot-dev.yaml` 提交进仓库。
- 不读写 `$GROOT_HOME` 下不属于本次部署/发布目标的内容（共享 `.venv` 只读复制到 `_tests/.venv`，
  不修改它；不自动触碰其它插件/Agent 目录与配置）。
- 技能内示例与模板只用通用占位（`<agent>`、`<插件名>`、`demo-agent` 等），不出现具体工程的
  Agent/插件资产、真实密钥或机器绝对路径。
- 脚本只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只提醒；用户确认后才
  重启 Groot（Web 界面「设置 → 集群管理 → 重启」或命令行终止监督进程后启动 `groot`，再用
  `$GROOT_URL/web/health` 确认恢复）。
- Agent/插件的生效方式：插件不热加载，发布后必须重启 Groot；Agent 的 `agent.md`、`mcp/` 改动需
  重启 Groot，`skills/` 下一次请求即生效。
- 用户手册读者既有人也可能有 AI：只读该手册与资产目录即可完成准备依赖、配置、部署、验证、排错。

**插件（写入 `SKILL.md` 插件硬约束块、`plugin-contract.md`、`plugin-workflow.md`、
`plugin-readme-spec.md` 与 `test_plugin_logging.py`/脚本校验）：**

- 新建：`gd plugin new <插件名>` 调 `groot plugins create` 建骨架、移入 `plugins/<插件名>/` 并
  真实复制回宿主，建 `_tests/<插件名>/`，生成 `plugins/<插件名>/README.md` 骨架（替换
  `templates/plugin/plugin-readme.md` 的 `<插件名>`）；`config.example.yaml`/`.json` 由技能在
  设计阶段确认需要配置时按需创建；`plugins/<插件名>/config.yaml`/`.json` 被 git 忽略但随发布复制。
- 工作区是唯一源码；`gd plugin publish` 真实复制到 `$GROOT_HOME/plugins/<插件名>`（宿主是独立副本，
  直接改宿主会被下次发布覆盖）；插件目录名 = 插件名 = 宿主目录名 = URL 段 = `plugin.yaml` 权限键，
  逐字一致，不做 `-`/`_` 换算；唯一访问路径 `/plugins/<插件名>`（子路径不注册）；`healthz` 保留。
- 目录契约：`app/__init__.py`（必需，可空）、`app/main.py`（必需）、`requirements.txt`、
  `README.md`（必需，不随发布复制）、有配置时 `config.example.yaml`/`.json`（必需，不随发布复制）、
  本机 `config.yaml`/`.json`（git 忽略、随发布复制）、可选 `models/`（git 忽略、随发布复制、用
  `__file__` 定位）；插件目录不建 `.venv`、不放测试（测试在 `_tests/<插件名>/`）；发布排除
  `.git`、`__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、`config.example.*`。
- 依赖：`fastapi`/`uvicorn`/`python-multipart` 由共享 `$GROOT_HOME/plugins/requirements.txt` 与
  `$GROOT_HOME/plugins/.venv` 提供，插件 `requirements.txt` 不重复声明；所有插件共享同一 `.venv`
  和进程，依赖版本必须互相兼容；业务依赖装进共享 `.venv`（`bin/python -m pip`），Groot 进程与
  `gd plugin dev` 都用它运行插件；测试只跑工作区 `_tests/.venv`（共享 `.venv` 的副本，不可搬迁，
  入口脚本 shebang 指向原路径），脚本一律用 `_tests/.venv/bin/python -m pip`/`-m pytest` 调用，
  不直接调用 `bin/pip`、`bin/pytest`；工作区不维护测试 `requirements.txt`；SDK 取
  `$GROOT_HOME/plugins/.sdk/<最新版本>`，由 `_tests/conftest.py` 自动注入。
- 入口契约：`app/main.py` 只允许 `handle`（必需）、`METHODS`、`startup`、`shutdown` 四个顶层成员；
  `handle` 可同步/异步、按 FastAPI 规则处理参数与返回；`METHODS` 缺省 `["POST"]`；`startup`/
  `shutdown` 无参数、重资源只在 `startup` 创建与校验、`shutdown` 释放；禁止 `@app.get`/自建
  FastAPI、绑端口、起 uvicorn、操作 stdin、实现 `/healthz`、改根 logger/信号处理器/进程级环境；
  内部模块一律相对导入。
- 请求/响应契约：参数作用域（query/header/cookie/JSON body/form/file/身份 `Depends(groot_identity)`）；
  Pydantic 模型 → JSON body、裸基础类型 → 查询参数；校验失败 400；业务接口返回 `dict` 或 Pydantic；
  需状态码/响应头/Cookie 时用 `Response`/`JSONResponse`；业务错误一律抛 `APIError`（400
  `invalid_request_error`、404、409、503 `code="plugin_unavailable"`）；调用方身份用
  `Depends(groot_identity)` 读 `caller`/`tenant_id`/`user_id`/`request_id`/`plugin`，不自行验签或
  查 API Key，不把 `X-Groot-*` 声明为业务参数；不手动设 `Content-Length`、不用 `X-Groot-*` 自定
  义头、响应头值必须 ASCII；请求体上限 200 MiB，大文件校验声明大小并限制读取量。
- 并发/流式：共享 GIL/CPU，不无限扩线程/子进程；CPU 密集用 `await asyncio.to_thread(...)`；流式用
  `StreamingResponse`（SSE/NDJSON/分块），主动写结束事件并在 `finally` 清理，SSE 带
  `Cache-Control: no-cache`、`X-Accel-Buffering: no`；不支持 WebSocket，不声明 `Upgrade`、不伪装 WS。
- 日志：必须 `from groot_plugin_sdk import get_logger`、`log = get_logger(__name__)`；禁止标准库
  logging/`basicConfig`/`addHandler`/`print`/自建 logger/改根 logger 或处理器；日志级别与格式由
  Groot `logging` 配置与 dev 参数控制；查日志 `groot tail -n 100 -k <插件名>`；
  `_tests/test_plugin_logging.py` 做 AST 检查。
- 一致性：同一含义的标识符在 Python 字段、JSON 属性、请求参数中同名。
- 权限与超时：脚本不读写 `$GROOT_HOME/plugins/plugin.yaml`；权限由 README 片段由用户手工配置
  （默认 `all`，按最小权限），权限点 `chat`/`status`/`detail`/`history`/`delete`/`session`/`all`；
  `startup_timeout`/`request_timeout`/`stop_timeout` 缺省 180s/120s/30s；改动后重启 Groot。
- 开发调试：`gd plugin dev <插件名>`（`--log-level`/`--log-levels`/`--log-format`，映射
  `GROOT_PLUGIN_LOG_LEVEL`/`LEVELS`/`FORMAT`），调试路径
  `/<插件名>`，dev 不校验 API Key/权限、不经过 Groot 代理，不能替代真实联调；端口以 stderr 或
  stdout `GROOT_PLUGIN_READY` 为准；日志默认 `[<插件名>]` 前缀、JSON 格式每行
  `GROOT_PLUGIN_LOG {...}`。
- 测试：测试放 `_tests/<插件名>/`；`_tests/conftest.py` 读取配置、注入最新 SDK，提供
  `client_for(name)`（需 `with`，路径 `/<名>`）、`internal_token`、`groot_base_url`、
  `groot_api_key`、`_clean_log_env`；`pytest.ini` 用 `--import-mode=importlib`、`testpaths = _tests`；必须替换真实模型后端（不下载模型、不依赖 GPU、不访问外网）；
  缺 `pytest`/`httpx` 时 `test.sh` 用 `bin/python -m pip install` 自动补装；测试环境缺共享 `.venv`
  时提示先 `groot plugins init`；`gd plugin test` 带路径参数时不自动附加 `_tests`，便于只跑单个文件。
- 发布/删除：发布后必须重启 Groot（脚本只提醒）；`gd plugin remove` 默认只打印将删路径
  （`plugins/<插件名>`、`$GROOT_HOME/plugins/<插件名>`、`_tests/<插件名>`），`--yes` 才执行，并
  提醒手工删 `plugin.yaml` 权限键、清理共享 `.venv` 依赖、重启 Groot。
- 源码缓存：只读参考，不运行脚本、不修改/推送；`gd plugin spull` 从 `zfd81/groot.git` 的 `master`
  同步（不含 `.git`，失败保留原缓存）；动手前读 `docs/plugin-development.md`、`README.md` 7.8 节、
  `internal/plugin/`、`internal/plugin/sdk/`；与 `references/` 冲突时以缓存官方文档与当前
  `groot --version` 为准。
- 插件用户手册：按 `plugin-readme-spec.md` 固定骨架（标题逐字、顺序固定）：速查、认证与权限、入参、
  出参、错误、流式协议（如适用）、安装与部署（前置条件、安装业务依赖、配置、模型/资源（如适用）、
  发布与重启、部署后自检、权限与超时）、本地调试、限制与注意事项、排错、示例与验收、变更记录；
  每节必答问题与写作规则/自检清单整体保留；代码改了手册没改视为任务未完成。

**Agent（写入 `SKILL.md` Agent 硬约束块、`agent-contract.md`、`agent-workflow.md`、
`agent-readme-spec.md`、`mcp-cookbook.md` 与 `check.sh` 校验）：**

- `agent.md`：目录名即 Agent 名；非默认 Agent 的 `description` 必填非空（否则启动时跳过并 ERROR）；
  `model` 可选且必须是 Web 界面配置过的模型名；`agents` 是唯一委派声明（省略 = 可委派给所有其他
  Agent，不需要委派必须显式 `agents: []`，空值等同 `[]`；含自身、`groot` 或未加载名字的项被忽略
  并 ERROR）；**正文禁止写委派内容**（`call_agent`、`agent_name`/`task`、可委派名单、路由说明、
  调用步骤、上下文提醒、「委派要求」等），正文只写自身职责/工具/Skill/步骤/输出/约束/结果整合；
  正文拼接顺序与自动追加委派说明的行为；不写平台通用说明、寒暄、重复 Skill 细节、"新增/相比之前"
  对比措辞；`agent.md` 只在启动时读取，改动/新增需重启 Groot；运行期删除/改名不影响已加载定义；
  拆多 Agent 调用链尽量浅、仅必要拆分；被委派方看不到历史上下文。
- Skill：只扫描 `skills/` 一级子目录的 `SKILL.md`；frontmatter `name` 必填非空且与目录名一致
  （正则见公共）；`description` 常驻模型上下文、必须写清触发场景；`dependencies` 不生效；`context`
  （`inline` 默认/`fork`/`fork_with_context`）、`agent`、`model` 按当前 Groot 版本文档使用；正文
  引用相对路径以 BaseDirectory 转绝对路径；Skill 每次请求实时扫描（增删改下一请求即生效，无需
  重启）；只对所属 Agent 可见，多 Agent 共用用相对符号链接不复制；一个 Skill 只做一件事；手写
  Skill（已无 limbs 生成物与"生成物禁止手改"规则）。
- MCP：文件 `<agent>/mcp/<name>.json`，同 Agent 内 `name` 唯一（建议文件名 = name）；`isActive`
  **必须显式 `true`**；`type` 只支持 `stdio`/`sse`/`streamable_http`；`tools` 省略或 `[]` 放行
  全部、写了则精确区分大小写放行；`error_policy` `report`（默认）/`abort`、`timeout_seconds`、
  `max_consecutive_failures`、错误信封 `groot_tool_error` 及 `code` 列表；多 Agent 共用 MCP 配置
  用相对符号链接；改 `mcp/` 任何文件需重启 Groot；若 MCP 依赖预先存在的本地目录/外部组件，在
  手册「部署步骤」写明创建/对齐方式、设计文档记录依赖来源与失败表现；新 MCP 涉及新依赖/凭证/
  权限时在设计文档写清来源、最小权限范围与失败表现。
- stdio MCP：机器相关 `command` 必须 `__VAR__` 占位符（自定义如 `__MY_MCP_BIN__`），标准系统
  命令可直接写绝对路径（如 `/bin/sh`，参数用占位符）或 PATH 命令名；不能写 `~` 或相对路径；
  Groot 不对 `command` 做环境变量展开；`args`/`env` 值支持 `${VAR}`；`env` 只引用变量名或
  `__VAR__` 占位符，禁止硬编码密钥。
- 远程 MCP：`baseUrl` 必填（Groot 不展开环境变量，随环境变化用 `__VAR__`）；`headers` 值支持
  `${VAR}`（凭证由 Groot 进程环境注入）；不覆盖 `Content-Type`/`Mcp-Session-Id`/
  `Mcp-Protocol-Version` 等传输层必需头。
- 占位符判定规则（AI 负责，不问用户"哪些字段保密"）：读 MCP 文档/`--help`/源码判定——机器路径、
  随本机变化的地址/端口/凭证 → `__VAR__`（并在 `.groot-dev.yaml` 加同名变量）；凭证也可在
  `args`/`env`/`headers` 用 `${ENV}`；协议常量、子命令、固定 flag、固定超时、非敏感固定参数 →
  直接写死；拿不准按"随本机变化/需保密"处理；把变量名、含义、获取方式告诉用户并同步到
  `<agent>/README.md` 第 4 节（只写变量名与获取途径，不写值）；`.groot-dev.yaml` 不改脚本即可
  支持任意新变量。
- 校验（`gd agent check`）：输出 `[PASS]/[FAIL]` 行，全部通过输出 `结果: 通过`，否则
  `结果: 失败` 退出 1；覆盖 Agent 命名、`agent.md` frontmatter（description 非空、`agents` 不含
  自身/`groot`、列表形式）、Skill 目录/name/description、MCP JSON 语法/顶层对象/name 唯一/
  `isActive` 显式 true/type/stdio `command` 合规/远程 `baseUrl` 非空、README 7 个核心章节、
  `TODO`/`@AGENT_NAME@` 残留、占位符在配置中已定义、密钥特征（JWT、`sk-`、长十六进制）与机器绝对
  路径（`/Users/`、`/Volumes/`、`/home/`、`/root/`）扫描；`gd agent check <agent>` 只校验指定
  Agent，指定未知 Agent 报错；删去 `apis/*.json` 校验。
- 部署（`gd agent deploy`）：`--dry-run` 只预览（rsync itemize）；预检所选 Agent 的 `agent.md`、
  `mcp/*.json`、`skills/*/SKILL.md` 所有 `__VAR__` 已定义且非空，失败在写入前中止；rsync 到
  `$GROOT_HOME/agents/<agent>/`（`--exclude '/README.md'` 只排除根级 README，`skills/*/README.md`
  保留），随后渲染目标中的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md`；增量覆盖不删除目标多出
  的文件，目标里旧的根级 `README.md` 需人工删除；未知目标（无 `agent.md`）报错退出；`GROOT_HOME`
  不存在报错；不自动重启，打印生效提示与健康命令，向用户确认后重启。
- 冒烟（`gd agent smoke [agent]`，默认 `groot`）：三层——健康检查（免认证，`GET /web/health`，任一
  MCP 带 `error` 即失败）/ API 层（`GROOT_API_KEY`：`GET /models`、`POST /chat/completions` 带
  `agent_name`）/ Web 层（`GROOT_SESSION`：`GET /web/tools`、`GET /web/skills` + `X-Agent-Name`）；
  凭证优先级环境变量 > `.groot-dev.yaml`（`GROOT_URL`/`GROOT_API_KEY`/`GROOT_SESSION`）；缺凭证的层
  打印「跳过」，输出 `结果: 部分通过（跳过 N 层；跳过不等于通过）` 退出 0，全部层执行且通过才是
  `结果: 通过`，任一层失败 `结果: 失败` 退出 1；依赖 `curl`/`jq`；Web 登录 Cookie 从浏览器
  `/ui/` 登录复制，只放环境变量不写文件。
- 删除（`gd agent remove`）：默认只打印将删路径（工作区 `agents/<agent>` 与
  `$GROOT_HOME/agents/<agent>`），`--yes` 才删；先确认含 `agent.md`；`groot` 与非法名拒绝；提示
  重启 Groot。
- 运行期接口（验证用）：`/web/health` 免认证；`/web/agents`、`/web/tools`、`/web/skills` 需 Web
  登录 Cookie，后两者用 `X-Agent-Name:<agent>`；`POST /chat/completions` 路径不带 `/v1`，需
  `Authorization: Bearer <API Key>`，请求体 `user`/`messages`/`agent_name`/`session_id`。
- Agent 使用手册：7 个核心章节骨架（标题允许同义与额外小节）、每节必答问题、写作规则（事实来自
  资产、示例必须验证或标注未执行、不写密钥/机器路径、变量名用反引号裸写不用 `__UPPER__` 语法、
  面向人和 AI、中文、不写内部提示词取舍）、自检清单整体保留；删去 limbs/apis 相关表述（第 2/3/
  4/5/7 节中的 limbs/apis/gen-skills 描述改为"自定义 MCP 写自己的可执行文件/参数"）。

## 6. 留给实施者的决定

- 测试的具体命令行（如 `PYTHONPATH=_tests python3 -m pytest _tests` 是否写进 README 的开发说明）
  由实施者定，但 `README.md` 需给出可复现的运行方式。
- 各脚本内部函数拆分、公共函数放 `_common.sh` 还是 `plugin/_env.sh` 的细节（不改变 5.5 的目录
  结构与对外行为）。
- 旧文档移植时措辞调整（不改变规则实质）。
- 模板与规则文字中为适配新命令名做的最小改写。
