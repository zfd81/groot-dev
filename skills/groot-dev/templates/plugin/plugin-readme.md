# <插件名>

<!--
作者提示（交付前删除本注释、模板导航占位与全部说明文字）：
- 按 references/plugin-readme-spec.md 写；不适用的小节（流式协议、模型/资源）整节删除（含标题），不要保留空标题。
- 宿主通用错误（401/403/404/405/503）按 references/plugin-contract.md 的「宿主与 SDK 错误信封基准」填写，不得凭常见命名猜；业务错误按实际 APIError 填写。
- 所有使用 $GROOT_URL / $GROOT_API_KEY / $GROOT_HOME 的命令块在工作区根执行，块内先 eval "$(./gd env)"。
- 示例命令、成功/失败输出与错误表每行都要用 ./gd plugin dev、真实 Groot 或源码核对后写入。
-->

一句话用途（做什么、返回什么）。

- 适用：<适用场景>
- 不适用：<不适用场景>

## 速查

- 访问路径：`/plugins/<插件名>`（完整地址 `$GROOT_URL/plugins/<插件名>`）
- HTTP 方法：`POST`
- 请求类型：`Content-Type: application/json`
- 鉴权：`Authorization: Bearer $GROOT_API_KEY`
- 权限点：`chat`
- 是否流式：否
- 环境变量：在工作区根先执行 `eval "$(./gd env)"`，载入 `.groot-dev.yaml` 的 `GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY`（API Key 在 Groot Web 界面「设置 → API Keys」创建）

```bash
eval "$(./gd env)"
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

成功响应形状：

```json
{"result": "..."}
```

## 认证与权限

<API Key 传法与来源（Groot Web 界面「设置 → API Keys」创建；示例用 <your-groot-api-key> 占位）、所需权限点、plugin.yaml 配置片段、重启后生效；是否使用调用方身份：需要时说明从 groot_identity 读哪些字段，不需要时明确写出>

```yaml
# $GROOT_HOME/plugins/plugin.yaml
permission:
  <插件名>: chat
```

改 `plugin.yaml` 后需重启 Groot 生效。

## 入参

| 字段 | 位置 | 类型 | 必填 | 默认值 | 说明 |
|---|---|---|---|---|---|
| ... | ... | ... | ... | ... | ... |

最小请求（在工作区根执行，先载入工作区变量）：

```bash
eval "$(./gd env)"
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

完整请求：

```bash
eval "$(./gd env)"
# ...
```

## 出参

成功状态码：`200`。

| 字段 | 类型 | 说明 |
|---|---|---|
| ... | ... | ... |

响应示例（真实响应，注明来源）：

```json
{...}
```

响应头与 Cookie：<...>

## 错误

错误统一使用 OpenAI 风格错误信封：

```json
{"error": {"message": "...", "type": "...", "param": "...", "code": "..."}}
```

宿主与 SDK 通用错误的 `type` / `code` 以 `references/plugin-contract.md` 的基准表为准（不要凭常见命名猜）；下表保留实际存在的行，并按真实响应或 Groot 源码核对每行后补全说明：

| 状态码 | error.type / code | 触发条件 | 说明 |
|---|---|---|---|
| 400 | `invalid_request_error` / `invalid_request` | 参数校验失败或插件 `APIError` | `param` 标出出错字段（如有）；业务错误可自定义 `code` |
| 401 | `authentication_error` / `invalid_api_key` | 宿主：API Key 缺失或无效 | 检查 `GROOT_API_KEY` 与 `Authorization: Bearer` 头 |
| 403 | `permission_error` / `insufficient_permissions` | 宿主：权限点不足 | 检查 `plugin.yaml` 的 `permission.<插件名>` 并重启 Groot |
| 404 | `invalid_request_error` / `invalid_request` | 宿主：路径不存在或插件未注册（含子路径） | 只注册精确路径 `/plugins/<插件名>` |
| 405 | `invalid_request_error` / `invalid_request` | 宿主：方法不允许 | 核对 `METHODS` 与请求方法 |
| 503 | `api_error` / `plugin_unavailable` | SDK/宿主：插件未就绪或启动失败 | 看 `/web/health` 的 `checks.plugins` 与插件日志 |

错误信封示例：

```json
{...}
```

## 流式协议（如适用）

<!-- 不适用时整节删除（含标题） -->
<媒体类型（SSE/NDJSON）、事件名、每个事件的 data 结构、结束事件、curl -N 示例、客户端断开后的行为>

## 安装与部署

### 前置条件

- 本机已安装 `groot`（`groot --version` 可用）并已执行 `groot plugins init`，共享 `$GROOT_HOME/plugins/.venv` 与基础依赖就绪。
- 已初始化 Groot 开发工作区：工作区根有 `.groot-dev.yaml` 与 `./gd`。未初始化时在技能目录运行 `bash <技能目录>/scripts/init.sh --groot-home ~/.groot --url http://localhost:8080 --api-key ""` 生成。`.groot-dev.yaml`（扁平 YAML，`KEY: value`，值里不要有 `#`）包含 `GROOT_HOME`（本机 Groot 工作目录，如 `~/.groot`）、`GROOT_URL`（本机 Groot 地址，如 `http://localhost:8080`）、`GROOT_API_KEY`（Groot Web 界面「设置 → API Keys」创建；调用业务接口需要）。在工作区根执行 `eval "$(./gd env)"` 后这三个变量才在 shell 中可用。
- 插件名逐字一致：工作区目录 `plugins/<插件名>/`、宿主目录 `$GROOT_HOME/plugins/<插件名>/`、URL 段 `<插件名>`、`plugin.yaml` 权限键 `<插件名>`。
- 插件已用 `./gd plugin new <插件名>` 创建（或目录已就位）。
- `README.md` 与 `config.example.*` 不随发布复制，只在工作区保留。

### 安装业务依赖

```bash
"$GROOT_HOME/plugins/.venv/bin/python" -m pip install -r plugins/<插件名>/requirements.txt
```

<列出实际业务依赖；共享环境已含 fastapi/uvicorn/python-multipart；装完可用 ./gd plugin sync-venv 刷新测试副本；无业务依赖时写明>

### 配置

<配置文件（plugins/<插件名>/config.yaml 或 config.json）与模板位置、字段含义与默认值、环境变量优先级、git 忽略范围、非法配置行为、是否随发布复制>

### 模型/资源

<!-- 不适用时整节删除（含标题） -->
<下载地址、revision、校验值、存放目录 plugins/<插件名>/models/、是否随发布复制、用 __file__ 定位>

### 发布与重启

```bash
eval "$(./gd env)"
./gd plugin publish <插件名>
```

- 目标：`$GROOT_HOME/plugins/<插件名>/`（真实复制；排除 `README.md`、`config.example.*`、`__pycache__`、`.venv` 等）。
- <说明 config.yaml/config.json、models 等是否随发布复制；宿主是独立副本，直接改宿主会被下次发布覆盖；工作区是唯一源码>
- 插件不热加载：发布后必须重启 Groot（Web 界面「设置 → 集群管理 → 重启」，或命令行终止监督进程后按原方式启动 `groot`）；先确认无活跃会话。技能脚本不会自动重启 Groot。

### 部署后自检

```bash
eval "$(./gd env)"
curl -sS "$GROOT_URL/web/health" | jq '.checks.plugins'
groot tail -n 100 -k <插件名>   # 持续跟随输出，看完 Ctrl+C；脚本中可用 timeout
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

预期：<`checks.plugins` 中 <插件名> 状态为 running；日志出现…；调用返回 {...}>

### 权限与超时

<`plugin.yaml` 权限点片段、`startup_timeout`/`request_timeout`/`stop_timeout` 缺省 180s/120s/30s、建议值与理由；改后重启 Groot>

## 本地调试

```bash
./gd plugin dev <插件名>
```

<前台运行，Ctrl+C 结束；端口来源（stderr 一行或 stdout `GROOT_PLUGIN_READY`）；调试路径是 `/<插件名>`（不是 `/plugins/<插件名>`）；dev 模式不校验 API Key 与权限点、不经过 Groot 代理，不能替代真实联调>

## 限制与注意事项

<请求体上限 200 MiB、格式/大小/时长限制、并发与内存/GPU、幂等性、数据落盘、已知限制>

## 排错

| 现象 | 先查什么 |
|---|---|
| ... | ... |

查看插件日志：`groot tail -n 100 -k <插件名>`（持续跟随输出，看完 Ctrl+C；脚本中可用 `timeout`）。

## 示例与验收

成功调用（在工作区根执行，先载入工作区变量）：

```bash
eval "$(./gd env)"
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

预期输出（注明验证来源，例如 `./gd plugin test` 与真实 Groot）：

```json
{...}
```

## 变更记录

- YYYY-MM-DD：首次创建。
