# Agent 使用手册（`agents/<agent>/README.md`）规范

**每次改动 Agent（接口、行为、Skills、MCP、配置变量、部署步骤、限制）后，都要同步更新
`agents/<agent>/README.md`；手册与实际资产不一致按缺陷处理。** 读者既可能是一个人，也可能是
AI：只读这一份 README 与 Agent 目录，就能完成准备依赖、填配置、部署、重启、验证与排错，不需要
先读技能文档或设计文档。

`README.md` 是**仓库侧文档，不随部署发布**：`./gd agent deploy` 同步时排除 Agent 根级
`README.md`，`$GROOT_HOME/agents/<agent>/` 中只有 `agent.md`、`mcp/`、`skills/`。

## 章节骨架

推荐使用下列 7 节骨架（`./gd agent new <agent>` 生成的模板即此结构）；`./gd agent check` 要求
这 7 个核心主题都以标题形式出现，顺序一致更易读，但**允许在上述骨架之外增加额外小节**（如单独
的「安装外部工具」「排错」「运维」「安全」），也接受同义标题（如 `5. 部署`、`8. 排错`）：

```markdown
# <agent> — <一句话定位> 使用手册

## 1. 这是什么 / 什么时候用
## 2. 前置依赖
## 3. 包含的资产
## 4. 配置
## 5. 部署步骤
## 6. 验证
## 7. 生效方式与常见故障
```

## 每节必须回答的问题

- **1. 这是什么 / 什么时候用**：一句话说明做什么、输出什么；3–5 条典型问题示例；明确写出不属于
  它的范围（问这些会如实说做不到）。
- **2. 前置依赖**：表格列出 Groot、自定义 MCP 的可执行文件/服务（自定义 MCP 写自己的可执行
  文件或参数；远程 MCP 写服务地址与访问方式）、外部账号/密钥（去哪申请）、模型（`agent.md` 未
  指定 `model` 时说明用平台默认）、是否需要 Python 插件、网络可达性。Groot 来源链接统一写
  `https://github.com/zfd81/groot.git`（或同时标注镜像），不要只写未声明的镜像。
- **3. 包含的资产**：表格列出本 Agent 的 Skills（名称 + 触发场景）、MCP（配置文件名、指向的
  可执行文件/参数或远程地址）；没有 MCP 时写「无」并保留说明。
- **4. 配置**：需要写进 `.groot-dev.yaml` 的变量表（变量名 / 含义 / 怎么获取 / 是否必填），以及
  需要注入 Groot 进程环境的变量（`${ENV}`）。**变量表按本 Agent 资产里实际出现的 `__VAR__`
  占位符逐行推导**（占位符名 = 变量名），没有固定清单；未引用的变量不要列。变量表**必须包含**
  三项基础变量 `GROOT_HOME`、`GROOT_URL`、`GROOT_API_KEY`（含义、来源；`GROOT_API_KEY` 在 Groot
  Web 界面「设置 → API Keys」创建），并列出可选项 `GROOT_SESSION`（含义：浏览器 `/ui/` 登录后的
  Web 会话 Cookie，供 `./gd agent smoke` Web 层核对 `/web/tools`、`/web/skills`；获取：登录后从
  浏览器复制；环境变量 `GROOT_SESSION=<cookie>` 优先，也可写本机 `.groot-dev.yaml`；不要写进
  仓库文件或 Agent 资产；必填写「否（不设则 Web 层跳过）」）。说明 `.groot-dev.yaml` 是工作区根
  唯一本机文件（扁平 YAML，`KEY: value`，已 git 忽略，不要提交，由 `init.sh` 生成；未初始化时给
  出初始化命令）。**只写变量名与获取途径，不写值**；示例用 `<your-groot-api-key>` 这类占位符；
  提示「凭证只填本机 `.groot-dev.yaml`，不要写进仓库文件、日志或对话记录」。变量名用反引号裸写
  （如 `MY_MCP_BIN`），不要用 `__UPPER__` 占位符语法。
- **5. 部署步骤**：写成可直接照做的完整部署运行手册，而不只是几条命令——按顺序覆盖：
  1. 准备本机 `.groot-dev.yaml`：说明三项基础变量与 API Key 来源；没有时可先运行
     `bash <技能目录>/scripts/init.sh --groot-home ~/.groot --url http://localhost:8080 --api-key ""`
     初始化工作区（生成 `.groot-dev.yaml` 与 `./gd`），或参考技能目录
     `templates/config.example.yaml` 手工创建 `.groot-dev.yaml` 并按第 4 节补变量，不写真实值；
     说明在工作区根先 `eval "$(./gd env)"` 载入 `GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY`，并把
     该行放进命令块；
  2. `./gd agent check <agent>` 静态校验；
  3. `./gd agent deploy --dry-run <agent>` 预览；
  4. `./gd agent deploy <agent>` 正式部署；
  5. 重启 Groot（说明为什么必须重启、先确认无活跃会话；给出两种**可执行**方式：Web 界面
     「设置 → 集群管理 → 重启」；命令行给出可复制命令——查看状态/监督进程 PID（如
     `groot -p 8080 status` 取工作进程 PID，`ps -o ppid= -p <工作进程 PID>` 取监督进程 PID）、
     终止监督进程并等待旧进程退出、按
     原来的启动方式重新启动 `groot`（受监督模式会自动拉起工作进程）、用
     `$GROOT_URL/web/health` 等待并确认健康恢复（先 `eval "$(./gd env)"`）；不得只写“终止监督
     进程再启动”而省略命令）；
  6. 说明每一步的预期输出、手册不随部署发布、技能脚本不自动重启 Groot。
- **6. 验证**：开头说明在工作区根执行，使用 `$GROOT_URL` / `$GROOT_API_KEY` 前先执行
  `eval "$(./gd env)"`（命令块内包含该行）。按顺序给出：
  - 静态校验：`./gd agent check <agent>` 与预期输出；
  - 健康检查：`eval "$(./gd env)"` 后 `curl -s "$GROOT_URL/web/health" | jq '.checks.mcp_servers'`
    与成功长什么样；**无 MCP 的 Agent 必须说明**：`.checks.mcp_servers` 只反映 Groot 与其它的
    MCP，不能证明本 Agent 已加载，加载与对话验证以 `./gd agent smoke <agent>` 的 API 层真实对话
    （或带 Web Cookie 的 `/web/agents`）为准；
  - 冒烟：`./gd agent smoke <agent>`；说明三层（健康 / API 需要 `GROOT_API_KEY` / Web 需要
    `GROOT_SESSION`）；缺凭证时对应层打印「跳过」，脚本实际输出为
    `结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）` 并退出 0（跳过不等于通过）；
    全部层执行且通过才是 `结果: 通过`，任一层失败输出 `结果: 失败` 并退出 1；说明如何设置
    `GROOT_SESSION`（环境变量 `GROOT_SESSION=<cookie>` 或本机 `.groot-dev.yaml`，不要写进仓库/
    资产）后再跑 Web 层；
  - 一次真实 `/chat/completions` 请求样例（命令块先 `eval "$(./gd env)"`，路径不带 `/v1`）与预期
    输出：说明 `choices[0].message.content` 的结构/内容要求；已实测时附脱敏后的真实回复样例，
    并注明模型生成内容可能措辞不同但必须满足哪些结构要求（如要点数、标记）。
- **7. 生效方式与常见故障**：表格写明 `agent.md`/`mcp/` 改动需重启 Groot、`skills/` 下一次请求
  即生效、`README.md` 仅仓库文档不部署；常见故障表「现象 / 原因 / 处理」，至少覆盖：部署报
  `未定义的配置变量:` 或 `配置变量为空:`、`/web/health` 的 MCP `tools_count: 0` 且带 `error`
  （`command` 渲染路径不可执行，或 MCP 依赖的资产/环境变量缺失；无 MCP 的 Agent 注明该项仅与
  Groot 其它 MCP 有关）、调用返回 401、Skill 未按预期生效、改了 `agent.md` 但行为未变（未重启）。

## 写作规则

- **事实来自资产**：字段名、变量名、命令、章节与实际 `agent.md`、`skills/`、`mcp/`、脚本行为
  逐项一致；不写资产里不存在的东西。
- **示例必须验证**：命令与预期结果实际跑过再写入；**预期输出与脚本实际输出逐字一致**（例如
  `./gd agent smoke` 部分通过为 `结果: 部分通过（跳过 N 层：<层名列表>；跳过不等于通过）`）；
  无凭证无法验证时明确标注未执行，不能写成通过。
- **命令可复制**：所有使用 `$GROOT_URL` / `$GROOT_API_KEY` / `$GROOT_HOME` 的命令块都必须写明在
  工作区根执行，并先 `eval "$(./gd env)"`（或在块内包含该行）；明确每条命令的工作目录；在干净
  shell 中按 README 顺序能直接执行成功。
- **自包含**：不要求读者先读技能文档或设计文档；工作区初始化命令、`.groot-dev.yaml` 三项基础
  变量与 `GROOT_API_KEY` 来源、`GROOT_SESSION` 可选变量、环境变量加载方式都要在 README 内写清。
- **不写密钥与机器路径**：不出现真实 API Key、令牌、数据库口令或值片段；不出现用户主目录或
  卷挂载下的机器绝对路径，路径用 `.groot-dev.yaml` 变量名、`$GROOT_URL`、`$GROOT_HOME` 或
  `~/.groot` 这类通用位置表达；示例值一律 `<your-xxx>` 占位。贴报错示例前先脱敏。
- **变量名用反引号裸写**（如 `GROOT_URL`、`MY_MCP_BIN`），不要用 `__UPPER__` 占位符语法，避免
  与部署占位符混淆。
- **模板提示不得残留**：模板中的 `<!-- ... -->` 注释、`TODO` 行与写作提示是给作者的，交付前
  删除所有 HTML 注释、占位符与写作说明；成品不得残留作者指令（如“未引用的变量不要列”）。
- **面向人和 AI**：优先速查块、字段表、命令片段；不写「见上文」跨节引用；不写 Agent 内部提示词
  设计取舍（那是设计文档的职责）。
- 中文撰写；字段名、命令、代码保留原文。

## 自检清单

- [ ] 7 个核心主题标题齐全、顺序一致；如增加了额外小节，其内容不与资产矛盾。
- [ ] 资产清单与 `skills/`、`mcp/` 实际文件一致。
- [ ] 变量表与 `.groot-dev.yaml` 实际用到的变量一致，包含 `GROOT_HOME`/`GROOT_URL`/
      `GROOT_API_KEY` 三项与可选 `GROOT_SESSION`；只写变量名与获取途径，无真实值。
- [ ] 环境准备完整：写明 `eval "$(./gd env)"`、`.groot-dev.yaml` 三项字段与 API Key 来源、
      未初始化时的 `init.sh` 初始化命令。
- [ ] 第 5 节命令行重启给出可复制命令（查看 PID / 终止监督进程 / 重新启动 / 等待
      `/web/health` 恢复），不是一句话带过。
- [ ] 在一个干净 shell 中按 README 顺序（含 `eval "$(./gd env)"`）执行部署、验证命令能跑通，
      不出现空 `$GROOT_URL` / `$GROOT_API_KEY` 等缺变量错误。
- [ ] 第 6 节说明 smoke 部分通过的实际输出格式与 `GROOT_SESSION` 设置方式；无 MCP 时明确
      `/web/health` 的 `.checks.mcp_servers` 不能证明本 Agent 已加载，并给出正确验证方式。
- [ ] 部署、验证命令的预期输出与脚本实际输出一致（含 `结果: 部分通过（跳过 N 层：<层名列表>；
      跳过不等于通过）`）。
- [ ] 生效方式与故障表覆盖本 Agent 实际涉及的组件与错误（含 401、Skill 未生效、agent.md 改动
      未重启、未定义配置变量）。
- [ ] 成品中无 HTML 注释、模板占位（如 `<Skill 名称>`、`<一句话定位>`）、`TODO` 或作者写作提示
      残留；只保留 `<your-groot-api-key>`、`<技能目录>`、Cookie 等运行期示例占位。
- [ ] 全文无真实密钥、无机器绝对路径、无值片段。
