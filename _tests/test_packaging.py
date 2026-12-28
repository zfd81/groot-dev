"""技能打包检查：references/ 文档完整、无禁词与机器路径。"""

from __future__ import annotations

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
