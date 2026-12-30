"""技能打包检查：references/ 文档完整、无禁词与机器路径。"""

from __future__ import annotations

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "groot-dev"
REFERENCES_DIR = SKILL_DIR / "references"

REFERENCES = [
    "config.md",
    "plugin-contract.md",
    "plugin-workflow.md",
    "plugin-readme-spec.md",
    "agent-contract.md",
    "agent-workflow.md",
    "agent-readme-spec.md",
    "mcp-cookbook.md",
    "app-integration.md",
]

FORBIDDEN = [
    "limbs",
    "apis/",
    "gen-skills",
    "LIMBS_BIN",
    "API_DIR",
    "CMD_ALLOWED_DIRS",
    "gplugins.yaml",
    ".groot-agent.yaml",
    "GROOT_BASE_URL",
    "./gp",
    "./ga",
    "".join(["$", "$", "{"]),
]

MACHINE_PATH_PREFIXES = ["/Users/", "/Volumes/", "/home/", "/root/"]

EXPECTED_KEYWORDS = {
    "config.md": [
        ".groot-dev.yaml",
        "GROOT_DEV_WORKSPACE",
        "GROOT_DEV_SKILL",
        "GROOT_SOURCE_CACHE_DIR",
        "GROOT_HOME",
        "GROOT_URL",
        "GROOT_API_KEY",
        "GROOT_SESSION",
        "__UPPER_SNAKE__",
        "${ENV}",
        "扁平 YAML",
        "plugins/",
        "agents/",
        "plugins/*/config.yaml",
        "plugins/*/config.json",
        "gd plugin spull",
        "gd plugin sync-venv",
        "groot plugins init",
        "init.sh",
    ],
    "plugin-contract.md": [
        "get_logger",
        "APIError",
        "StreamingResponse",
        "groot_identity",
        "METHODS",
        "200 MiB",
        "plugins/<插件名>/",
        "plugins/<插件名>",
    ],
    "plugin-workflow.md": [
        "./gd plugin new",
        "./gd plugin dev",
        "./gd plugin test",
        "./gd plugin publish",
        "./gd plugin remove",
        "./gd plugin spull",
        "./gd plugin sync-venv",
        "Superpowers",
        "test_plugin_logging.py",
        "plugin.yaml",
    ],
    "plugin-readme-spec.md": [
        "## 速查",
        "## 认证与权限",
        "## 入参",
        "## 出参",
        "## 错误",
        "## 流式协议（如适用）",
        "## 安装与部署",
        "### 前置条件",
        "### 安装业务依赖",
        "### 配置",
        "### 模型/资源（如适用）",
        "### 发布与重启",
        "### 部署后自检",
        "### 权限与超时",
        "## 本地调试",
        "## 限制与注意事项",
        "## 排错",
        "## 示例与验收",
        "## 变更记录",
    ],
    "agent-contract.md": [
        "agent.md",
        "isActive",
        "baseUrl",
        "agents/<agent>/",
        "SKILL.md",
        "mcp/<name>.json",
        "error_policy",
    ],
    "agent-workflow.md": [
        "./gd agent new",
        "./gd agent check",
        "./gd agent deploy",
        "./gd agent deploy --dry-run",
        "./gd agent smoke",
        "./gd agent remove",
        "Superpowers",
        ".groot-dev.yaml",
        "agents/<agent>/",
    ],
    "agent-readme-spec.md": [
        "## 1. 这是什么 / 什么时候用",
        "## 2. 前置依赖",
        "## 3. 包含的资产",
        "## 4. 配置",
        "## 5. 部署步骤",
        "## 6. 验证",
        "## 7. 生效方式与常见故障",
        "自检清单",
    ],
    "mcp-cookbook.md": [
        "mcp-generic.json",
        "mcp-remote.json",
        "isActive",
        "baseUrl",
        "__UPPER_SNAKE__",
        "${ENV}",
        "./gd agent deploy",
    ],
    "app-integration.md": [
        "GROOT_URL",
        "GROOT_API_KEY",
        "./gd env",
        "/chat/completions",
        "/models",
        "session_id",
        "agent_name",
        "SSE",
        "invalid_request_error",
        "不带 `/v1`",
        "应用集成",
        "前端不持有",
        "/web/health",
        "/chat/:sid/:cid/stop",
        "请求头 `user`",
        "data: [DONE]",
        "职责边界",
        "能力选型",
        "Groot 集成设计",
        "配置项",
        "会话、状态与并发",
        "流式端到端",
        "验收清单",
        "排错速查",
        "curl 示例",
        "## 1. 定位、职责边界与架构原则",
        "## 2. 架构设计与能力选型",
        "## 3. 配置与凭证",
        "## 4. 接口参考（API Key 鉴权、计入限流）",
        "## 5. 错误格式与错误映射",
        "## 6. 会话、状态与并发设计",
        "## 7. 流式端到端设计",
        "## 8. 安全、可观测性与运维",
        "## 9. 测试、验收与排错",
        "## 10. 与 Agent/插件开发的衔接",
        "## 11. 版本核对",
        "## 12. curl 示例",
        "API Key 权限点",
        "设置 → API Keys",
        "删除并重建",
        "`user` 是 OpenAI 标准字段",
        "./gd plugin spull",
        "README.md",
    ],
}


def test_references_complete_and_have_headings():
    missing = [name for name in REFERENCES if not (REFERENCES_DIR / name).is_file()]
    assert missing == [], f"缺少 references 文档: {missing}"

    problems = []
    for name in REFERENCES:
        text = (REFERENCES_DIR / name).read_text(encoding="utf-8")
        for keyword in EXPECTED_KEYWORDS[name]:
            if keyword not in text:
                problems.append(f"{name}: 缺少 {keyword!r}")
    assert problems == [], "\n".join(problems)

    # agent-contract.md 不再包含旧的 API 定义小节
    agent_contract = (REFERENCES_DIR / "agent-contract.md").read_text(encoding="utf-8")
    assert "apis" not in agent_contract


def test_app_integration_docs_have_no_known_wrong_statements():
    """防止评审修正过的事实错误在文档/SKILL.md/README 中回流。"""
    docs = [
        REFERENCES_DIR / "app-integration.md",
        SKILL_DIR / "SKILL.md",
        REPO_ROOT / "README.md",
    ]
    wrong_phrases = (
        "修改权限后重启 Groot 生效",
        '没有 `error` 事件且 `finish_reason: "error"` 时按取消处理',
        "`user`、`session_id`、`agent_name`、`no_history` 不在",
        "扩展字段（`user`/`session_id`/`agent_name`）通过附加字段传",
    )
    for path in docs:
        text = path.read_text(encoding="utf-8")
        for wrong in wrong_phrases:
            assert wrong not in text, f"{path.name} 仍含错误表述: {wrong}"
        assert re.search(r"扩展字段（[^）]*`user`", text) is None, (
            f"{path.name} 仍把 user 归入扩展字段"
        )


def test_app_integration_doc_finish_reason_semantics():
    """finish_reason 是每轮阶段标记，不能把缺少 finish 事件判成失败。"""
    text = (REFERENCES_DIR / "app-integration.md").read_text(encoding="utf-8")
    assert "一次对话可出现多次" in text
    assert "只有 `data: [DONE]` 才表示本轮流结束" in text
    assert '流式没有 `finish_reason: "error"`' in text
    assert "按流中断/不完整处理" not in text


def test_app_integration_doc_api_key_permission_semantics():
    text = (REFERENCES_DIR / "app-integration.md").read_text(encoding="utf-8")
    assert "创建后不可修改" in text
    assert "删除并重建" in text
    assert "无需重启 Groot" in text


def test_app_integration_doc_search_empty_q_exception():
    text = (REFERENCES_DIR / "app-integration.md").read_text(encoding="utf-8")
    assert "`GET /sess/search` 空 `q` 除外" in text


def test_skill_files_free_of_forbidden_tokens_and_machine_paths():
    problems = []
    for path in sorted(SKILL_DIR.rglob("*")):
        if not path.is_file():
            continue
        if "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(SKILL_DIR)
        for token in FORBIDDEN:
            if token in text:
                problems.append(f"{rel}: 含禁用词 {token!r}")
        for prefix in MACHINE_PATH_PREFIXES:
            if prefix in text:
                problems.append(f"{rel}: 含机器路径前缀 {prefix!r}")
    assert problems == [], "\n".join(problems)


SCRIPT_FILES = [
    "_common.sh",
    "init.sh",
    "env.sh",
    "plugin/_env.sh",
    "plugin/new-plugin.sh",
    "plugin/dev.sh",
    "plugin/test.sh",
    "plugin/publish-plugin.sh",
    "plugin/remove-plugin.sh",
    "plugin/sync-groot-source.sh",
    "plugin/sync-venv.sh",
    "agent/new-agent.sh",
    "agent/check.sh",
    "agent/deploy.sh",
    "agent/smoke.sh",
    "agent/remove-agent.sh",
]

NON_EXECUTABLE_SCRIPTS = {"_common.sh", "plugin/_env.sh"}

TEMPLATE_FILES = [
    "gd",
    "workspace-rules.md",
    "config.example.yaml",
    "plugin/conftest.py",
    "plugin/pytest.ini",
    "plugin/test_plugin_logging.py",
    "plugin/plugin-readme.md",
    "agent/agent.md",
    "agent/agent-readme.md",
    "agent/skill.md",
    "agent/mcp-generic.json",
    "agent/mcp-remote.json",
]

SKILL_MD_ROUTING_KEYWORDS = [
    ".groot-dev.yaml",
    "GROOT_DEV_WORKSPACE",
    "init.sh",
    "brainstorming",
    "writing-plans",
    "executing-plans",
    "subagent-driven-development",
    "test-driven-development",
    "systematic-debugging",
    "dispatching-parallel-agents",
    "requesting-code-review",
    "receiving-code-review",
    "verification-before-completion",
    "不得随意添加或修改",
    "不得绕过",
    "插件硬约束",
    "Agent 硬约束",
    "gd plugin",
    "gd agent",
    "spull",
    "sync-venv",
    "应用集成",
    "app-integration.md",
    "Groot 集成设计",
    "验收清单",
    "核心要点速览",
    "应用集成、插件与 Agent",
]

SKILL_MD_DESCRIPTION_KEYWORDS = [
    "创建",
    "插件",
    "智能体",
    "Agent",
    "Superpowers",
    "MCP",
    "同步",
    "我要使用 Groot",
    "AI 应用",
    "用 Groot 开发",
    "新建 AI 应用",
]


def _split_frontmatter(text: str) -> tuple[str, str]:
    assert text.startswith("---\n"), "SKILL.md 必须以 --- 开头"
    end = text.find("\n---\n", 4)
    assert end != -1, "SKILL.md frontmatter 缺少结束标记 ---"
    return text[4:end], text[end + len("\n---\n"):]


def test_skill_md_frontmatter_and_routing():
    skill_md = SKILL_DIR / "SKILL.md"
    assert skill_md.is_file(), "缺少 skills/groot-dev/SKILL.md"
    text = skill_md.read_text(encoding="utf-8")
    frontmatter, body = _split_frontmatter(text)

    assert "name: groot-dev" in frontmatter
    assert "description:" in frontmatter
    missing_desc = [word for word in SKILL_MD_DESCRIPTION_KEYWORDS if word not in frontmatter]
    assert missing_desc == [], f"SKILL.md description 缺少触发词: {missing_desc}"

    missing_body = [word for word in SKILL_MD_ROUTING_KEYWORDS if word not in body]
    assert missing_body == [], f"SKILL.md 正文缺少路由关键词: {missing_body}"


def test_skill_app_integration_section_refs_exist():
    """SKILL.md 应用集成场景里“第 X 节”引用必须在 app-integration.md 有对应标题。"""
    text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    start = text.find("### 应用集成")
    end = text.find("### 插件", start)
    assert start != -1 and end != -1, "SKILL.md 缺少应用集成场景小节"
    section = text[start:end]
    refs = re.findall(r"第\s*(\d+(?:\.\d+)?)\s*节", section)
    assert refs, "应用集成场景未引用 app-integration.md 章节"

    doc = (REFERENCES_DIR / "app-integration.md").read_text(encoding="utf-8")
    missing = []
    for ref in refs:
        if "." in ref:
            pattern = rf"^### {re.escape(ref)} "
        else:
            pattern = rf"^## {re.escape(ref)}\. "
        if not re.search(pattern, doc, re.M):
            missing.append(ref)
    assert missing == [], f"SKILL.md 引用的节号在 app-integration.md 不存在: {missing}"


def test_scripts_present_and_executable():
    missing = [name for name in SCRIPT_FILES if not (SKILL_DIR / "scripts" / name).is_file()]
    assert missing == [], f"缺少脚本: {missing}"

    not_executable = []
    for name in SCRIPT_FILES:
        if name in NON_EXECUTABLE_SCRIPTS:
            continue
        path = SKILL_DIR / "scripts" / name
        if not os.access(path, os.X_OK):
            not_executable.append(name)
    assert not_executable == [], f"脚本缺少可执行位: {not_executable}"


def test_templates_present():
    templates = SKILL_DIR / "templates"
    missing = [name for name in TEMPLATE_FILES if not (templates / name).is_file()]
    assert missing == [], f"缺少模板: {missing}"

    rules = (templates / "workspace-rules.md").read_text(encoding="utf-8")
    assert "<!-- groot-dev:start -->" in rules
    assert "<!-- groot-dev:end -->" in rules
    for keyword in ("plugins/", "agents/", "Superpowers"):
        assert keyword in rules, f"workspace-rules.md 缺少 {keyword!r}"


def test_readme_install_and_layout():
    readme = REPO_ROOT / "README.md"
    assert readme.is_file(), "缺少仓库根 README.md"
    text = readme.read_text(encoding="utf-8")
    required = [
        "npx skills add zfd81/groot-dev",
        "npx skills update groot-dev",
        "npx skills remove groot-dev",
        "plugins/",
        "agents/",
        ".groot-dev.yaml",
        "./gd",
        "python3 -m pytest _tests",
        "Superpowers",
        "应用集成",
        "我要使用 Groot",
        "## 应用集成（用 Groot 开发 AI 应用）概览",
        "Groot 集成设计",
    ]
    missing = [keyword for keyword in required if keyword not in text]
    assert missing == [], f"README.md 缺少: {missing}"

    problems = []
    for token in FORBIDDEN:
        if token in text:
            problems.append(f"README.md: 含禁用词 {token!r}")
    for prefix in MACHINE_PATH_PREFIXES:
        if prefix in text:
            problems.append(f"README.md: 含机器路径前缀 {prefix!r}")
    assert problems == [], "\n".join(problems)


def test_skill_no_agent_delegation_mechanics_in_agent_template():
    agent_md = SKILL_DIR / "templates" / "agent" / "agent.md"
    assert agent_md.is_file(), "缺少 templates/agent/agent.md"
    text = agent_md.read_text(encoding="utf-8")
    for banned in ("call_agent", "agent_name"):
        assert banned not in text, f"agent.md 模板不应包含委派机制说明: {banned!r}"

    frontmatter, _body = _split_frontmatter(text)
    assert "agents:" in frontmatter, "agent.md 模板 frontmatter 应包含 agents"


def test_readme_specs_and_templates_cover_environment_and_errors():
    plugin_spec = (REFERENCES_DIR / "plugin-readme-spec.md").read_text(encoding="utf-8")
    agent_spec = (REFERENCES_DIR / "agent-readme-spec.md").read_text(encoding="utf-8")
    contract = (REFERENCES_DIR / "plugin-contract.md").read_text(encoding="utf-8")
    plugin_tpl = (SKILL_DIR / "templates" / "plugin" / "plugin-readme.md").read_text(encoding="utf-8")
    agent_tpl = (SKILL_DIR / "templates" / "agent" / "agent-readme.md").read_text(encoding="utf-8")

    # 环境准备与命令可复制
    for text in (plugin_spec, agent_spec, plugin_tpl, agent_tpl):
        assert 'eval "$(./gd env)"' in text
        assert ".groot-dev.yaml" in text
        assert "init.sh" in text or "GROOT_HOME" in text
    assert "API Keys" in plugin_spec and "API Keys" in agent_spec
    assert "GROOT_SESSION" in agent_spec and "GROOT_SESSION" in agent_tpl

    # 宿主错误信封基准与核对要求
    for needle in (
        "invalid_request_error",
        "invalid_request",
        "insufficient_permissions",
        "invalid_api_key",
        "plugin_unavailable",
    ):
        assert needle in contract, needle
    assert "宿主与 SDK 错误信封基准" in plugin_spec
    assert "凭常见命名猜" in plugin_spec

    # smoke 实际输出格式与预期一致
    assert "跳过 N 层：<层名列表>" in agent_spec
    assert "跳过 N 层：<层名列表>" in agent_tpl

    # 无 MCP 场景与模板提示清理
    assert "无 MCP" in agent_spec
    assert "未引用的变量不要列" in agent_spec
    assert "作者提示" in agent_tpl and "<!--" in agent_tpl
