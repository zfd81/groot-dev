"""agent/check.sh：静态校验 agents/ 下的 Agent 资产与使用手册。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import run_script

README_SECTIONS = [
    "## 1. 这是什么 / 什么时候用",
    "## 2. 前置依赖",
    "## 3. 包含的资产",
    "## 4. 配置",
    "## 5. 部署步骤",
    "## 6. 验证",
    "## 7. 生效方式与常见故障",
]


def _valid_readme() -> str:
    return "# demo-agent — 使用手册\n\n" + "\n\n".join(
        f"{s}\n内容示例，使用 `<your-groot-api-key>` 占位。" for s in README_SECTIONS
    ) + "\n"


def _valid_agent_md() -> str:
    return "---\ndescription: demo agent 用途\nagents: []\n---\n\n# 角色\n\n示例\n"


def _valid_mcp() -> dict:
    return {
        "name": "api-proxy",
        "type": "stdio",
        "description": "HTTP API 代理",
        "isActive": True,
        "command": "__DEMO_MCP_BIN__",
        "args": ["api-proxy", "--data-dir", "__DEMO_MCP_DATA__"],
        "env": {"GROOT_API_KEY": "__GROOT_API_KEY__"},
    }


def _write_config(ws: Path, fake_groot: dict[str, Path], extra: str = "") -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "DEMO_MCP_BIN: /opt/demo-mcp\n"
        "DEMO_MCP_DATA: /opt/demo-data\n" + extra,
        encoding="utf-8",
    )


def _setup_valid(ws: Path, fake_groot: dict[str, Path], name: str = "demo-agent") -> Path:
    _write_config(ws, fake_groot)
    agent = ws / "agents" / name
    (agent / "mcp").mkdir(parents=True)
    (agent / "skills" / "demo-skill").mkdir(parents=True)
    (agent / "agent.md").write_text(_valid_agent_md(), encoding="utf-8")
    (agent / "README.md").write_text(_valid_readme(), encoding="utf-8")
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(_valid_mcp()), encoding="utf-8")
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: demo skill 触发场景\n---\n\n步骤\n",
        encoding="utf-8",
    )
    return agent


def _check(ws: Path, *args: str):
    return run_script("agent/check.sh", *args, cwd=ws)


def test_check_valid_workspace_passes(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout
    assert "[PASS]" in result.stdout


def test_check_selected_agent_only(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    # 另一个坏 Agent 不影响只校验 demo-agent
    bad = ws / "agents" / "other-bad"
    bad.mkdir()
    (bad / "agent.md").write_text("---\ndescription: x\n---\n", encoding="utf-8")
    result = _check(ws, "demo-agent")
    assert result.returncode == 0, result.stdout + result.stderr
    result = _check(ws, "other-bad")
    assert result.returncode != 0


def test_check_missing_readme_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "README.md").unlink()
    result = _check(ws)
    assert result.returncode != 0
    assert "README.md" in result.stdout


def test_check_missing_section_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    text = _valid_readme().replace("## 4. 配置", "## 4. 其他")
    (agent / "README.md").write_text(text, encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "缺少章节" in result.stdout


def test_check_readme_with_extra_sections_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    alt = """# demo-agent — 使用手册

## 1. 这是什么 / 什么时候用
说明。

## 2. 前置依赖
依赖。

## 3. 包含的资产
资产。

## 4. 配置
配置。

## 5. 安装外部工具
安装步骤。

## 6. 部署
部署步骤。

## 7. 验证
验证步骤。

## 8. 排错
排错表。

## 9. 运维
运维说明。

## 10. 安全
安全说明。
"""
    (agent / "README.md").write_text(alt, encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout


@pytest.mark.parametrize(
    "needle, marker",
    [
        ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.payload.sig", "疑似含密钥"),
        ("sk-abcdefghijklmnopqrstuvwx", "疑似含密钥"),
        ("0123456789abcdef0123456789abcdef", "疑似含密钥"),
        ("/Users/someone/secret", "机器绝对路径"),
        ("/home/someone/secret", "机器绝对路径"),
    ],
)
def test_check_readme_secret_or_machine_path_fails(ws: Path, fake_groot, needle, marker):
    agent = _setup_valid(ws, fake_groot)
    with (agent / "README.md").open("a", encoding="utf-8") as fh:
        fh.write(f"\n示例: {needle}\n")
    result = _check(ws)
    assert result.returncode != 0
    assert marker in result.stdout


def test_check_agent_asset_machine_path_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    with (agent / "agent.md").open("a", encoding="utf-8") as fh:
        fh.write("\n路径: /Volumes/ZFD/data\n")
    result = _check(ws)
    assert result.returncode != 0
    assert "机器绝对路径" in result.stdout


def test_check_invalid_agent_name_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot, "bad.name")
    result = _check(ws)
    assert result.returncode != 0
    assert "命名" in result.stdout


def test_check_missing_description_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text("---\nagents: []\n---\n\n正文\n", encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "description" in result.stdout


def test_check_agents_self_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        "---\ndescription: demo\nagents: [demo-agent]\n---\n\n正文\n", encoding="utf-8"
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "agents" in result.stdout


def test_check_skill_name_mismatch_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: other-name\ndescription: demo\n---\n", encoding="utf-8"
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "name" in result.stdout


def test_check_skill_missing_skill_md_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "empty-skill").mkdir()
    result = _check(ws)
    assert result.returncode != 0
    assert "SKILL.md" in result.stdout


@pytest.mark.parametrize("value", [None, False])
def test_check_mcp_isactive_must_be_true(ws: Path, fake_groot, value):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    if value is None:
        data.pop("isActive")
    else:
        data["isActive"] = False
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "isActive" in result.stdout


def test_check_mcp_duplicate_name_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "mcp" / "copy.json").write_text(json.dumps(_valid_mcp()), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "重复" in result.stdout


def test_check_mcp_command_machine_path_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["command"] = "/opt/demo-mcp/bin/demo-mcp"
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "command" in result.stdout


def test_check_mcp_command_standard_binary_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["name"] = "sh-wrapper"
    data["command"] = "/bin/sh"
    data["args"] = ["-c", "exec \"__MY_MCP_BIN__\" --serve"]
    data["env"] = {}
    (agent / "mcp" / "api-proxy.json").unlink()
    (agent / "mcp" / "sh-wrapper.json").write_text(json.dumps(data), encoding="utf-8")
    with (ws / ".groot-dev.yaml").open("a", encoding="utf-8") as fh:
        fh.write("MY_MCP_BIN: /usr/local/bin/my-mcp\n")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr


def test_check_remote_mcp_requires_base_url(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    remote = {
        "name": "remote-tools",
        "type": "streamable_http",
        "description": "远程 MCP",
        "isActive": True,
        "baseUrl": "__REMOTE_MCP_URL__",
        "headers": {"Authorization": "Bearer ${REMOTE_MCP_TOKEN}"},
    }
    (agent / "mcp" / "remote.json").write_text(json.dumps(remote), encoding="utf-8")
    with (ws / ".groot-dev.yaml").open("a", encoding="utf-8") as fh:
        fh.write("REMOTE_MCP_URL: https://example.com/mcp\n")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    remote.pop("baseUrl")
    (agent / "mcp" / "remote.json").write_text(json.dumps(remote), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "baseUrl" in result.stdout


def test_check_mcp_undefined_placeholder_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    data = _valid_mcp()
    data["args"] = ["api-proxy", "--data-dir", "__NO_SUCH_VAR__"]
    (agent / "mcp" / "api-proxy.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode != 0
    assert "NO_SUCH_VAR" in result.stdout


def test_check_unknown_agent_arg_fails(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    result = _check(ws, "no-such-agent")
    assert result.returncode != 0
    assert "no-such-agent" in result.stderr
    assert "未知 Agent" in result.stderr
    assert "agents/no-such-agent/agent.md" in result.stderr


def test_check_unfilled_scaffold_fails(ws: Path, fake_groot):
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )
    created = run_script("agent/new-agent.sh", "demo-agent", cwd=ws)
    assert created.returncode == 0, created.stderr
    result = _check(ws, "demo-agent")
    assert result.returncode != 0
    assert "TODO" in result.stdout or "占位" in result.stdout
    agent = ws / "agents" / "demo-agent"
    agent_md = (agent / "agent.md").read_text(encoding="utf-8")
    agent_md = agent_md.replace(
        [l for l in agent_md.splitlines() if l.startswith("description:")][0],
        "description: 演示用途",
    )
    (agent / "agent.md").write_text(agent_md, encoding="utf-8")
    readme = (agent / "README.md").read_text(encoding="utf-8").replace("TODO", "示例")
    (agent / "README.md").write_text(readme, encoding="utf-8")
    result = _check(ws, "demo-agent")
    assert result.returncode == 0, result.stdout


@pytest.mark.parametrize("payload", ["[]\n", '"x"\n'])
def test_check_non_object_json_fails(ws: Path, fake_groot, payload):
    _setup_valid(ws, fake_groot)
    (ws / "agents" / "demo-agent" / "mcp" / "bad.json").write_text(payload, encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 1
    assert "顶层必须是 JSON 对象" in result.stdout
    assert "结果: 失败" in result.stdout


def test_check_accepts_custom_mcp_var_without_limbs(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "MY_MCP_BIN: /opt/my-mcp\n",
        encoding="utf-8",
    )
    data = _valid_mcp()
    data["name"] = "my-mcp"
    data["command"] = "__MY_MCP_BIN__"
    data["args"] = ["serve"]
    (agent / "mcp" / "api-proxy.json").unlink()
    (agent / "mcp" / "my-mcp.json").write_text(json.dumps(data), encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout


def test_check_no_agents_reports_failure(ws: Path, fake_groot):
    _write_config(ws, fake_groot)
    result = _check(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stdout
    (ws / "agents").mkdir()
    result = _check(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stdout
    notes = ws / "agents" / "notes"
    notes.mkdir()
    (notes / "note.md").write_text("notes\n", encoding="utf-8")
    result = _check(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stdout


def test_check_ignores_same_name_plugin(ws: Path, fake_groot):
    _setup_valid(ws, fake_groot)
    plugin = ws / "plugins" / "demo-agent"
    (plugin / "app").mkdir(parents=True)
    (plugin / "app" / "__init__.py").write_text("", encoding="utf-8")
    (plugin / "app" / "main.py").write_text(
        "PATH = '/Users/someone/secret'\n", encoding="utf-8"
    )
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout
    assert "plugins" not in result.stdout


def test_check_agents_list_with_inline_comment_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        "---\ndescription: demo agent 用途\nagents: [x1]  # 委派给 x1\n---\n\n正文\n",
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "agents 需为" not in result.stdout
    assert "结果: 通过" in result.stdout


def test_check_agents_empty_with_inline_comment_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        "---\ndescription: demo agent 用途\nagents: []  # 无委派\n---\n\n正文\n",
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout


def test_check_agents_self_with_inline_comment_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        "---\ndescription: demo agent 用途\nagents: [demo-agent]  # 自身\n---\n\n正文\n",
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "不得包含自身" in result.stdout


def test_check_skill_name_inline_comment_and_quoted_hash_passes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        '---\nname: demo-skill  # 必填\ndescription: "demo # 触发场景"  # 常驻\n---\n\n步骤\n',
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "结果: 通过" in result.stdout


def test_check_quoted_agent_description_keeps_hash_inside_quotes(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "agent.md").write_text(
        '---\ndescription: "demo # TODO 触发场景"  # 备注\nagents: []\n---\n\n正文\n',
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "description" in result.stdout
    assert "TODO" in result.stdout


def test_check_skill_todo_placeholder_fails(ws: Path, fake_groot):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: TODO 一句话写清触发场景\n---\n\n步骤\n",
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode != 0
    assert "TODO" in result.stdout
    assert "结果: 失败" in result.stdout


@pytest.mark.parametrize("token", ["@AGENT_NAME@", "@SKILL_NAME@"])
def test_check_skill_template_placeholder_fails(ws: Path, fake_groot, token):
    agent = _setup_valid(ws, fake_groot)
    (agent / "skills" / "demo-skill" / "SKILL.md").write_text(
        f"---\nname: demo-skill\ndescription: demo\n---\n\n# {token}\n",
        encoding="utf-8",
    )
    result = _check(ws)
    assert result.returncode != 0
    assert token in result.stdout
