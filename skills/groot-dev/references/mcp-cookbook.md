# MCP 配置手册

MCP 是 Groot 的通用能力：任意 `stdio` / `sse` / `streamable_http` 类型的 MCP 都可以配置给
Agent。自定义 MCP 只需提供自己的可执行文件或远端服务与参数，不需要额外的全局目录或工具。

## 流程总览

1. 确定给哪个 Agent 用（`agents/<agent>/mcp/<mcp-name>.json`）。
2. 写 JSON，机器相关/随本机变化的值只写 `__VAR__` 占位符；**变量名由你的 MCP 配置自己决定**
   （该 MCP 需要什么参数就起什么占位符名，没有预设清单）。
3. 每个用到的占位符都在 `.groot-dev.yaml` 加同名 `KEY: VALUE`（新变量不需要改脚本）。
4. `./gd agent deploy <agent>`。
5. 重启 Groot（MCP 配置不热加载）。
6. 用 `./gd agent smoke <agent>` 与 `/web/tools` 核对工具清单。

## 谁来判定哪些值要写成变量（AI 负责）

用户通常只提供 MCP 的位置（可执行文件、包/仓库、远端地址）和使用文档，**不会逐项指出哪个
参数要配置、哪个要保密**。读文档、`--help`、示例配置或源码后，由你自行判定并在设计文档/手册
中说明：

| 值的性质 | 处理方式 |
|----------|----------|
| 本机可执行文件/目录/配置文件路径、随机器变化的地址或端口 | 写成 `__VAR__` 占位符，并在 `.groot-dev.yaml` 加同名 `KEY: VALUE` |
| API Key、token、密码等凭证 | 资产中只能写占位符：`command` 用 `__VAR__`（经 `.groot-dev.yaml` 渲染）；`args`/`env`/`headers` 可用 `__VAR__` 或 `${ENV}`（由 Groot 进程环境注入）。**绝不写真实值** |
| 协议常量、子命令名、固定 flag、固定超时、非敏感的固定参数 | 直接写在 `mcp/*.json`，不必抽成变量 |

- 判定完把需要在 `.groot-dev.yaml` 填的变量名、含义、获取方式告诉用户（只写变量名与获取途径，
  不写值），并同步到 `agents/<agent>/README.md` 第 4 节；手册只列本 Agent 资产实际引用的占位符。
- 不要问用户“哪些字段是保密的”；这是技能/AI 的职责。表里拿不准时按“随本机变化/需要保密”
  处理成变量。
- `./gd agent check` 会辅助拦截机器路径与常见密钥特征；遗漏的变量仍会由部署预检兜底。

## 文件位置与公共字段

```text
agents/<agent>/mcp/<mcp-name>.json    # 一个 MCP 一个文件
```

```json
{
  "name": "unique-name",
  "type": "stdio",
  "description": "展示用描述",
  "isActive": true,
  "tools": [{"name": "tool-a"}],
  "error_policy": "report"
}
```

- `isActive` **必须显式写 `true`**；省略即禁用。
- `type` 只支持 `stdio`、`sse`、`streamable_http`。
- 同一 Agent 内 `name` 唯一，建议文件名与 `name` 一致。
- `tools` 省略或 `[]` = 放行该 MCP 报告的全部工具；写了只放行列出的名字（精确、区分大小写）。
- `error_policy`：`report`（默认）失败返回 `error: true` 的工具结果，本轮继续；`abort` 失败
  终止整轮。可选 `timeout_seconds`、`max_consecutive_failures`。
- 多个 Agent 复用同一 MCP 配置时使用相对符号链接，不复制多份。
- 新 MCP 涉及新的外部依赖、凭证或权限时，先在设计文档说明来源、最小权限范围与失败表现；
  若 MCP 依赖预先存在的本地目录或外部组件，在 `<agent>/README.md`「部署步骤」写明创建/对齐
  方式。

## 通用 MCP 模板（任意实现）

模板位于技能目录 `templates/agent/mcp-generic.json`。复制到 `agents/<agent>/mcp/<name>.json`：

```json
{
  "name": "my-mcp",
  "type": "stdio",
  "description": "自定义 MCP 服务器",
  "isActive": true,
  "error_policy": "report",
  "command": "__MCP_COMMAND__",
  "args": []
}
```

- 把 `name` 改成你的 MCP 名，把 `__MCP_COMMAND__` 改成自己的变量名（如 `__MY_MCP_BIN__`），
  在 `.groot-dev.yaml` 里写 `MY_MCP_BIN: "/absolute/path/to/your-mcp"`；`args` 按该 MCP 参数
  填写。
- `stdio` 的 `command`：机器相关可执行文件必须用 `__UPPER_SNAKE__` 占位符（仓库里不能写机器
  路径）；标准系统命令可直接写绝对路径（如 `/bin/sh`，实际参数放 `args` 并用占位符，如
  `"args": ["-c", "exec \"__MY_MCP_BIN__\" --serve"]`）；也可写 PATH 中的命令名。不能写 `~`
  或相对路径。`args`、`env`、`headers` 的值支持 `${VAR}` 运行期环境变量展开。
- 自定义 MCP 只需要自己的可执行文件与参数，不需要额外建立全局定义目录。

## 远程 MCP（sse / streamable_http）

模板位于 `templates/agent/mcp-remote.json`：

```json
{
  "name": "remote-tools",
  "type": "streamable_http",
  "description": "远程 MCP 服务",
  "isActive": true,
  "error_policy": "report",
  "baseUrl": "__REMOTE_MCP_URL__",
  "headers": {
    "Authorization": "Bearer ${REMOTE_MCP_TOKEN}"
  }
}
```

- 远程类型用 `baseUrl`（不是 `url`），必填；Groot 不对 `baseUrl` 做环境变量展开，随机器或环境
  变化时用 `__VAR__` 占位符（在 `.groot-dev.yaml` 定义同名变量）。
- `headers` 的值支持 `${VAR}`，令牌由 Groot 进程环境提供，**不写进仓库**。
- 不要覆盖 `Content-Type`、`Mcp-Session-Id`、`Mcp-Protocol-Version` 等传输层必需头。
- `./gd agent check` 会校验远程 MCP 的 `baseUrl` 非空。

## 占位符与变量

| 写法 | 谁替换 | 用途 |
|------|--------|------|
| `__MY_MCP_BIN__` 等 `__UPPER_SNAKE__` | `./gd agent deploy`（部署时） | 机器路径与凭证注入；变量在 `.groot-dev.yaml` 同名键 |
| `${ENV}`（如 `${REMOTE_MCP_TOKEN}`） | Groot 运行期展开 | 只用于 `args`、`env`、`headers` 的值 |

新增路径变量示例：

```yaml
# .groot-dev.yaml
MY_MCP_BIN: "/absolute/path/to/your-mcp"
```

```json
"command": "__MY_MCP_BIN__",
"args": ["--config", "__MY_MCP_CONFIG__"]
```

不需要改脚本：部署渲染是通用的，只处理 `__UPPER_SNAKE__`，不改写 `${VAR}`。变量未定义或为空
时部署在预检阶段中止。Groot 对 stdio 的 `command` 不做环境变量展开：机器相关可执行文件必须用
`__VAR__` 占位符渲染，标准系统命令（如 `/bin/sh`）可直接写绝对路径。

## 验证清单

- [ ] `./gd agent check <agent>` 通过（JSON 合法、顶层为对象、`isActive` 为 `true`、stdio
      `command` 合规、远程 MCP 有 `baseUrl`）。
- [ ] `./gd agent deploy <agent>` 预检通过；目标目录里的占位符已全部渲染。
- [ ] 重启 Groot 后 `/web/health` 中该 MCP 无 `error` 且 `tools_count` 符合预期。
- [ ] `/web/tools`（Cookie + `X-Agent-Name`）能看到预期工具。
- [ ] `./gd agent smoke <agent>` 通过；有 Key 时做一次真实对话确认工具被正确调用。
