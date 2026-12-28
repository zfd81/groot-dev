# <插件名>

一句话用途（做什么、返回什么）。

- 适用：<适用场景>
- 不适用：<不适用场景>

## 速查

- 访问路径：`/plugins/<插件名>`
- HTTP 方法：`POST`
- 请求类型：`Content-Type: application/json`
- 鉴权：`Authorization: Bearer $GROOT_API_KEY`
- 权限点：`chat`
- 是否流式：否

```bash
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

<API Key 传法、所需权限点、是否使用调用方身份>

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

## 出参

| 字段 | 类型 | 说明 |
|---|---|---|
| ... | ... | ... |

## 错误

| 状态码 | error.type / code | 说明 |
|---|---|---|
| ... | ... | ... |

## 流式协议（如适用）

<媒体类型、事件名、data 结构、结束事件、curl -N 示例>

## 安装与部署

### 前置条件

<groot 可用、groot plugins init 已执行、.groot-dev.yaml 已配置、名称逐字一致；README 不随发布复制>

### 安装业务依赖

```bash
"$GROOT_HOME/plugins/.venv/bin/python" -m pip install -r plugins/<插件名>/requirements.txt
```

### 配置

<配置文件、模板、字段、默认值、环境变量优先级、非法配置行为>

### 模型/资源（如适用）

<下载地址、revision、校验值、存放目录、是否随发布复制>

### 发布与重启

```bash
./gd plugin publish <插件名>
```

插件不热加载，发布后需重启 Groot。

### 部署后自检

<curl /web/health 看 checks.plugins、groot tail -n 100 -k <插件名>、最小调用与预期输出>

### 权限与超时

<permission 片段、startup_timeout / request_timeout 建议值与理由>

## 本地调试

```bash
./gd plugin dev <插件名>
```

<端口来源、调试路径 /<插件名>、dev 模式不校验 Key 与权限、不经过 Groot 代理>

## 限制与注意事项

<请求体上限 200 MiB、格式/大小限制、并发与内存、幂等性、数据落盘、已知限制>

## 排错

| 现象 | 先查什么 |
|---|---|
| ... | ... |

查看插件日志：`groot tail -n 100 -k <插件名>`。

## 示例与验收

```bash
curl -sS -X POST "$GROOT_URL/plugins/<插件名>" \
  -H "Authorization: Bearer $GROOT_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"text":"hello"}'
```

预期输出：...

## 变更记录

- YYYY-MM-DD：首次创建。
