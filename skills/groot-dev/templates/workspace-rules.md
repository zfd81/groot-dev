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
  `superpowers@claude-plugins-official`），不得绕过。
- **不得随意添加或修改**：改什么、怎么改以用户需求和已确认的设计/计划为准，不擅自新增或删改
  规则、提示词、资产、文件或无关内容；设计文档写工作区根 `docs/superpowers/{specs,plans}/`。
- 工作区根固定条目只有 `.groot-dev.yaml`、`gd`、`AGENTS.md` / `CLAUDE.md`、`.gitignore`、
  `plugins/`、`agents/`、`_tests/`、`docs/` 以及 `.` 开头的隐藏目录，根目录不放插件或 Agent 目录。
- 插件在 `plugins/<插件名>/`：插件名 = 目录名，逐字一致（不做 `-`/`_` 换算），匹配
  `^[a-z0-9][a-z0-9_-]*$`，不能是 `healthz`，`-` 与 `_` 归一后重名不允许共存；`plugins/` 下
  `_` / `.` 开头的目录不是插件。Agent 在 `agents/<agent>/`：目录必须直接含 `agent.md`，目录名 =
  Agent 名，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能是 `groot`；插件与 Agent 命名空间独立，允许同名。
  Skill 目录名与 `SKILL.md` frontmatter `name` 一致，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,63}$`。
- 安全：任何密钥、令牌不得写进仓库资产、使用手册、日志、示例或对话记录；仓库资产（`mcp/*.json`、
  `agent.md`、`skills/*/SKILL.md`）里的机器路径与凭证一律写 `__UPPER_SNAKE__` 占位符，并在本机
  `.groot-dev.yaml` 追加同名 `KEY: VALUE`（值里不要有 `#`，扁平 YAML）；也可用 `${ENV}` 由 Groot
  进程环境注入（只在 MCP 的 `args`/`env`/`headers` 值中使用）。占位符只有这两种；不把
  `.groot-dev.yaml` 提交进仓库，手册只写变量名、含义、获取途径与 `<your-xxx>` 占位。
- 示例与模板只用通用占位（`<agent>`、`<插件名>`、`demo-agent` 等），不出现具体工程的资产、真实
  密钥或机器绝对路径。
- 脚本只写工作区文件与宿主目标，**不自动重启 Groot、不自动 git commit**，只提醒；用户确认后重启
  Groot（Web 界面「设置 → 集群管理 → 重启」或命令行终止监督进程后启动 `groot`），再用
  `$GROOT_URL/web/health` 确认恢复。
- 每个插件与 Agent 都必须有 `README.md` 使用手册（仓库侧文档，不随发布/部署生效），读者既有人
  也可能有 AI：只读该手册与资产目录即可完成准备依赖、配置、部署、验证、排错；资产、配置或部署
  方式改动必须同步更新手册并在插件 README 变更记录追加条目，手册与实际不一致按缺陷处理。
- 公共：工作区由工作区根的 `.groot-dev.yaml` 标识（`GROOT_DEV_WORKSPACE` 可显式指定，脚本从
  `$PWD` 向上查找）；`.groot-dev.yaml` 只填 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY` 与资产
  用到的变量，缺少 `GROOT_HOME`/`GROOT_URL` 时脚本报错退出；值中 `~`/`$HOME`/`${HOME}` 会展开，
  相对路径按工作区根解析。
- 不读写 `$GROOT_HOME` 下不属于本次发布/部署目标的内容（共享 `.venv` 只读复制到 `_tests/.venv`，
  不修改它；不自动触碰其它插件/Agent 目录与配置）。

## 插件硬约束

- 新建用 `./gd plugin new <插件名>`（调 `groot plugins create`，移入 `plugins/<插件名>/` 并真实
  复制回宿主，建 `_tests/<插件名>/` 与 README 骨架），不手工仿造骨架；`config.example.yaml`/
  `.json` 在设计确认需要配置时按需创建；`plugins/<插件名>/config.yaml`/`.json` 被 git 忽略但
  随发布复制。
- 目录契约：`plugins/<插件名>/` 含 `app/__init__.py`（必需，可空）、`app/main.py`（必需）、
  `requirements.txt`、`README.md`（不随发布复制）、有配置时 `config.example.yaml`/`.json`
  （不随发布复制）、本机 `config.yaml`/`.json`（git 忽略、随发布复制）、可选 `models/`（git
  忽略、随发布复制，用 `__file__` 定位）；插件目录不建 `.venv`、不放测试，测试放
  `_tests/<插件名>/`。
- 工作区是唯一源码：`./gd plugin publish` 真实复制到 `$GROOT_HOME/plugins/<插件名>`，宿主里的
  改动会被下次发布覆盖；插件目录名 = 插件名 = 宿主目录名 = URL 段 = `plugin.yaml` 权限键，逐字
  一致；唯一访问路径 `/plugins/<插件名>`（子路径不注册），`healthz` 保留；发布排除 `.git`、
  `__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、`config.example.*`。
- 入口契约：`app/main.py` 只允许 `handle`（必需）、`METHODS`、`startup`、`shutdown` 四个顶层
  成员；`METHODS` 缺省 `["POST"]`；`startup`/`shutdown` 无参数，重资源只在 `startup` 创建与
  校验、`shutdown` 释放；禁止 `@app.get`/自建 FastAPI、绑端口、起 uvicorn、操作 stdin、实现
  `/healthz`、改根 logger/信号处理器/进程级环境；内部模块一律相对导入。
- 请求/响应：参数作用域覆盖 query/header/cookie/JSON body/form/file 与身份
  `Depends(groot_identity)`；Pydantic 模型 → JSON body、裸基础类型 → 查询参数；校验失败 400；
  业务接口返回 `dict` 或 Pydantic，需状态码/响应头/Cookie 时用 `Response`/`JSONResponse`；
  业务错误一律抛 `APIError`（400 `invalid_request_error`、404、409、503
  `code="plugin_unavailable"`）；身份用 `Depends(groot_identity)` 读
  `caller`/`tenant_id`/`user_id`/`request_id`/`plugin`，不自行验签或查 API Key，不把
  `X-Groot-*` 声明为业务参数；不手动设 `Content-Length`、不用 `X-Groot-*` 自定义头、响应头值
  必须 ASCII；请求体上限 200 MiB，大文件校验声明大小并限制读取量。
- 并发/流式：共享 GIL/CPU，不无限扩线程/子进程；CPU 密集用 `await asyncio.to_thread(...)`；
  流式用 `StreamingResponse`（SSE/NDJSON/分块），主动写结束事件并在 `finally` 清理，SSE 带
  `Cache-Control: no-cache`、`X-Accel-Buffering: no`；不支持 WebSocket，不声明 `Upgrade`、不
  伪装 WS。同一含义的标识符在 Python 字段、JSON 属性、请求参数中同名。
- 日志必须用 `from groot_plugin_sdk import get_logger`、`log = get_logger(__name__)`；禁止标准库
  logging/`basicConfig`/`addHandler`/`print`、自建 logger 或改根 logger/处理器
  （`_tests/test_plugin_logging.py` 做 AST 检查）；日志级别与格式由 Groot `logging` 配置与 dev
  参数控制，查日志用 `groot tail -n 100 -k <插件名>`。
- 共享环境：`fastapi`/`uvicorn`/`python-multipart` 由 `$GROOT_HOME/plugins/.venv` 提供，插件
  `requirements.txt` 不重复声明；所有插件共用同一 `.venv` 与进程，业务依赖装进共享 `.venv`
  （用 `bin/python -m pip`，不直接调用 `bin/pip`），依赖版本必须互相兼容；测试只跑工作区
  `_tests/.venv`（共享 `.venv` 的副本，不可搬迁，由 `./gd plugin new` / `./gd plugin test` 惰性
  准备，`./gd plugin sync-venv` 重新复制），脚本一律用 `_tests/.venv/bin/python -m pip` /
  `-m pytest`，不直接调用 `bin/pytest`；工作区不维护测试 `requirements.txt`；SDK 取
  `$GROOT_HOME/plugins/.sdk/<最新版本>`，由 `_tests/conftest.py` 自动注入；缺共享 `.venv` 时先
  执行 `groot plugins init`。
- 测试：测试放 `_tests/<插件名>/`；`_tests/conftest.py` 读取配置、注入最新 SDK，提供
  `client_for(name)`（需 `with`，路径 `/<名>`）、`internal_token`、`groot_base_url`、
  `groot_api_key`、`_clean_log_env`；`_tests/pytest.ini` 用 `--import-mode=importlib`、
  `testpaths = _tests`；必须替换真实模型后端（不下载模型、不依赖 GPU、不访问外网）；缺
  `pytest`/`httpx` 时 `test.sh` 用 `bin/python -m pip install` 自动补装；`./gd plugin test` 带
  路径参数时不自动附加 `_tests`。
- 开发调试：`./gd plugin dev <插件名>`（`--log-level`/`--log-levels`/`--log-format`，映射
  `GROOT_PLUGIN_LOG_LEVEL`/`LEVELS`/`FORMAT`），调试路径 `/<插件名>`；dev 不校验 API Key/权限、
  不经过 Groot 代理，不能替代真实联调；端口以 stderr 或 stdout `GROOT_PLUGIN_READY` 为准；日志
  默认 `[<插件名>]` 前缀、JSON 格式每行 `GROOT_PLUGIN_LOG {...}`。
- 不改 `$GROOT_HOME/plugins/plugin.yaml`：权限由用户按插件 README 中的片段手工配置（默认 `all`，
  按最小权限；权限点 `chat`/`status`/`detail`/`history`/`delete`/`session`/`all`），`startup_timeout`/
  `request_timeout`/`stop_timeout` 缺省 180s/120s/30s，改动后重启 Groot 生效。
- 插件不热加载，发布后必须重启 Groot；`./gd plugin remove <插件名>` 默认只打印将删路径
  （`plugins/<插件名>`、`$GROOT_HOME/plugins/<插件名>`、`_tests/<插件名>`），`--yes` 才执行，
  并提醒手工删 `plugin.yaml` 权限键、清理共享 `.venv` 依赖、重启 Groot。
- Groot 源码只读缓存
  `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`（`./gd plugin spull` 从
  `zfd81/groot.git` 的 `master` 同步，不含 `.git`，失败保留原缓存），动手前先读
  `docs/plugin-development.md`、`README.md` 7.8 节、`internal/plugin/`、`internal/plugin/sdk/`；
  只读不修改、不运行其中脚本、不推送；与技能参考冲突时以官方源码与当前 `groot --version` 为准。
- 插件用户手册 `plugins/<插件名>/README.md` 按 `plugin-readme-spec.md` 固定骨架（标题逐字、顺序
  固定）：速查、认证与权限、入参、出参、错误、流式协议（如适用）、安装与部署（前置条件、安装
  业务依赖、配置、模型/资源（如适用）、发布与重启、部署后自检、权限与超时）、本地调试、限制与
  注意事项、排错、示例与验收、变更记录；每节必答问题与写作规则/自检清单整体保留；代码改了手册
  没改视为任务未完成。

## Agent 硬约束

- `agent.md` 的委派只通过 frontmatter 的 `agents` 声明（不需要委派时必须显式写 `agents: []`，
  不要省略该键；省略键 = 可委派给所有其他 Agent，空值等同 `[]`；含自身、`groot` 或未加载名字的
  项被忽略并 ERROR）；**正文禁止写委派内容**：`call_agent`、`agent_name`/`task` 参数、可委派
  名单、按场景路由说明、调用步骤、上下文提醒、「委派要求」等，Groot 会自动挂载工具并追加委派
  说明（正文拼接顺序为 `agent.md` 正文 → 调用方 system 消息 → 自动追加的委派说明）；正文只写
  自身职责、工具、Skill、工作步骤、输出与结果整合规则。非默认 Agent 的
  `description` 必填非空（否则启动时跳过并 ERROR）；`model` 可选且必须是 Web 界面配置过的模型名；
  不写平台通用说明、寒暄、重复 Skill 细节或“新增/相比之前”对比措辞；`agent.md` 只在启动时读取，
  改动/新增需重启 Groot，运行期删除/改名不影响已加载定义；拆多 Agent 调用链尽量浅、仅必要拆分，
  被委派方看不到历史上下文。
- Skill 放 `agents/<agent>/skills/<name>/SKILL.md`（只扫描 `skills/` 一级子目录）：frontmatter
  `name` 必填且与目录名一致（`^[A-Za-z][A-Za-z0-9_-]{0,63}$`），`description` 常驻模型上下文、
  必须写清触发场景；`dependencies` 不生效，`context`（`inline` 默认/`fork`/`fork_with_context`）、
  `agent`、`model` 按当前 Groot 版本文档使用；正文相对路径以 BaseDirectory 转绝对路径；Skill 每次
  请求实时扫描，增删改下一次请求即生效，无需重启；只对所属 Agent 可见，多 Agent 共用用相对符号
  链接不复制；一个 Skill 只做一件事；一律手写 Skill，不使用生成物。
- MCP 配置写 `agents/<agent>/mcp/<name>.json`：同 Agent 内 `name` 唯一（建议文件名 = name），
  `isActive` **必须显式 `true`**，`type` 只支持 `stdio`/`sse`/`streamable_http`；`tools` 省略或
  `[]` 放行全部，写了则精确区分大小写放行；`error_policy` `report`（默认）/`abort`、
  `timeout_seconds`、`max_consecutive_failures`、错误信封 `groot_tool_error` 及 `code` 列表；
  多 Agent 共用 MCP 配置用相对符号链接；改 `mcp/` 任何文件需重启 Groot。
- stdio MCP 的 `command` 机器相关路径必须用 `__VAR__` 占位符（自定义如 `__MY_MCP_BIN__`；
  标准系统命令可直接写绝对路径如 `/bin/sh`，参数用占位符），不能写 `~` 或相对路径，Groot 不对
  `command` 做环境变量展开；`args`/`env` 值支持 `${VAR}`，`env` 只引用变量名或 `__VAR__` 占位符，
  禁止硬编码密钥。远程 MCP 必填 `baseUrl`（Groot 不展开环境变量，随环境变化用 `__VAR__`），
  `headers` 值支持 `${VAR}`，不覆盖 `Content-Type`/`Mcp-Session-Id`/`Mcp-Protocol-Version` 等
  传输层必需头。
- 占位符判定由 AI 负责（不问用户“哪些字段保密”）：读 MCP 文档/`--help`/源码判定——机器路径、
  随本机变化的地址/端口/凭证 → `__VAR__` 并在 `.groot-dev.yaml` 加同名变量；凭证也可在
  `args`/`env`/`headers` 用 `${ENV}`；协议常量、子命令、固定 flag、固定超时、非敏感固定参数 →
  直接写死；拿不准按「随本机变化/需保密」处理；把变量名、含义、获取方式同步写进
  `<agent>/README.md` 第 4 节（只写变量名与获取途径，不写值）。
- 若 MCP 依赖预先存在的本地目录/外部组件，在手册「部署步骤」写明创建/对齐方式，设计文档记录
  依赖来源与失败表现；新 MCP 涉及新依赖/凭证/权限时在设计文档写清来源、最小权限范围与失败表现。
- 每个 Agent 目录必须有 `README.md` 使用手册（仓库侧文档，不随部署发布），覆盖 7 个核心章节
  （标题允许同义与额外小节），保留每节必答问题、写作规则（事实来自资产、示例必须验证或标注未
  执行、不写密钥/机器路径、变量名用反引号裸写不用 `__UPPER__` 语法、面向人和 AI、中文、不写内部
  提示词取舍）与自检清单；改资产后同步更新手册，部署前先跑 `./gd agent check`。
- 校验与冒烟：`./gd agent check [agent...]` 输出 `[PASS]`/`[FAIL]` 行，全部通过输出
  `结果: 通过`，否则 `结果: 失败` 退出 1（覆盖命名、`agent.md`/Skill/MCP 格式与命名、README 7 章、
  `TODO`/`@AGENT_NAME@` 残留、占位符已定义、密钥特征与机器绝对路径扫描）；`./gd agent smoke
  [agent]`（默认 `groot`）健康检查 / `GROOT_API_KEY` API 层 / `GROOT_SESSION` Web 层，缺凭证的
  层打印「跳过」，`结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）` 退出 0，全部执行且通过才是
  `结果: 通过`，任一层失败 `结果: 失败` 退出 1。
- 部署：`./gd agent deploy [--dry-run] [agent...]` 只复制 `agent.md`、`mcp/`、`skills/`（根级
  `README.md` 不部署，`skills/*/README.md` 保留；`--dry-run` 只预览），预检所有 `__VAR__` 已定义
  且非空失败在写入前中止，随后渲染目标中的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md`；增量
  覆盖不删除目标多余文件，旧根级 `README.md` 需人工删除；未知目标（无 `agent.md`）与
  `GROOT_HOME` 不存在报错；`agent.md`、`mcp/` 改动需重启 Groot 生效，`skills/` 下一次请求即生效；
  脚本不自动重启 Groot，只提醒。删除用 `./gd agent remove <agent> [--yes]`（默认只打印工作区
  `agents/<agent>` 与 `$GROOT_HOME/agents/<agent>`），`groot` 与非法名拒绝，删除后重启 Groot。
- 运行期接口（验证用）：`/web/health` 免认证；`/web/agents`、`/web/tools`、`/web/skills` 需 Web
  登录 Cookie（后两者带 `X-Agent-Name:<agent>`）；`POST /chat/completions` 路径不带 `/v1`，需
  `Authorization: Bearer <API Key>`，请求体 `user`/`messages`/`agent_name`/`session_id`。Web 登录
  Cookie 从浏览器 `/ui/` 登录复制；环境变量优先，也可写在本机 `.groot-dev.yaml`，不要写进仓库
  文件或 Agent 资产（`agent.md`、`skills/*/SKILL.md`、`mcp/*.json`）。
<!-- groot-dev:end -->
