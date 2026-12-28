# 插件开发、调试、测试与发布流程

## 命令总览（工作区根 `./gd`）

| 命令 | 底层脚本 | 作用 |
|---|---|---|
| `./gd plugin new <插件名>`（别名 `create`） | `new-plugin.sh` | 建骨架、移入 `plugins/<插件名>/`、真实复制到宿主、建 `_tests/<插件名>/` 与 README 骨架、惰性准备测试环境 |
| `./gd plugin dev <插件名>` | `dev.sh` | SDK dev 模式启动单个插件 |
| `./gd plugin test [pytest 参数...]` | `test.sh` | 用 `_tests/.venv` 跑 pytest |
| `./gd plugin publish <插件名>` / `--all` | `publish-plugin.sh` | 真实复制到 `$GROOT_HOME/plugins/<插件名>` |
| `./gd plugin remove <插件名> [--yes]` | `remove-plugin.sh` | 删除插件（默认只打印将删路径，`--yes` 执行） |
| `./gd plugin spull` | `sync-groot-source.sh` | 同步 Groot 官方源码（GitHub master）到用户缓存 |
| `./gd plugin sync-venv` | `sync-venv.sh` | 重新复制共享 `.venv` 到 `_tests/.venv` |
| `./gd env` | `env.sh` | 输出 export 语句，`eval "$(./gd env)"` 载入 |

`gd` 只做分发；脚本位于技能目录 `scripts/plugin/`。工作区根由 `.groot-dev.yaml` 标识（从
`$PWD` 向上找，或 `GROOT_DEV_WORKSPACE` 指定）。插件目录在 `plugins/<插件名>/`，插件名 = 目录名，
逐字一致，不做 `-`/`_` 换算；插件名匹配 `^[a-z0-9][a-z0-9_-]*$`、不能是 `healthz`、`-` 与 `_`
归一后重名不允许共存。

## Superpowers 强制流程

开发和修改中凡能用 Superpowers 的必须使用对应技能，不得跳过、不得绕过或用自行发挥代替；也
不得随意添加或修改需求与已确认设计/计划之外的内容。顺序：

需求澄清与设计（`brainstorming`）→ 实施计划（`writing-plans`）→ 执行（`executing-plans` 或
`subagent-driven-development`）→ 写实现前失败测试（`test-driven-development`）→ 排查异常
（`systematic-debugging`）→ 委派独立任务（`dispatching-parallel-agents`，提示里写明子代理应
加载的技能）→ 评审（`requesting-code-review` / `receiving-code-review`）→ 声称完成前
（`verification-before-completion`）→ 更新 README。

技能未安装时提示用户在所用 agent 中安装 Superpowers（Claude Code 可装
`superpowers@claude-plugins-official`；其他 agent 按其 skills/plugins 机制），不得绕过。工作区
规则已写入 `AGENTS.md` 与 `CLAUDE.md`（不同 agent 读取其一）。

## 1. 新建插件

1. `brainstorming`：确认请求方式、参数、错误语义、是否需要配置与 `config.example.yaml`/`.json`、
   权限点、是否需要流式；确认插件名。
2. `writing-plans`：拆骨架、依赖、实现、测试、联调步骤。
3. `./gd plugin new <插件名>`：`groot plugins create` 建骨架 → 移入工作区
   `plugins/<插件名>/` → 真实复制回宿主 `$GROOT_HOME/plugins/<插件名>/` →
   `_tests/<插件名>/` 与 `README.md` 骨架（由 `templates/plugin/plugin-readme.md` 替换
   `<插件名>`）；同时惰性准备 `_tests/` 脚手架与 `_tests/.venv`。命令在创建前检查：插件名合规
   且不与已有插件归一重名、工作区与宿主目录都不存在、共享 `.venv` 存在、`groot` 与 `rsync` 可用。
4. TDD：在 `_tests/<插件名>/test_main.py` 先写失败测试（`client_for("<插件名>")`），再实现
   `plugins/<插件名>/app/main.py`。需要配置时创建 `plugins/<插件名>/config.example.yaml`/`.json`。
5. 需要额外依赖时写入 `plugins/<插件名>/requirements.txt`（`fastapi`/`uvicorn`/`python-multipart`
   已由共享环境提供，不重复声明），装进 **Groot 共享环境**：
   `"$GROOT_HOME/plugins/.venv/bin/python" -m pip install -r plugins/<插件名>/requirements.txt`。
   装完后运行 `./gd plugin sync-venv` 刷新测试副本，再跑测试。
6. 本地调试（见第 2 节）→ 发布联调（见第 4 节）→ 更新 README（见第 6 节）。

## 2. 快循环：SDK dev 模式

```bash
./gd plugin dev <插件名>
# 可选: --log-level debug/info/warn/warning/error
#       --log-levels '{"<插件名>":"debug"}'
#       --log-format text|json
```

- 端口以 stderr 一行或 stdout `GROOT_PLUGIN_READY` 为准。
- 调试路径是 `/<插件名>`，不是 `/plugins/<插件名>`；dev 不校验 API Key 与权限点、不经过
  Groot 代理，不能替代真实联调。
- 日志默认文本行带 `[<插件名>]`，JSON 格式每行 `GROOT_PLUGIN_LOG {...}`。
- 依赖共享 `$GROOT_HOME/plugins/.venv` 与 `$GROOT_HOME/plugins/.sdk/<版本>`；共享环境未初始化
  时先执行 `groot plugins init`，SDK 在 Groot 至少启动过一次插件进程后才有。

## 3. 权限与超时（用户手工配置，脚本不写 `plugin.yaml`）

`$GROOT_HOME/plugins/plugin.yaml` 是所有插件共享的全局配置。常见片段：

```yaml
permission:
  <插件名>: chat
```

未声明时 Groot 默认 `all`；按最小权限选择 `chat`/`status`/`detail`/`history`/`delete`/
`session`/`all` 或组合。不要无必要放宽为 `all`。`startup_timeout`/`request_timeout`/
`stop_timeout` 缺省 180s/120s/30s，按需在该文件调整。改动后重启 Groot 生效。技能在发布后
提醒用户按插件 README 手工配置并重启，不自动修改该文件。

## 4. 完整联调：发布到本地 Groot

```bash
./gd plugin publish <插件名>
./gd plugin publish --all
# permission 手工配置见上；重启由用户执行（Web 界面「设置 → 集群管理 → 重启」或命令行终止监督进程后启动 groot）
eval "$(./gd env)"
groot status
curl -sS "$GROOT_URL/web/health" | python3 -m json.tool   # 看 checks.plugins
groot tail -n 100 -k <插件名>                              # 插件日志
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

- 插件不热加载：新增、改名、改代码后必须重新发布并重启 Groot。脚本只提醒，不自动重启。
- `./gd plugin publish --all` 只枚举 `plugins/` 下不以 `_` / `.` 开头的目录，拒绝归一后重名，
  不触碰 `agents/`；单个 `./gd plugin publish <插件名>` 也会检查与其它插件的归一后重名。
- 发布是真实复制到 `$GROOT_HOME/plugins/<插件名>/`，宿主里的改动会被下次发布覆盖；`README.md`
  与 `config.example.*` 不复制。
- 重启前确认无活跃会话；重启后以 `$GROOT_URL/web/health` 与 Groot 日志为准，不要只看插件目录
  存在就认为已注册。

## 5. 测试

- 测试放 `_tests/<插件名>/`；`_tests/conftest.py` 读取 `.groot-dev.yaml`，注入最新 SDK
  （`$GROOT_HOME/plugins/.sdk/<最新版本>`），提供 fixture：`client_for(name)`（需 `with`，
  路径 `/<名>`）、`internal_token`、`groot_base_url`、`groot_api_key`、`_clean_log_env`。
- `./gd plugin test -v`；`./gd plugin test _tests/<插件名>/test_main.py -v`（带路径参数时不自动
  附加 `_tests`，便于只跑单个文件）。
- `_tests/pytest.ini` 用 `--import-mode=importlib`、`testpaths = _tests`。
- `./gd plugin test`（以及 `./gd plugin new`）会惰性准备测试环境：补齐 `_tests/conftest.py`、
  `pytest.ini`、`test_plugin_logging.py`，并从共享 `$GROOT_HOME/plugins/.venv` 复制到
  `_tests/.venv`；共享 `.venv` 不存在时提示先执行 `groot plugins init`。共享环境更新后用
  `./gd plugin sync-venv` 重新复制；测试环境缺 `pytest`/`httpx` 时用 `bin/python -m pip
  install` 自动补装；不要直接调用 `bin/pip`/`bin/pytest`。
- 测试必须替换真实模型后端：不下载模型、不依赖 GPU、不访问外网。
- `_tests/test_plugin_logging.py` 会扫描 `plugins/` 下所有插件源码，禁止标准库
  logging/`print` 用法，业务日志必须用 SDK `get_logger`。

## 6. 编写/更新用户手册

按 `plugin-readme-spec.md` 的固定骨架更新 `plugins/<插件名>/README.md`，并逐项过其中的自检
清单。**每次改动插件（接口、行为、配置、依赖、错误码、部署步骤、限制）后都要执行**，并在
「变更记录」追加条目；代码改了手册没改视为任务未完成。手册读者既是人也可能是 AI：只读
README 与本插件目录即可安装、部署、调用与排错。

## 7. 同步 Groot 官方源码

```bash
./gd plugin spull
```

- 同步到 `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`（`./gd env` 导出
  `GROOT_SOURCE_CACHE_DIR`）：从 `https://github.com/zfd81/groot.git` 的 `master` 浅克隆后
  用 `git archive` 生成不含 `.git` 的覆盖式快照，失败保留原缓存不变。
- 只读参考：不要在其中运行脚本、修改或推送；动手前读 `docs/plugin-development.md`、
  `README.md` 7.8 节、`internal/plugin/`、`internal/plugin/sdk/`；与 `references/` 冲突时以缓存
  官方文档与当前 `groot --version` 为准。

## 8. 删除插件

```bash
./gd plugin remove <插件名>          # 默认只打印将删路径（尚未删除）
./gd plugin remove <插件名> --yes    # 执行删除
```

- 将删除三处：工作区 `plugins/<插件名>`、宿主 `$GROOT_HOME/plugins/<插件名>`、测试目录
  `_tests/<插件名>`；不读写 `$GROOT_HOME/plugins/plugin.yaml`。
- 删除后提醒用户：手工删除 `plugin.yaml` 中该插件的 `permission` 键、清理共享 `.venv` 中该插件
  新装的业务依赖、重启 Groot 才生效。

## 排错速查

| 现象 | 先查什么 |
|---|---|
| `/plugins/<名>` 404 | 宿主目录名与插件名逐字一致、未加子路径、三必需文件（`app/__init__.py`、`app/main.py`、`requirements.txt`）、是否重新 publish、是否重启、`/web/health` 是否 invalid |
| 503 `plugin_unavailable` | `/web/health` 的 `checks.plugins`、`startup` 异常、共享 `.venv`/基础依赖、启动超时 |
| 405 | `METHODS` 与实际调用方法不一致 |
| 400 | 参数作用域/必填项/`Content-Type: application/json`；看 `error.param` |
| 502/504 | 上游进程连接失败或等待响应头超时；`groot tail -l error` |
| `groot_plugin_sdk` 导入失败 | 手调时设 `PYTHONPATH=<.sdk/版本>`；或直接用 `./gd plugin dev` |
| 插件内部模块导入失败 | 是否相对导入 |
| WebSocket 建不起 | 当前不支持，改 SSE |
| 脚本报宿主目录不存在/已存在，或 `插件环境未初始化` | 检查 `.groot-dev.yaml` 的 `GROOT_HOME`；先 `groot plugins init` |
| 测试报共享环境不存在 / `共享测试环境不存在` | 先执行 `groot plugins init`；已更新共享环境后运行 `./gd plugin sync-venv` |
| 测试找不到 SDK | 检查 `GROOT_HOME`，确认 Groot 至少启动过一次插件进程 |
| `./gd plugin new` / `./gd plugin publish` 报归一后重名 | 已有插件与目标名 `-`/`_` 归一后相同，改插件名（不能共存） |
| 插件日志看不到 | 是否用了 SDK `get_logger`（不是标准库 logging/print）；`logging` 配置与级别 |

不要只看插件目录存在就认为已注册，以 `/web/health` 与 Groot 日志为准。

## 发布前检查清单

- [ ] 插件名、`plugins/<插件名>` 目录名、宿主目录名逐字一致；三必需文件齐全；`handle` 签名
      与返回模型明确。
- [ ] `METHODS` 与实际接口一致。
- [ ] 重资源仅在 `startup` 创建、`shutdown` 释放；无阻塞事件循环的无界任务。
- [ ] 内部模块相对导入，资源经 `__file__` 定位。
- [ ] 业务错误用 `APIError`；正常与失败路径都有测试。
- [ ] 需要身份时用 `groot_identity`，未自行验签、未信任客户端内部头。
- [ ] 未绑定端口、未启 uvicorn、未操作 stdin、未实现 `/healthz`、未改进程级全局状态。
- [ ] 业务依赖写在本插件 `requirements.txt` 并装入共享 `.venv`，与其它插件兼容；装完已用
      `./gd plugin sync-venv` 刷新测试副本。
- [ ] 插件日志全部用 `groot_plugin_sdk.get_logger`；`_tests/test_plugin_logging.py` 通过。
- [ ] `$GROOT_HOME/plugins/plugin.yaml` 权限点与超时由用户按 README 配置，无多余 `all`；脚本
      未改写该文件。
- [ ] 既用 dev 模式验证，也通过真实 Groot 验证鉴权、代理与客户端行为。
- [ ] 流式接口验证逐条读取、结束事件与异常清理；未把 SSE 当 WebSocket。
- [ ] 测试在 `_tests/<插件名>/` 并全部通过（`./gd plugin test`）。
- [ ] 开发过程按 Superpowers 流程执行（计划、TDD、评审、完成前验证）。
- [ ] `plugins/<插件名>/README.md` 按规范写完并通过自检清单（速查、认证与权限、入参、出参、
      错误、安装与部署七件套、本地调试、限制、排错、示例与验收、变更记录）。
- [ ] README 中默认值、状态码、错误码、响应头与代码一致；示例实际跑通或标注来源。
- [ ] README 未写入真实 API Key、部署地址或私有路径，并说明手册不随发布复制。
- [ ] `.groot-dev.yaml` 未被提交，任何真实 API Key 未进入仓库；`config.yaml`/`config.json`
      与 `models/` 已被 `.gitignore` 忽略。
- [ ] 已提醒用户改 `plugin.yaml` 并重启 Groot（或确认重启完成）。
