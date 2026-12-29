# 插件用户手册（README）规范

**每次修改插件后，都必须同步更新 `plugins/<插件名>/README.md`，并在「变更记录」追加日期与
摘要**；代码改了手册没改视为任务未完成。读者既是第一次使用插件的开发者，也可能是 AI agent：
**只读这一份 README 与插件目录，就能完成安装、部署、调用与排错**，不需要先读本技能或问人。
为了让 AI 也能可靠读取，优先用速查块、字段表、错误码表与可直接复制的命令片段，减少「见上文」
引用。

`plugins/<插件名>/README.md` 是仓库侧文档，不随发布复制（`./gd plugin publish` 只复制运行时
文件）；`config.example.yaml` / `.json` 同样不随发布复制。

## 固定章节骨架

除「如适用」外，下列章节必须全部出现，标题逐字一致、顺序固定：

```markdown
# <插件名>
一句话用途（做什么、返回什么）；- 适用 / - 不适用

## 速查
## 认证与权限
## 入参
## 出参
## 错误
## 流式协议（如适用）
## 安装与部署
### 前置条件
### 安装业务依赖
### 配置
### 模型/资源（如适用）
### 发布与重启
### 部署后自检
### 权限与超时
## 本地调试
## 限制与注意事项
## 排错
## 示例与验收
## 变更记录
```

「流式协议」「模型/资源」只在适用时出现；**不适用时整节删除（含标题）**，不得保留空标题或
「不适用」式占位小节。

## 每节必须回答的问题

- **速查**：一屏内给出访问路径 `/plugins/<插件名>`（完整地址 `$GROOT_URL/plugins/<插件名>`）、
  HTTP 方法、请求类型（`Content-Type` 或 query/form）、鉴权方式、权限点、是否流式，以及一条
  可直接复制的最小调用命令与成功响应形状。**必须写明环境变量加载方式**：在工作区根先执行
  `eval "$(./gd env)"` 载入 `GROOT_HOME` / `GROOT_URL` / `GROOT_API_KEY`（来自
  `.groot-dev.yaml`），并在最小调用命令块中包含这一行（或紧邻其前说明）。
- **认证与权限**：API Key 传法（`Authorization: Bearer <your-groot-api-key>`）与来源（Groot
  Web 界面「设置 → API Keys」创建）、所需权限点（如 `chat`）、`plugin.yaml` 配置片段、重启后
  生效；需要调用方身份时说明从 `groot_identity` 读哪些字段，不需要时明确写出。
- **入参**：按作用域（query / header / cookie / JSON body / form / file）逐项列出字段名、类型、
  必填、默认值、取值范围或格式、含义；给出最小请求与完整请求的 curl 示例（示例命令块先
  `eval "$(./gd env)"`）。
- **出参**：成功状态码、响应体每个字段名称/类型/含义、响应头或 Cookie；给出真实响应示例。
- **错误**：业务错误（本插件 `APIError`）与宿主/SDK 通用错误（401/403/404/405/503 等）分别列明
  状态码、`error.type`、`error.code`、`error.param`、`message` 含义；给出错误信封示例。**宿主
  与 SDK 通用错误以 `plugin-contract.md` 的「宿主与 SDK 错误信封基准」为准**（例如 404 是
  `invalid_request_error` / `invalid_request`，403 是 `permission_error` /
  `insufficient_permissions`，不要凭常见命名猜成 `not_found` / `permission_denied`）。
- **流式协议**（如适用）：媒体类型（SSE/NDJSON）、事件名、每个事件的 `data` 结构、结束事件、
  `curl -N` 示例、客户端断开后的行为。不适用时整节删除（含标题）。
- **安装与部署**：必须包含七个子节，「模型/资源」仅适用时出现，其余六节缺一不可：
  - **前置条件**：`groot --version` 可用；已执行 `groot plugins init` 生成共享 `.venv` 与基础
    依赖；**环境准备（自包含，必须写明）**：工作区根应有 `.groot-dev.yaml` 与 `./gd`，未初始化时
    在技能目录运行 `bash <技能目录>/scripts/init.sh --groot-home ~/.groot --url
    http://localhost:8080 --api-key ""` 生成；`.groot-dev.yaml`（扁平 YAML，值里不要有 `#`）含
    `GROOT_HOME`（本机 Groot 工作目录，如 `~/.groot`）、`GROOT_URL`（本机 Groot 地址，如
    `http://localhost:8080`）、`GROOT_API_KEY`（Groot Web 界面「设置 → API Keys」创建；调用业务
    接口需要）；在工作区根执行 `eval "$(./gd env)"` 后这三个变量才在 shell 可用。插件名在工作区
    `plugins/<插件名>/`、宿主目录 `$GROOT_HOME/plugins/<插件名>`、URL 段、`plugin.yaml` 权限键中
    逐字一致；插件已用 `./gd plugin new <插件名>` 创建（或目录已就位）；README 不随发布复制。
  - **安装业务依赖**：把本插件 `requirements.txt` 装进共享 `.venv`（
    `"$GROOT_HOME/plugins/.venv/bin/python" -m pip install -r
    plugins/<插件名>/requirements.txt`），不创建插件私有 `.venv`；`fastapi`/`uvicorn`/
    `python-multipart` 由共享环境提供；装完后可用 `./gd plugin sync-venv` 刷新测试用副本。
  - **配置**：配置文件（`plugins/<插件名>/config.yaml` 或 `config.json`）与模板
    （`config.example.yaml`/`.json`）位置、字段含义与默认值、环境变量优先级、哪些文件被 git
    忽略（`plugins/*/config.yaml`、`plugins/*/config.json`）、非法配置的行为（启动失败还是
    请求期错误）；`config.yaml`/`config.json` 随发布复制到宿主。
  - **模型/资源**（如适用）：下载地址、revision、校验值、存放目录 `plugins/<插件名>/models/`、
    是否随发布复制（随发布复制，git 忽略，用 `__file__` 定位）。不适用时整节删除（含标题）。
  - **发布与重启**：`./gd plugin publish <插件名>`（命令块先 `eval "$(./gd env)"`）、目标
    `$GROOT_HOME/plugins/<插件名>`、`README.md` 与 `config.example.*` 不复制、在宿主目录里的改动
    会被下次发布覆盖；插件不热加载，必须重启 Groot（说明先确认无活跃会话与重启方式）。
  - **部署后自检**：`eval "$(./gd env)"` 后 `curl -sS "$GROOT_URL/web/health"` 看
    `checks.plugins`、`groot tail -n 100 -k <插件名>`（**会持续跟随输出**，看完 Ctrl+C；脚本
    或 CI 里用 `timeout` 或改读 `$GROOT_HOME/logs`）、一条最小调用及预期输出。
  - **权限与超时**：`$GROOT_HOME/plugins/plugin.yaml` 的权限点片段、`startup_timeout`/
    `request_timeout`/`stop_timeout` 缺省 180s/120s/30s、建议值与理由；改后重启 Groot。
- **本地调试**：`./gd plugin dev <插件名>` 用法（前台运行，Ctrl+C 结束）、端口来源（stderr 一行
  与 stdout `GROOT_PLUGIN_READY` 就绪行）、调试路径 `/<插件名>`（不是 `/plugins/<插件名>`）、
  dev 模式不校验 API Key 与权限点、不经过 Groot 代理，不能替代真实联调。
- **限制与注意事项**：200 MiB 请求体上限、文件/格式/大小/时长限制、并发与内存/GPU 约束、
  幂等性、数据是否落盘或保留、敏感数据处理、已知限制。
- **排错**：按现象列「先查什么」，至少覆盖本插件实际会返回的状态码（如 400/401/403/404/405/
  429/503），以及「dev 模式正常但通过 Groot 调用失败」，并说明用 `groot tail -n 100 -k <插件名>`
  查看日志（持续跟随输出，Ctrl+C 结束）。不写代码中不存在的状态码或错误码。
- **示例与验收**：至少一条可复制的成功调用（命令块先 `eval "$(./gd env)"`）及预期结果；有典型
  失败场景时一并给出；预期输出与真实运行结果一致并注明验证来源。
- **变更记录**：日期与变更摘要；接口变更写明兼容性变化。

## 写作规则

- **事实来自代码**：字段名、默认值、状态码、错误码、响应头逐项对照 `app/*.py` 与实际运行结果，
  不凭设计稿编写。宿主与 SDK 通用错误（401/403/404/405/503 等）以 `plugin-contract.md` 的基准
  表为准，并逐行对照真实响应或 Groot 源码核对；不要凭常见约定猜（如把 404 写成 `not_found`、
  把 403 写成 `permission_denied`）。
- **示例必须验证**：用 `./gd plugin dev` 或真实 Groot 跑通后写入；成功、失败与错误表每行（状态
  码 / `error.type` / `error.code` / `param`）都用真实响应、插件测试或源码核对；无法复现的实测
  数据要标注来源与环境。
- **命令可复制**：明确每条命令的工作目录（工作区根、插件目录或宿主目录）；统一用
  `$GROOT_URL`、`$GROOT_API_KEY`、`$GROOT_HOME` 占位，**使用这些变量的命令块必须在工作区根
  先 `eval "$(./gd env)"`（或在块内包含该行）**；不写真实部署地址、密钥或私有路径（公开的
  上游服务/模型地址可以保留）。
- **面向人和 AI**：优先速查块、字段表、错误码表；避免「见上文」跨节引用，让检索与机器阅读直接
  命中。
- **自包含**：不要求读者先读技能文档或其它插件文档；插件之间不共享说明。工作区初始化步骤、
  `.groot-dev.yaml` 三项基础变量与 API Key 来源、环境变量加载方式都要在 README 内给出。
- **模板提示不得残留**：模板里的 `<!-- ... -->` 注释与 `<...>` 占位是写作提示；交付前删除所有
  HTML 注释、占位符与写作说明，不得把作者指令（如“未引用的变量不要列”“按实际填写”）留在成品。
- 中文撰写；字段名、事件名、代码保留原文。
- 不写内部实现细节、模型权重、密钥或与该插件使用无关的内容。
- 任何插件改动（接口、行为、配置、依赖、错误码、部署步骤、限制）都要同步更新 README 与
  「变更记录」；README 未更新视为任务未完成。

## README 自检清单

发布前逐项核对：

- [ ] 骨架齐全，标题与顺序符合固定章节表；「如适用」章节（流式协议、模型/资源）不适用时已
      整节删除（含标题），未保留空标题。
- [ ] 环境准备齐全：写明 `eval "$(./gd env)"`、`.groot-dev.yaml` 的 `GROOT_HOME` / `GROOT_URL`
      / `GROOT_API_KEY` 三项、API Key 获取位置、未初始化时如何用 `init.sh` 初始化。
- [ ] 速查块给出的路径、方法、鉴权、权限点与代码一致，最小调用可直接复制（含 `eval`）。
- [ ] 在一个干净 shell 中按 README 顺序（含 `eval "$(./gd env)"`）执行命令能跑通，不出现空
      `$GROOT_URL` / `$GROOT_API_KEY` 等缺变量错误。
- [ ] 错误表逐行对照真实响应或 Groot 源码：宿主通用错误符合 `plugin-contract.md` 基准表
      （401/403/404/405/503 的 `type` / `code` 正确），业务错误与插件 `APIError` 一致。
- [ ] 安装与部署七件套齐全：前置条件、业务依赖、配置、模型/资源（如适用）、发布与重启、
      部署后自检、权限与超时。
- [ ] 默认值、状态码、错误码、响应头与代码逐项一致；示例标注了验证来源，预期输出与实际运行
      结果一致。
- [ ] 排错覆盖本插件实际会返回的状态码（如 400/401/403/404/405/429/503）与「dev 正常、Groot
      失败」；日志查看命令为 `groot tail -n 100 -k <插件名>`。
- [ ] 无真实 API Key、部署地址或私有路径（公开上游地址可以保留）；已说明 README 不随发布复制。
- [ ] 成品中无 HTML 注释、模板占位（如 `<插件名>`、`<一句话用途>`）或作者写作提示残留；只保留
      `<your-groot-api-key>`、`<技能目录>` 这类运行期示例占位。
- [ ] 本次改动涉及的章节（入参/出参/错误/配置/依赖/限制/部署）已同步，变更记录已追加。
