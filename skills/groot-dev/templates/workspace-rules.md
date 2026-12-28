<!-- groot-dev:start -->
# Groot 开发工作区（groot-dev）

本目录是 Groot 开发工作区，兼容插件与 Agent 两类资产：插件在 `plugins/`，Agent 在 `agents/`，
本机配置是 `.groot-dev.yaml`（已被 git 忽略，只填本机），入口命令是工作区根目录的 `./gd`
（`./gd plugin <子命令>`：`new` / `dev` / `test` / `publish` / `remove` / `spull` / `sync-venv`；
`./gd agent <子命令>`：`new` / `check` / `deploy` / `smoke` / `remove`；`./gd env`）。

- 创建、修改、调试、测试、发布、删除 Groot 插件或 Agent 时，先调用 `groot-dev` 技能，并配合
  Superpowers 流程（brainstorming → writing-plans → executing-plans 或
  subagent-driven-development → test-driven-development → systematic-debugging →
  dispatching-parallel-agents → requesting-code-review / receiving-code-review →
  verification-before-completion）。**凡能用 Superpowers 的必须使用对应技能**，不得跳过、不得绕过
  或用自行发挥代替；未安装 Superpowers 时按所用 agent 的方式安装（Claude Code 可装
  `superpowers@claude-plugins-official`）。
- **不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或删改
  规则、提示词、资产、文件或无关内容；设计文档写工作区根 `docs/superpowers/{specs,plans}/`。
- 工作区根固定条目只有 `.groot-dev.yaml`、`gd`、`AGENTS.md` / `CLAUDE.md`、`.gitignore`、
  `plugins/`、`agents/`、`_tests/`、`docs/` 以及 `.` 开头的隐藏目录，根目录不放插件或 Agent 目录。
- 插件在 `plugins/<插件名>/`：插件名 = 目录名，逐字一致（不做 `-`/`_` 换算），匹配
  `^[a-z0-9][a-z0-9_-]*$`，不能是 `healthz`，`-` 与 `_` 归一后重名不允许共存；`plugins/` 下
  `_` / `.` 开头的目录不是插件。Agent 在 `agents/<agent>/`：目录必须直接含 `agent.md`，目录名 =
  Agent 名，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能是 `groot`；插件与 Agent 命名空间独立，允许同名。
- 安全：任何密钥、令牌不得写进仓库资产、使用手册、日志、示例或对话记录；仓库资产（`mcp/*.json`、
  `agent.md`、`skills/*/SKILL.md`）里的机器路径与凭证一律写 `__UPPER_SNAKE__` 占位符，并在本机
  `.groot-dev.yaml` 追加同名 `KEY: VALUE`（值里不要有 `#`，扁平 YAML）；也可用 `${ENV}` 由 Groot
  进程环境注入（只在 MCP 的 `args`/`env`/`headers` 值中使用）。不把 `.groot-dev.yaml` 提交进仓库。
- 脚本只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只提醒；用户确认后重启
  Groot（Web 界面「设置 → 集群管理 → 重启」或命令行终止监督进程后启动 `groot`），再用
  `$GROOT_URL/web/health` 确认恢复。
- 每个插件与 Agent 都必须有 `README.md` 使用手册（仓库侧文档，不随发布/部署生效），读者既有人
  也可能有 AI：只读该手册与资产目录即可完成准备依赖、配置、部署、验证、排错；资产、配置或部署
  方式改动必须同步更新手册并在插件 README 变更记录追加条目，手册与实际不一致按缺陷处理。
- 公共：工作区由工作区根的 `.groot-dev.yaml` 标识（`GROOT_DEV_WORKSPACE` 可显式指定，脚本从
  `$PWD` 向上查找）；`.groot-dev.yaml` 只填 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY` 与资产
  用到的变量，缺失 `GROOT_HOME`/`GROOT_URL` 时脚本报错退出；值中 `~`/`$HOME`/`${HOME}` 会展开，
  相对路径按工作区根解析。
- 不读写 `$GROOT_HOME` 下不属于本次发布/部署目标的内容（共享 `.venv` 只读复制到 `_tests/.venv`，
  不修改它；不自动触碰其它插件/Agent 目录与配置）。

## 插件硬约束

- 目录契约：`plugins/<插件名>/` 含 `app/__init__.py`、`app/main.py`、`requirements.txt`、
  `README.md`（不随发布复制）、有配置时 `config.example.yaml`/`.json`（不随发布复制）、本机
  `config.yaml`/`.json`（git 忽略、随发布复制）、可选 `models/`（git 忽略、随发布复制）；插件
  目录不建 `.venv`、不放测试，测试放 `_tests/<插件名>/`。
- 工作区是唯一源码：`./gd plugin publish` 真实复制到 `$GROOT_HOME/plugins/<插件名>`，宿主里的
  改动会被下次发布覆盖；发布排除 `.git`、`__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、
  `README.md`、`config.example.*`；插件唯一访问路径 `/plugins/<插件名>`。
- 日志必须用 `from groot_plugin_sdk import get_logger`、`log = get_logger(__name__)`；禁止标准库
  logging、`print`、自建 logger 或改根 logger（`_tests/test_plugin_logging.py` 做 AST 检查）。
- 共享环境：`fastapi`/`uvicorn`/`python-multipart` 由 `$GROOT_HOME/plugins/.venv` 提供，插件
  `requirements.txt` 不重复声明；所有插件共用同一 `.venv`，业务依赖装进共享 `.venv`（用
  `bin/python -m pip`，不直接调用 `bin/pip`）；测试只跑工作区 `_tests/.venv`（共享 `.venv` 的副本，
  由 `./gd plugin new` / `./gd plugin test` 惰性准备，`./gd plugin sync-venv` 重新复制），缺共享
  `.venv` 时先执行 `groot plugins init`。
- 不改 `$GROOT_HOME/plugins/plugin.yaml`：权限与超时由用户按插件 README 中的片段手工配置
  （脚本不读写该文件），改动后重启 Groot 生效。
- 插件不热加载，发布后必须重启 Groot；Groot 源码只读缓存
  `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`（`./gd plugin spull` 同步），动手前先读
  官方开发文档与当前 `groot --version`，只读不修改，与技能参考冲突时以官方源码为准。

## Agent 硬约束

- `agent.md` 的委派只通过 frontmatter 的 `agents` 声明（不需要委派时必须显式写 `agents: []`，
  不要省略该键）；**正文禁止写委派内容**：`call_agent`、`agent_name`/`task` 参数、可委派名单、
  按场景路由说明、调用步骤、「委派要求」等，Groot 会自动挂载工具并追加委派说明；正文只写自身
  职责、工具、Skill、工作步骤、输出与结果整合规则。非默认 Agent 的 `description` 必填非空。
- Skill 放 `agents/<agent>/skills/<name>/SKILL.md`：frontmatter `name` 必填且与目录名一致
  （`^[A-Za-z][A-Za-z0-9_-]{0,63}$`），`description` 写清触发场景；Skill 每次请求实时扫描，
  增删改下一次请求即生效，无需重启；只对所属 Agent 可见，多 Agent 共用用相对符号链接。
- MCP 配置写 `agents/<agent>/mcp/<name>.json`：同 Agent 内 `name` 唯一，`isActive` **必须显式
  `true`**，`type` 只支持 `stdio`/`sse`/`streamable_http`；stdio 的 `command` 机器相关路径必须用
  `__VAR__` 占位符（不能写 `~` 或相对路径），远程 MCP 必填 `baseUrl`；`args`/`env`/`headers`
  的值可用 `${ENV}` 由 Groot 进程环境注入，禁止硬编码密钥；占位符变量名、含义与获取方式同步写进
  `<agent>/README.md`（只写变量名与获取途径，不写值）。
- 每个 Agent 目录必须有 `README.md` 使用手册（仓库侧文档，不随部署发布），覆盖 7 个核心章节；
  改资产后同步更新手册，部署前先跑 `./gd agent check`。
- 部署：`./gd agent deploy` 只复制 `agent.md`、`mcp/`、`skills/`（根级 `README.md` 不部署），并在
  预检通过后渲染 `__VAR__`；`agent.md`、`mcp/` 改动需重启 Groot 生效，`skills/` 下一次请求即生效；
  脚本不自动重启 Groot，只提醒。删除用 `./gd agent remove <agent> [--yes]`，改完需重启 Groot。
<!-- groot-dev:end -->
