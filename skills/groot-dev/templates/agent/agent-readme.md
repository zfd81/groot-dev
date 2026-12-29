# @AGENT_NAME@ — <一句话定位> 使用手册

<!--
作者提示（交付前删除本注释、模板导航占位与全部说明文字）：
- 按 references/agent-readme-spec.md 写；下面 7 个核心章节标题与顺序保持不变，可按需增加额外小节。
- 变量表按本 Agent 资产实际出现的 __VAR__ 占位符补行，未引用的变量不要列；变量名用反引号裸写，不写值。
- 所有使用 $GROOT_URL / $GROOT_API_KEY / $GROOT_HOME 的命令块在工作区根执行，块内先 eval "$(./gd env)"。
- 示例命令与预期输出必须实际跑过；./gd agent smoke 部分通过的实际输出为：结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）。
- 无 MCP 的 Agent：/web/health 的 .checks.mcp_servers 只反映 Groot 与其它 MCP，不能证明本 Agent 已加载；验证以 smoke API 对话或 /web/agents 为准。
-->

把这份 Agent 从仓库部署到本机 Groot，读这一份文件就够了：要准备什么、要配哪些变量、怎么部署、怎么确认装好了。

## 1. 这是什么 / 什么时候用

一句话说明 `@AGENT_NAME@` 做什么、输出什么。

适合交给它的问题：

- 典型问题示例 1
- 典型问题示例 2

不属于它的范围：……（问这些它会如实说明做不到）。

## 2. 前置依赖

| 依赖 | 要求 | 获取方式 |
|------|------|----------|
| Groot | 本地实例可启动、`/web/health` 可访问；`/chat/completions` 路径不带 `/v1` | 已安装可用的 Groot（源码：<https://github.com/zfd81/groot.git>） |
| MCP 可执行文件 / 服务 | <本 Agent 的 `mcp/*.json` 需要什么可执行文件、参数或远端地址；无 MCP 写“无”> | <按对应 MCP 的文档/仓库安装；无则写“无”> |
| 外部账号 / 密钥 | <需要哪些外部账号或 Key；仅需 Groot API Key 时写明> | Groot Web 界面「设置 → API Keys」创建 Groot API Key；<其它按实际填写> |
| 模型 | 支持工具调用的对话模型（`agent.md` 未指定 `model` 时用平台默认） | Groot Web 界面配置 |
| Python 插件 | <是否需要 `/plugins/<name>`；无则写“无”> | 插件自己的 README |
| 网络 | 本机可访问 `$GROOT_URL` | <本地回环地址或实际网络要求> |

## 3. 包含的资产

| 类型 | 名称 | 说明 |
|------|------|------|
| Skill | <Skill 名称>（`skills/<name>/SKILL.md`） | <触发场景与产出；无 Skill 写“无”> |
| MCP | <配置文件名>（`mcp/<name>.json`） | <指向的可执行文件/参数或远程地址；无 MCP 写“无”> |

## 4. 配置

所有配置写在工作区根唯一的本机文件 `.groot-dev.yaml` 里（扁平 YAML，`KEY: value`，已 git 忽略，不要提交）。工作区未初始化时，在技能目录运行 `bash <技能目录>/scripts/init.sh --groot-home ~/.groot --url http://localhost:8080 --api-key ""`，生成 `.groot-dev.yaml` 与 `./gd`；在工作区根执行 `eval "$(./gd env)"` 后变量在当前 shell 可用。

| 变量 | 含义 | 怎么获取 | 必填 |
|------|------|----------|------|
| `GROOT_HOME` | 本机 Groot 工作目录 | 你的 Groot 实例 home，如 `~/.groot` | 是 |
| `GROOT_URL` | 本机 Groot 访问地址 | 如 `http://localhost:8080` | 是 |
| `GROOT_API_KEY` | 调 `/chat/completions`、`/models` 的 Key | Groot Web 界面「设置 → API Keys」创建 | 是 |
| `GROOT_SESSION` | 浏览器 `/ui/` 登录后的 Web 会话 Cookie，供 `./gd agent smoke` Web 层核对 `/web/tools`、`/web/skills` | 登录后从浏览器复制；环境变量 `GROOT_SESSION=<cookie>` 优先，也可写本机 `.groot-dev.yaml`；不要写进仓库文件或 Agent 资产 | 否（不设则 Web 层跳过） |

<!-- 若资产里有 __VAR__ 或 __ENV__ 占位符/环境变量，按实际变量名在上表补行（只写变量名与获取途径，不写值）；未引用的变量不要列；交付前删除本注释。 -->

> **凭证只填本机 `.groot-dev.yaml`，不要写进仓库任何文件、日志或对话记录。** 本文档只出现变量名与 `<your-groot-api-key>` 等占位符。

## 5. 部署步骤

在工作区根目录执行，按顺序：

```bash
# 1) 准备本机配置 .groot-dev.yaml（首次使用先初始化工作区）：
#    在技能目录运行 bash <技能目录>/scripts/init.sh --groot-home ~/.groot --url http://localhost:8080 --api-key ""
#    .groot-dev.yaml 含 GROOT_HOME / GROOT_URL / GROOT_API_KEY 三项（API Key 在 Groot Web 界面「设置 → API Keys」创建）
#    按第 4 节补齐本 Agent 资产实际用到的 __VAR__ 变量；该文件已 git 忽略，不要把真实值写进仓库、日志或手册
eval "$(./gd env)"                  # 载入 GROOT_HOME / GROOT_URL / GROOT_API_KEY 到当前 shell

# 2) 静态校验（无凭证，先拦住格式/占位符/手册问题）
./gd agent check @AGENT_NAME@

# 3) 部署预演：确认占位符都能渲染、同步清单符合预期
./gd agent deploy --dry-run @AGENT_NAME@

# 4) 正式部署
./gd agent deploy @AGENT_NAME@
```

每一步的预期结果：

- 第 2 步输出 `[PASS]` 行与 `结果: 通过`，无 `[FAIL]`。
- 第 3 步不写文件；输出 `[dry-run] 将部署 Agent` 与 rsync 预览清单，`README.md` 不在清单里。
- 第 4 步输出 `已部署 Agent: @AGENT_NAME@`，并打印生效方式提示。
- 部署目标只有 `agent.md`、`mcp/`、`skills/` 等资产；本手册 `agents/@AGENT_NAME@/README.md` 是仓库侧文档，不随部署发布。

### 重启 Groot（部署后必须执行）

`agent.md` 与 `mcp/` 只在 Groot 启动时读取，部署后需要重启；`skills/` 下一次请求即生效，无需重启。本技能的脚本不会自动重启 Groot。重启前先确认没有正在进行的会话，任选一种方式：

```bash
eval "$(./gd env)"
# 方式 A（推荐）：打开 $GROOT_URL/ui/ 登录 Web 界面 → 设置 → 集群管理 → 重启
# 方式 B：命令行重启本机监督模式实例（端口 8080 按实际调整）
groot -p 8080 status                    # 查看状态与工作进程 PID
ps -o ppid= -p <工作进程 PID>           # 输出即监督进程 PID（工作进程的父进程）
kill -TERM <监督进程 PID>               # 等待旧进程退出
groot                                   # 按平时的启动方式重新启动（受监督模式会自动拉起工作进程）
until curl -s "$GROOT_URL/web/health" | jq -e '.status == "healthy"' >/dev/null; do sleep 1; done
curl -s "$GROOT_URL/web/health" | jq '.status'
```

部署后若需重新确认：`eval "$(./gd env)"` 后查看 `$GROOT_URL/web/health`，再按第 6 节做冒烟与真实对话。

## 6. 验证

在工作区根执行；使用 `$GROOT_URL` / `$GROOT_API_KEY` 前先在当前 shell 执行 `eval "$(./gd env)"` 载入变量。

**① 静态校验（无凭证）**

```bash
./gd agent check @AGENT_NAME@
```

成功：`[PASS]` 行与 `结果: 通过`。

**② 健康检查（免认证）**

```bash
eval "$(./gd env)"
curl -s "$GROOT_URL/web/health" | jq '.checks.mcp_servers'
```

成功：<相关 MCP 条目没有 error 字段，tools_count 与预期一致>。

<!-- 无 MCP 的 Agent 保留这段：本 Agent 无 MCP，`.checks.mcp_servers` 只反映当前 Groot 已启用的 MCP，不能证明本 Agent 已加载；本 Agent 的加载与对话验证以第 ③/④ 步为准（带 Web Cookie 时也可看 `/web/agents`）。有 MCP 的 Agent 删除本注释。 -->

**③ 冒烟（API 层需要 `GROOT_API_KEY`，Web 层需要 `GROOT_SESSION`）**

```bash
./gd agent smoke @AGENT_NAME@
```

- 健康层免认证；API 层调用 `GET /models` 与 `POST /chat/completions`（`agent_name=@AGENT_NAME@`）；Web 层用 `GROOT_SESSION` 核对 `GET /web/tools`、`GET /web/skills`（`X-Agent-Name: @AGENT_NAME@`）。
- 缺凭证时对应层打印「跳过」，实际输出 `结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）` 并退出 0；跳过不等于通过，补上凭证再跑，全部层执行且通过才是 `结果: 通过`，任一层失败输出 `结果: 失败` 并退出 1。
- 设置 Web 层凭证：从浏览器 `/ui/` 登录后复制 Web 会话 Cookie，用环境变量 `GROOT_SESSION=<cookie>` 或写入本机 `.groot-dev.yaml`（不要写进仓库文件或 Agent 资产）后重跑。

**④ 一次真实对话（请求路径不带 `/v1`）**

```bash
eval "$(./gd env)"
curl -sS -X POST "$GROOT_URL/chat/completions" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"user":"manual-verify","agent_name":"@AGENT_NAME@","messages":[{"role":"user","content":"……"}]}'
```

成功：HTTP 200，`choices[0].message.content` 满足第 1 节描述的输出要求；响应还带 `session_id` 与 `id` 字段。<已实测时附一段脱敏后的真实回复样例，注明模型生成内容可能措辞不同，但必须满足哪些结构要求（如要点数、标记）。>

## 7. 生效方式与常见故障

| 改动 | 生效方式 |
|------|----------|
| `agent.md`（含 `description`、`agents`） | 部署后重启 Groot 才生效 |
| `mcp/*.json` | 部署后重启 Groot 才生效 |
| `skills/*/SKILL.md` 及辅助文件 | 部署后下一次请求即生效，无需重启（Groot 每次请求实时扫描） |
| `README.md` | 仅仓库文档，不部署，不影响运行 |

常见故障：

| 现象 | 原因 | 处理 |
|------|------|------|
| 部署报 `未定义的配置变量:` 或 `配置变量为空:` | `.groot-dev.yaml` 没填同名变量或值为空 | 按第 4 节补齐后重新 `./gd agent deploy @AGENT_NAME@` |
| `/web/health` 的 MCP `tools_count: 0` 且带 `error` | MCP 的 `command` 渲染路径不可执行，或该 MCP 依赖的配置变量/共享目录/外部组件缺失（无 MCP 的 Agent 此问题只与 Groot 其它 MCP 有关） | 按 MCP 报错修正路径或补齐变量/环境后重启 Groot |
| 调用 `/chat/completions` 返回 401 | `GROOT_API_KEY` 缺失或无效 | 在 Groot Web 界面重新创建 Key，更新 `.groot-dev.yaml` 的 `GROOT_API_KEY`，确认请求头 `Authorization: Bearer <your-groot-api-key>` 且路径不带 `/v1` |
| 回答没有按 Skill 步骤 | Skill 未加载或未部署 | 确认已执行 `./gd agent deploy @AGENT_NAME@`，`skills/<name>/SKILL.md` 的 `name` 与目录一致、`description` 写清触发场景；带 Web Cookie 时用 `/web/skills` 核对清单 |
| 改了 `agent.md` 但行为没变 | `agent.md` 只在启动时读取，未重启 Groot | 重启 Groot 后再试；`skills/` 改动下一次请求即生效 |
| `./gd agent check` 报 `未知 Agent` | `agents/@AGENT_NAME@/agent.md` 不存在 | 先 `./gd agent new @AGENT_NAME@` 建骨架 |
