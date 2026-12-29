# Groot 插件契约与日志规范

> 权威来源：源码缓存中的 Groot 官方文档 `docs/plugin-development.md`、`README.md` 7.8 节与
> `internal/plugin/`、`internal/plugin/sdk/`（`./gd plugin spull` 同步到
> `${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src`）。本文是摘要，冲突时以官方文档与
> 当前 `groot --version` 为准。

## 项目定位

- 工作区 `plugins/<插件名>/` 是插件的**唯一源码**；`./gd plugin publish <插件名>` 把工作区
  目录**真实复制**到 `$GROOT_HOME/plugins/<插件名>`，宿主里是独立副本，不是软链；在宿主目录里
  改的东西会被下次发布覆盖。
- 插件目录名 = 插件名 = 宿主目录名 = URL 段 = `plugin.yaml` 权限键，**逐字一致**，不做 `-`/`_`
  换算。
- 插件名匹配 `^[a-z0-9][a-z0-9_-]*$`，`healthz` 为保留名；`-` 与 `_` 归一后相同的名字不允许
  共存。
- 插件只有一个精确访问路径 `/plugins/<插件名>`；`/plugins/<插件名>/subpath` 不注册。
- `plugins/` 下非插件目录（脚本、测试、文档）必须以 `_` 或 `.` 开头，否则会被当作插件枚举；
  插件目录里不放测试（测试放工作区 `_tests/<插件名>/`）。
- 机器相关配置只在工作区根 `.groot-dev.yaml`（见 `config.md`）。

## 插件与目录契约

```text
plugins/<插件名>/
├── app/
│   ├── __init__.py       # 必需，可为空
│   ├── main.py           # 必需，入口
│   └── ...               # 可选内部模块，用相对导入
├── requirements.txt      # 只列本插件业务依赖
├── README.md             # 用户手册（必需，不随发布复制）
├── config.example.yaml   # 有配置时必需（或 config.example.json），不随发布复制
├── config.yaml           # 本机实际配置（或 config.json，git 忽略，随发布复制）
└── models/               # 可选：模型等重资源（git 忽略，随发布复制），用 __file__ 定位
```

- 插件目录里不要建 `.venv`、不要放测试；测试放工作区 `_tests/<插件名>/`。
- 模型等重资源放插件内 `models/`（git 忽略、随发布复制），用 `__file__` 定位。
- `README.md`、`config.example.yaml` / `.json` 不随发布复制；`config.yaml` / `.json` 随发布
  复制。
- 发布时排除 `.git`、`__pycache__`、`*.pyc`、`.DS_Store`、`.venv`、`README.md`、
  `config.example.*`。
- `fastapi`、`uvicorn`、`python-multipart` 由共享 `$GROOT_HOME/plugins/requirements.txt` 与
  `$GROOT_HOME/plugins/.venv` 提供；插件 `requirements.txt` 不重复声明。所有插件共用同一 `.venv`
  和进程，依赖版本必须互相兼容。
- 业务依赖装进共享 `.venv`：用 `"$GROOT_HOME/plugins/.venv/bin/python" -m pip install -r
  plugins/<插件名>/requirements.txt`（Groot 进程与 `./gd plugin dev` 都用它运行插件）。
- 测试只跑工作区 `_tests/.venv`（共享 `.venv` 的副本，不可搬迁，入口脚本 shebang 指向原路径）；
  脚本一律用 `_tests/.venv/bin/python -m pip` / `-m pytest` 调用，不直接调用 `bin/pip`、
  `bin/pytest`；工作区不维护测试 `requirements.txt`。
- SDK 取 `$GROOT_HOME/plugins/.sdk/<最新版本>`，由 `_tests/conftest.py` 自动注入。
- `$GROOT_HOME/plugins/plugin.yaml` 是宿主共享配置（权限与超时），由用户手工维护，脚本不读写；
  权限点 `chat` / `status` / `detail` / `history` / `delete` / `session` / `all` 见
  `plugin-workflow.md`。

## 入口契约

`app/main.py` 只允许四个顶层成员：`handle`（必需）、`METHODS`、`startup`、`shutdown`。

- `handle` 可为同步或 `async def`，参数与返回值按 FastAPI 规则处理；它不是 FastAPI 应用。
- `METHODS` 缺省 `["POST"]`；只读查询可声明 `["GET"]` 配合查询参数。
- `startup`/`shutdown` 无参数；模型、连接池、线程池等重资源只在 `startup` 加载与校验，
  `shutdown` 释放；不要在模块导入阶段加载。
- 禁止：`@app.get`/`@router.post`、自建 FastAPI 应用、绑定端口、启动 uvicorn、操作 stdin、
  实现 `/healthz`、修改根 logger/信号处理器/进程级环境。
- 内部模块一律相对导入（`from .x import y`）。

## 请求与响应

| 作用域 | 写法 | 客户端传法 |
|---|---|---|
| 查询串 | `keyword: str` / `Query(...)` | `?keyword=...` |
| 请求头 | `Header(...)` | `-H "..."` |
| Cookie | `Cookie(...)` | `-b "..."` |
| JSON body | Pydantic 模型参数 | `--data '{...}'` |
| 表单/文件 | `Form(...)` / `File(...)` | `-F ...` |
| 身份 | `Depends(groot_identity)` | 宿主注入 |

- Pydantic 模型 → JSON body；裸 `str/int/float/bool` → 查询参数；校验失败返回 400。
- 业务接口统一返回 `dict` 或 Pydantic 模型；需状态码/响应头/Cookie 时注入 `Response` 或返回
  `JSONResponse`/`Response`。
- 业务错误一律抛 `APIError`（`groot_plugin_sdk`）：400 `invalid_request_error` 参数不合法、
  404 业务资源不存在、409 状态冲突、503 `code="plugin_unavailable"` 外部资源不可用。
- 调用方身份用 `Depends(groot_identity)` 读 `caller`/`tenant_id`/`user_id`/`request_id`/`plugin`；
  不要自行验签或查 API Key，不要把 `X-Groot-*` 声明为业务参数。
- 不手动设置 `Content-Length`，不用 `X-Groot-*` 作自定义头，响应头值必须 ASCII。
- 请求体上限 200 MiB；大文件要校验声明大小并限制读取量。

## 宿主与 SDK 错误信封基准（手册错误表核对用）

以下为当前 Groot v1.0.0 宿主 / SDK 返回的通用错误信封，编写插件 README 错误表时必须以此为准，
或按实际运行的 Groot 版本抓真实响应 / 读 Groot 源码核对；**不得凭常见命名猜测**（例如 404 不是
`not_found`，403 不是 `permission_denied`）。`param` 无值时序列化为 `null`。

| 状态码 | error.type / error.code | 来源与触发 | 说明 |
|---|---|---|---|
| 400 | `invalid_request_error` / `invalid_request`（或插件 `APIError` 自定义 `code`） | 插件进程内 SDK/FastAPI 参数校验，或插件抛 `APIError` | 参数校验时 `param` 为首个出错字段（如 `text`）；业务错误可自定义 `code`（如 `text_too_long`） |
| 401 | `authentication_error` / `invalid_api_key` | Groot 认证中间件 | API Key 缺失、无效或过期；`param` 为 null |
| 403 | `permission_error` / `insufficient_permissions` | Groot 权限中间件 | 权限点不足（`plugin.yaml` 的 `permission.<插件名>`）；`param` 为 null |
| 404 | `invalid_request_error` / `invalid_request` | Groot 路由兜底 / 插件代理 | 路径不存在、插件未注册或访问非精确 `/plugins/<插件名>`（含子路径）；`param` 为 null |
| 405 | `invalid_request_error` / `invalid_request` | Groot 路由 / 方法兜底 | HTTP 方法不在 `METHODS` 内；`param` 为 null |
| 503 | `api_error` / `plugin_unavailable` | 插件 SDK 就绪门 / 启动失败 | 插件未就绪或启动失败（如 `config.json` 非法）；`param` 为 null |

插件 README「错误」表要覆盖与本插件相关的宿主通用错误（至少 401/403/404/405/503）和本插件业务
错误；每行的状态码、`type`、`code`、`param` 用真实响应、插件测试或 Groot 源码核对后再写。

## 并发与流式

- 所有插件共享 GIL 与 CPU；线程池不能无限扩，不要每请求起无上限线程/子进程。
- CPU 密集推理用 `await asyncio.to_thread(...)`（不可硬取消）。
- 流式用 `StreamingResponse` 返回 SSE/NDJSON/分块二进制，主动写结束事件并在 `finally` 清理；
  SSE 用 `Cache-Control: no-cache` 与 `X-Accel-Buffering: no`。
- 当前不支持 WebSocket：不要声明 `Upgrade`，不要用 StreamingResponse/轮询伪装 WS。

## 日志规范（必须使用 SDK 日志）

插件业务日志**必须**用 SDK 自带的 `get_logger`，否则日志无法被 Groot 统一捕获：

```python
from groot_plugin_sdk import get_logger

log = get_logger(__name__)
log.info("...")
```

禁止：标准库 `logging.getLogger`、`basicConfig`、`addHandler`、`print`、自建 logger、修改根
logger 或处理器。日志级别与格式由 Groot 的 `logging` 配置与 `./gd plugin dev` 的
`--log-level` / `--log-levels` / `--log-format`（映射 `GROOT_PLUGIN_LOG_LEVEL` /
`GROOT_PLUGIN_LOG_LEVELS` / `GROOT_PLUGIN_LOG_FORMAT`）控制，插件不自行配置。查看日志：
`groot tail -n 100 -k <插件名>`。工作区 `_tests/test_plugin_logging.py` 会做 AST 检查。

## 一致性要求

同一含义的标识符在 Python 字段、JSON 属性、请求参数中必须同名，不要为同一概念并存多个同义名。
