"""agent/deploy.sh：预检、占位符渲染、增量同步与删除保护。"""

from __future__ import annotations

import os
import stat
from pathlib import Path

from conftest import run_script


def _setup_ws(ws: Path, fake_groot: dict[str, Path], extra: str = "") -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "test-key"\n'
        "DEMO_MCP_BIN: /opt/demo-mcp\n"
        "DEMO_MCP_DATA: /opt/demo-data\n"
        f"{extra}",
        encoding="utf-8",
    )


def _make_agent(ws: Path, name: str = "demo-agent", extra_agent_md: str = "") -> Path:
    d = ws / "agents" / name
    (d / "mcp").mkdir(parents=True)
    (d / "skills" / "demo-skill").mkdir(parents=True)
    (d / "agent.md").write_text(
        "---\ndescription: demo agent\nagents: []\n---\n\n"
        "链接模板: __GROOT_URL__\n" + extra_agent_md,
        encoding="utf-8",
    )
    (d / "README.md").write_text("# 使用手册\n仓库侧文档，不部署\n", encoding="utf-8")
    (d / "mcp" / "demo-mcp.json").write_text(
        '{\n  "name": "demo-mcp",\n  "type": "stdio",\n  "description": "demo",\n'
        '  "isActive": true,\n  "command": "__DEMO_MCP_BIN__",\n'
        '  "args": ["serve", "--data-dir", "__DEMO_MCP_DATA__"],\n'
        '  "env": {"GROOT_API_KEY": "__GROOT_API_KEY__", "SERVICE_KEY": "${SERVICE_KEY}"}\n}\n',
        encoding="utf-8",
    )
    (d / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: demo\n---\n\n目录: __DEMO_MCP_DATA__\n",
        encoding="utf-8",
    )
    (d / "skills" / "demo-skill" / "README.md").write_text("skill 说明\n", encoding="utf-8")
    return d


def _deploy(ws: Path, *args: str):
    return run_script("agent/deploy.sh", *args, cwd=ws)


def test_deploy_renders_mcp_agent_and_skills(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    target = fake_groot["agents"] / "demo-agent"
    agent_md = (target / "agent.md").read_text(encoding="utf-8")
    assert "链接模板: http://localhost:8080" in agent_md
    assert "__GROOT_URL__" in (ws / "agents" / "demo-agent" / "agent.md").read_text(encoding="utf-8")
    mcp = (target / "mcp" / "demo-mcp.json").read_text(encoding="utf-8")
    assert '"command": "/opt/demo-mcp"' in mcp
    assert '"--data-dir", "/opt/demo-data"' in mcp
    assert '"GROOT_API_KEY": "test-key"' in mcp
    assert "${SERVICE_KEY}" in mcp
    skill = (target / "skills" / "demo-skill" / "SKILL.md").read_text(encoding="utf-8")
    assert "目录: /opt/demo-data" in skill
    assert "__DEMO_MCP_DATA__" in (
        ws / "agents" / "demo-agent" / "skills" / "demo-skill" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "已部署 Agent: demo-agent" in result.stdout
    assert "重启 Groot" in result.stdout
    assert "curl -s http://localhost:8080/web/health" in result.stdout


def test_deploy_excludes_root_readme_but_keeps_skill_readme(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    agent = _make_agent(ws)
    (agent / ".DS_Store").write_text("junk\n", encoding="utf-8")
    (agent / ".gitkeep").write_text("", encoding="utf-8")
    (agent / "mcp" / ".DS_Store").write_text("junk\n", encoding="utf-8")
    (agent / "skills" / "demo-skill" / ".DS_Store").write_text("junk\n", encoding="utf-8")
    (agent / "skills" / "demo-skill" / ".gitkeep").write_text("", encoding="utf-8")
    assert _deploy(ws, "demo-agent").returncode == 0
    target = fake_groot["agents"] / "demo-agent"
    assert not (target / "README.md").exists()
    assert (target / "skills" / "demo-skill" / "README.md").is_file()
    assert not (target / ".DS_Store").exists()
    assert not (target / ".gitkeep").exists()
    assert not (target / "mcp" / ".DS_Store").exists()
    assert not (target / "skills" / "demo-skill" / ".DS_Store").exists()
    assert not (target / "skills" / "demo-skill" / ".gitkeep").exists()


def test_deploy_only_selected_agent(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, "agent-a")
    _make_agent(ws, "agent-b")
    result = _deploy(ws, "agent-b")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["agents"] / "agent-b" / "agent.md").is_file()
    assert not (fake_groot["agents"] / "agent-a").exists()


def test_deploy_all_when_no_targets(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, "agent-a")
    _make_agent(ws, "agent-b")
    result = _deploy(ws)
    assert result.returncode == 0, result.stderr
    assert (fake_groot["agents"] / "agent-a" / "agent.md").is_file()
    assert (fake_groot["agents"] / "agent-b" / "agent.md").is_file()


def test_deploy_missing_var_aborts_without_writes(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, extra_agent_md="缺失: __MISSING_VAR__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "未定义的配置变量: MISSING_VAR" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_empty_var_aborts(ws, fake_groot):
    _setup_ws(ws, fake_groot, 'EMPTY_VAR: ""\n')
    _make_agent(ws, extra_agent_md="空值: __EMPTY_VAR__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "配置变量为空: EMPTY_VAR" in result.stderr
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_preserves_ampersand(ws, fake_groot):
    _setup_ws(ws, fake_groot, 'DOC_URL: "https://example.com/x?a=1&b=2"\n')
    _make_agent(ws, extra_agent_md="下载: __DOC_URL__\n")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    text = (fake_groot["agents"] / "demo-agent" / "agent.md").read_text(encoding="utf-8")
    assert "https://example.com/x?a=1&b=2" in text


def test_deploy_dry_run_writes_nothing(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    for flag in ("--dry-run", "-n"):
        result = _deploy(ws, flag, "demo-agent")
        assert result.returncode == 0, result.stderr
        assert "[dry-run]" in result.stdout
    assert not (fake_groot["agents"] / "demo-agent").exists()


def test_deploy_unknown_target_errors(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    result = _deploy(ws, "no-such-agent")
    assert result.returncode != 0
    assert "未知目标: no-such-agent" in result.stderr


def test_deploy_missing_groot_home_errors(ws, fake_groot):
    missing = ws.parent / "missing-groot-home"
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {missing}\n"
        "GROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )
    _make_agent(ws)
    result = _deploy(ws, "demo-agent")
    assert result.returncode != 0
    assert "GROOT_HOME" in result.stderr
    assert "不存在" in result.stderr


def test_deploy_rejects_unsafe_target_names(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    outside = ws.parent / "evil"
    outside.mkdir()
    (outside / "agent.md").write_text("---\ndescription: evil\n---\n", encoding="utf-8")
    for bad in ("../evil", "foo/bar", "groot", "../", ""):
        result = _deploy(ws, bad)
        assert result.returncode != 0, bad
    assert not (fake_groot["agents"] / "evil").exists()
    assert not (fake_groot["agents"] / "foo").exists()


def test_deploy_ignores_stale_target_files(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    stale_dir = fake_groot["agents"] / "demo-agent" / "mcp"
    stale_dir.mkdir(parents=True)
    stale = stale_dir / "stale.json"
    stale.write_text('{"name":"stale","command":"__OLD_VAR__"}\n', encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert "http://localhost:8080" in (
        fake_groot["agents"] / "demo-agent" / "agent.md"
    ).read_text(encoding="utf-8")
    assert "__OLD_VAR__" in stale.read_text(encoding="utf-8")


def test_deploy_preserves_file_mode(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    os.chmod(ws / "agents" / "demo-agent" / "agent.md", 0o640)
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    mode = stat.S_IMODE((fake_groot["agents"] / "demo-agent" / "agent.md").stat().st_mode)
    assert mode == 0o640


def test_deploy_warns_stale_target_files(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws)
    dst = fake_groot["agents"] / "demo-agent"
    (dst / "mcp").mkdir(parents=True)
    (dst / "mcp" / "stale.json").write_text('{"name":"stale"}\n', encoding="utf-8")
    (dst / "skills" / "old-skill").mkdir(parents=True)
    (dst / "README.md").write_text("old\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert "旧文件" in result.stdout
    assert "stale.json" in result.stdout
    assert "old-skill" in result.stdout
    assert "README.md" in result.stdout


def test_deploy_aux_skill_files_copied_raw_without_render(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    agent = _make_agent(ws)
    s1 = agent / "skills" / "s1"
    s1.mkdir(parents=True)
    (s1 / "SKILL.md").write_text(
        "---\nname: s1\ndescription: demo\n---\n\n地址: __GROOT_URL__\n", encoding="utf-8"
    )
    (s1 / "notes.md").write_text("说明: __VAR_UNUSED__\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    target = fake_groot["agents"] / "demo-agent" / "skills" / "s1"
    assert "地址: http://localhost:8080" in (target / "SKILL.md").read_text(encoding="utf-8")
    assert (target / "notes.md").read_text(encoding="utf-8") == "说明: __VAR_UNUSED__\n"


def test_deploy_no_agents_reports_clear_error(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    result = _deploy(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stderr
    (ws / "agents").mkdir()
    result = _deploy(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stderr
    helper = ws / "agents" / "not-an-agent"
    helper.mkdir()
    (helper / "notes.txt").write_text("x\n", encoding="utf-8")
    result = _deploy(ws)
    assert result.returncode == 1
    assert "未发现 Agent" in result.stderr


def test_deploy_same_name_plugin_untouched(ws, fake_groot):
    _setup_ws(ws, fake_groot)
    _make_agent(ws, "demo-agent")
    plugin = ws / "plugins" / "demo-agent"
    plugin.mkdir(parents=True)
    (plugin / "README.md").write_text("plugin\n", encoding="utf-8")
    result = _deploy(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["agents"] / "demo-agent" / "agent.md").is_file()
    assert not (fake_groot["plugins"] / "demo-agent").exists()
