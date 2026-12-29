# Agent 开发、校验、部署与排错流程

## 命令总览（工作区根 `./gd`）

| 命令 | 底层脚本 | 作用 |
|------|----------|------|
| `./gd agent new <agent>` | `new-agent.sh` | 建骨架：`agents/<agent>/` 下的 `agent.md`、`README.md`、`mcp/`、`skills/`；工作区或宿主已有同名目标时报错 |
| `./gd agent check [agent...]` | `check.sh` | 静态校验 Agent 资产与使用手册（无凭证可跑） |
| `./gd agent deploy [--dry-run] [agent...]` | `deploy.sh` | 同步 Agent → `$GROOT_HOME/agents/<agent>/`，渲染 `__VAR__` |
| `./gd agent smoke [agent]` | `smoke.sh` | 三层冒烟：健康检查 / API / Web（默认 `groot`） |
| `./gd agent remove <agent> [--yes]` | `remove-agent.sh` | 删除 Agent（默认只打印，`--yes` 执行） |
| `./gd env` | `env.sh` | 输出可 eval 的环境变量 |

`./gd` 只做分发；脚本位于技能目录 `scripts/agent/`。工作区由工作区根 `.groot-dev.yaml` 标识
（从 `$PWD` 向上查找，或 `GROOT_DEV_WORKSPACE` 指定）。Agent 在 `agents/<agent>/`，Agent 名 =
目录名，匹配 `^[A-Za-z][A-Za-z0-9_-]{0,30}$`，不能是 `groot`；插件与 Agent 分属 `plugins/` 与
`agents/` 两个容器，允许同名。

## Superpowers 强制流程

开发和修改中凡能用 Superpowers 的必须使用对应技能，不得跳过或自行替代；不得随意添加或修改
需求与已确认设计/计划之外的内容。顺序：

需求澄清与设计（`brainstorming`）→ 写实施计划（`writing-plans`）→ 执行（`executing-plans` 或
`subagent-driven-development`）→ 写实现前失败测试（`test-driven-development`）→
`systematic-debugging`（遇 bug/失败）→ 委派独立任务（`dispatching-parallel-agents`，提示里写明
子代理应加载的技能）→ 评审（`requesting-code-review` / `receiving-code-review`）→
`verification-before-completion` → 更新手册。

技能未安装时提示用户在所用 agent 中安装 Superpowers（Claude Code 可装
`superpowers@claude-plugins-official`；其他 agent 按其 skills/plugins 机制），不得绕过。工作区
规则已写入 `AGENTS.md` 与 `CLAUDE.md`，本目录新会话也遵守。

## 1. 初始化工作区

用户首次在某目录使用技能时：

1. 向上找 `.groot-dev.yaml`；找到则直接读取。
2. 找不到时向用户确认：`GROOT_HOME`（默认 `~/.groot`）、`GROOT_URL`（默认
   `http://localhost:8080`）、`GROOT_API_KEY`（可空，Web 界面创建）。
3. 在当前目录运行 `bash <技能目录>/scripts/init.sh --groot-home ... --url ... --api-key ...`，
   写出 `.groot-dev.yaml`（唯一本机配置，字段参考技能目录 `templates/config.example.yaml`）、
   `gd`、`AGENTS.md`/`CLAUDE.md` 规则片段与 `.gitignore` 条目。已有 `.groot-dev.yaml` 时保留
   原配置，只补齐 `gd`、规则与 `.gitignore`（可用于接入已有工作区；覆盖配置需 `--force`）。
   `.groot-dev.yaml` 只含核心字段；**MCP/资产变量不预置、无固定清单**：写资产时每出现一个
   `__VAR__` 占位符，就在 `.groot-dev.yaml` 追加同名 `KEY: VALUE`（变量名与取值由该 MCP/资产
   决定）。
4. `init.sh` 不改 `$GROOT_HOME`、不建 `agents/` 目录、不创建 `_tests/`、不自动提交。

## 2. 创建 Agent

1. `brainstorming`：定边界（解决什么、不解决什么、输入输出形态；只是某条流程优先做成 Skill）；
   选工具（知识/流程用 Skill；需要外部能力时用自定义 MCP（`mcp/*.json`）；能用现有工具组合
   解决的不新增 MCP）；定是否拆分多 Agent 与委派范围（委派范围只写进 `agent.md` frontmatter 的
   `agents`；不需要委派时显式写 `agents: []`，不要省略该键）。
2. `writing-plans`：拆设计文档、骨架、实现、校验、部署、冒烟、手册步骤。设计文档写
   `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`，计划写
   `docs/superpowers/plans/`。
3. `./gd agent new <agent>` 建骨架（`agents/<agent>/agent.md`、`README.md`、`mcp/`、`skills/`；
   工作区或宿主 `$GROOT_HOME/agents/<agent>` 已有同名目标时报错，不改写既有路径）；按
   `agent-contract.md` 写 `agent.md`、`skills/<name>/SKILL.md`。
   委派只在 `agent.md` frontmatter 的 `agents` 声明；**正文禁止写委派内容**：`call_agent`、
   `agent_name`/`task` 参数、可委派名单、按场景路由说明、调用步骤或「委派要求」——Groot 会在
   有可委派对象时自动挂载工具并追加委派说明，重复写会诱导模型输出错误内容。正文只写自身
   职责、工作步骤、输出格式、约束与结果整合规则。
4. 需要 MCP 时按 `mcp-cookbook.md`：通用 MCP 写 `agents/<agent>/mcp/<name>.json`（模板
   `templates/agent/mcp-generic.json`）；远程 MCP 用 `baseUrl` 并加 `headers`（模板
   `templates/agent/mcp-remote.json`）。**由你读 MCP 文档/`--help`/源码判定**哪些值是机器
   路径/凭证（写成 `__VAR__` 并在 `.groot-dev.yaml` 加同名变量；凭证也可在
   `args`/`env`/`headers` 用 `${ENV}`）、哪些是固定常量（直接写死）；标准系统命令可直接写
   `/bin/sh`。用户只给 MCP 位置与文档，不需要指认哪里要占位符；判定结果写进设计文档与
   `<agent>/README.md` 第 4 节。
5. `./gd agent check <agent>` 通过。
6. 按 `agent-readme-spec.md` 写完 `agents/<agent>/README.md`（7 个核心章节，可额外加节），再跑
   一次 `./gd agent check <agent>`。
7. `./gd agent deploy <agent>`；提醒用户**重启 Groot**。
8. `./gd agent smoke <agent>`；有 Key 时再跑一次真实对话；未执行的层如实说明。
9. `requesting-code-review` / `receiving-code-review` 处理评审意见；
   `verification-before-completion` 核对证据后再宣称完成。

## 3. 修改 Agent / 新增 MCP

- 先读该 Agent 的 `.groot-dev.yaml` 相关变量与 `README.md`、相关资产；在
  `docs/superpowers/specs/` 写/更新设计文档再动文件。
- 改 `agent.md` 或 `mcp/` → 部署后需重启 Groot；改 `skills/` → 下一次请求即生效。
- 若 `agent.md` 正文写了委派内容（`call_agent`、`agent_name`、`task`、可委派名单、按场景路由
  说明或「委派要求」段落），删掉这些内容，只保留 frontmatter 的 `agents` 与自身职责/工作
  步骤/输出/约束/结果整合规则；不需要委派时确认显式写了 `agents: []`。
- 新增 MCP 涉及新依赖、凭证或权限时，在设计文档写清来源、最小权限范围与失败表现；若 MCP 依赖
  预先存在的本地目录或外部组件，在手册「部署步骤」写明创建/对齐方式。
- 新增资产变量时在 `.groot-dev.yaml` 追加同名 `KEY: VALUE`，并把变量名、含义、获取方式同步到
  `<agent>/README.md` 第 4 节（只写变量名与获取途径，不写值）。
- 改动涉及的 README 章节同步更新；手册与实际资产不一致按缺陷处理。

## 4. 部署（`deploy.sh`）

```bash
./gd agent deploy --dry-run <agent>   # 只预览（rsync itemize-changes），不写文件
./gd agent deploy <agent>             # 部署指定 Agent
./gd agent deploy                     # 省略 Agent 名 = 部署 agents/ 下全部 Agent
./gd agent deploy <agent1> <agent2>   # 多 Agent
```

行为：

- 配置读取 `.groot-dev.yaml`；`GROOT_HOME` 不存在、找不到 `rsync`、目标没有
  `agents/<agent>/agent.md` 都报错退出；`agents/` 不存在或为空时给出明确提示（先
  `./gd agent new <agent>`）。
- 预检：所选 Agent 的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md` 里所有 `__VAR__` 必须已
  定义且非空；失败在写入前中止。
- 校验完再 rsync 到 `$GROOT_HOME/agents/<agent>/`（`--exclude '/README.md'` 只排除 Agent 根级
  README，`skills/*/README.md` 保留；同时排除 `.DS_Store`、`.gitkeep`），随后只渲染本次同步
  过去的 `agent.md`、`mcp/*.json`、`skills/*/SKILL.md`；其它文件原样复制。
- 增量覆盖，不删除目标目录多出来的文件，只在发现旧文件时打印提示；目标目录若已有旧
  `README.md` 需人工删除。
- 当多个 Agent 通过相对符号链接共用 MCP/Skill 文件时，被引用的 Agent 也需要一并部署（或运行
  `./gd agent deploy` 部署全部），否则宿主中会出现悬空链接，且 deploy 会跳过渲染悬空链接。
- 只处理 `agents/`，同名的 `plugins/<agent>` 不受影响。
- 不自动重启 Groot，只打印生效提示与健康检查命令；需要向用户确认后重启（Web 界面
  「设置 → 集群管理 → 重启」，或命令行向监督进程发 SIGTERM 后按原方式启动 `groot`，再用
  `$GROOT_URL/web/health` 确认恢复）。`skills/` 下一次请求即生效，无需重启。

## 5. 校验（`check.sh`）

- `./gd agent check` 校验 `agents/` 下所有直接含 `agent.md` 的 Agent；`./gd agent check <agent>`
  只校验指定 Agent，指定未知 Agent 报错退出。
- 覆盖：Agent 命名、`agent.md` frontmatter（description 非空、`agents` 为列表形式且不含
  自身/`groot`）、Skill 目录名/`name`（与目录一致且符合命名正则）/`description`、MCP JSON
  语法/顶层必须是对象/`name` 唯一/`isActive` 显式 `true`/`type`/stdio `command` 合规
  （`__VAR__` 占位符、`/bin` 或 `/usr/bin` 等标准系统命令或 PATH 命令名，不能写机器路径、`~`
  或相对路径）/远程 MCP 有 `baseUrl`、README 7 个核心章节、`agent.md`/`README.md`/
  `skills/*/SKILL.md` 不得残留 `TODO`、`@AGENT_NAME@`、`@SKILL_NAME@` 占位、占位符在
  `.groot-dev.yaml` 中已定义且非空、密钥特征（JWT、
  `sk-` 形态、长十六进制串）与机器绝对路径（用户主目录、卷挂载、系统 home 目录形式的路径）
  扫描。
- 需要 `jq`；每个问题输出 `[PASS] ...` / `[FAIL] ...`；无问题输出 `结果: 通过`，否则
  `结果: 失败` 并退出 1。

## 6. 冒烟（`smoke.sh`）

```bash
./gd agent smoke                              # 测默认 Agent groot
./gd agent smoke <agent>
GROOT_API_KEY=<key> GROOT_SESSION=<cookie> ./gd agent smoke <agent>
```

三层（凭证优先级：进程环境变量 > `.groot-dev.yaml` 的 `GROOT_URL`/`GROOT_API_KEY`/
`GROOT_SESSION`）：

1. 健康检查（免认证）：`GET /web/health`；任一 MCP 带 `error` 即失败。
2. API 层（`GROOT_API_KEY`）：`GET /models`、一次 `POST /chat/completions`（带 `agent_name`）。
3. Web 层（`GROOT_SESSION`，Web 登录 Cookie）：`GET /web/tools`、`GET /web/skills`
   （带 `X-Agent-Name: <agent>`）。

- 缺凭证的层打印「跳过」；最终输出 `结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）`，退出码 0；
  全部层都执行且通过才是 `结果: 通过`；任一层失败输出 `结果: 失败` 并退出 1。
- 依赖 `curl`、`jq`。Web 登录 Cookie 从浏览器 `/ui/` 登录后复制；环境变量优先，也可写在本机
  `.groot-dev.yaml`，不要写进仓库文件或 Agent 资产（`agent.md`、`skills/*/SKILL.md`、`mcp/*.json`）。

## 7. 删除 Agent（`remove-agent.sh`）

```bash
./gd agent remove <agent>          # 只打印将删除的路径与提醒
./gd agent remove <agent> --yes    # 删除工作区目录与 $GROOT_HOME/agents/<agent>
```

- 默认只打印将删路径（工作区 `agents/<agent>` 与 `$GROOT_HOME/agents/<agent>`），`--yes` 才
  执行；删除前确认目录含 `agent.md`；`groot` 与非法名拒绝；不触碰 `plugins/` 下的同名目录。
- 删除后提醒重启 Groot 才生效。

## 排错速查

| 现象 | 先查什么 |
|------|----------|
| 部署报 `未定义的配置变量: X` / `配置变量为空: X` | `.groot-dev.yaml` 是否漏填该变量（先 `./gd agent check` 可提前发现） |
| `/web/health` 的 MCP `tools_count: 0` 且带 `error` | 该 MCP 的 `command` 渲染路径是否可执行；`args`/`env` 引用的本地目录或外部组件是否就绪；`${ENV}` 变量是否注入 Groot 进程环境 |
| 部署后改动不生效 | `agent.md`/`mcp/` 是否忘了重启 Groot；`skills/` 无需重启 |
| 部署报未知目标 / 未发现 Agent | 目标目录缺少 `agents/<agent>/agent.md`；先 `./gd agent new <agent>` |
| `/chat/completions` 返回 401 | `GROOT_API_KEY` 是否有效；请求路径不要加 `/v1` |
| `/web/tools`、`/web/skills` 返回 401 | 这些接口只认 Web 登录 Cookie（`GROOT_SESSION`），不认 API Key |
| `/web/tools` 缺少某 MCP 工具 | `isActive` 是否显式 `true`；`name` 是否与文件名一致；是否重启 Groot |
| Skill 未按预期加载 | `skills/<name>/SKILL.md` 是否一级目录；frontmatter `name` 是否与目录一致；`description` 是否写清触发场景 |
| `check` 报 `疑似含密钥` | 手册或资产里删除真实值改用 `<your-xxx>` 占位；先脱敏再提交 |
| `check` 报 `含机器绝对路径` | 资产改用 `__VAR__` 占位符并在 `.groot-dev.yaml` 定义；手册只写变量名 |
| `check` 报 `README.md 缺少章节` / 含 `TODO` | 按 `agent-readme-spec.md` 补齐 7 节并删除模板占位 |
| `check` 报 `未知 Agent` | 指定了 `agents/<name>/agent.md` 不存在的名字 |

## 发布前检查清单

- [ ] `agent.md` 有非空 `description`，`agents` 不含自身/`groot`、为列表形式，不需要委派时显式
      写了 `agents: []`；正文未写委派内容（`call_agent`、`agent_name`/`task`、可委派名单、
      路由说明、「委派要求」）；Skill `name` 与目录一致、符合命名正则、`description` 写清触发
      场景。
- [ ] `mcp/*.json` 的 `isActive` 显式为 `true`；`type` 为 `stdio`/`sse`/`streamable_http`；
      `command` 用 `__VAR__` 占位符或标准系统命令（不写机器路径、`~`、相对路径）；远程 MCP 有
      `baseUrl`；同 Agent 内 `name` 唯一；`env` 不硬编码密钥；`args`/`env`/`headers` 的凭证用
      `${ENV}` 由 Groot 进程环境注入。
- [ ] 资产里每个 `__VAR__` 占位符都在 `.groot-dev.yaml` 有同名且非空的变量（变量名与清单由
      该 MCP 或资产自己决定，不要求特定的变量名）。
- [ ] 若 MCP 依赖预先存在的本地目录或外部组件，已在 `README.md`「部署步骤」写明创建/对齐方式，
      设计文档记录依赖来源、最小权限范围与失败表现。
- [ ] 改过 `mcp/`、`agent.md` 已提醒重启 Groot；`skills/` 改动无需重启。
- [ ] `./gd agent check` 通过；`README.md` 7 个核心章节齐全、与资产一致、无密钥与机器路径，
      并通过 `agent-readme-spec.md` 的自检清单。
- [ ] `./gd agent deploy` 成功并已提醒重启 Groot；`./gd agent smoke` 通过（跳过的层已明确说明）。
- [ ] 未提交 `.groot-dev.yaml` 与任何真实密钥（新增变量只需写在本机 `.groot-dev.yaml` 并在
      手册第 4 节说明变量名与获取途径）。
- [ ] 开发过程按 Superpowers 流程执行（设计 → 计划 → TDD → 验证 → 评审）。
