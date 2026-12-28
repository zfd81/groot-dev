"""agent/remove-agent.sh：默认只打印，--yes 才删除；不触碰 plugins/。"""

from __future__ import annotations

from pathlib import Path

import pytest

from conftest import run_script


def _setup(ws: Path, fake_groot: dict[str, Path], name: str = "demo-agent") -> Path:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:9900\n",
        encoding="utf-8",
    )
    agent = ws / "agents" / name
    (agent / "mcp").mkdir(parents=True)
    (agent / "agent.md").write_text("---\ndescription: demo\n---\n", encoding="utf-8")
    runtime = fake_groot["agents"] / name
    runtime.mkdir(parents=True)
    (runtime / "agent.md").write_text("deployed", encoding="utf-8")
    return agent


def _remove(ws: Path, *args: str):
    return run_script("agent/remove-agent.sh", *args, cwd=ws)


def test_remove_default_only_prints(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    result = _remove(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    runtime = fake_groot["agents"] / "demo-agent"
    assert str(agent) in result.stdout
    assert str(runtime) in result.stdout
    assert "--yes" in result.stdout
    assert agent.is_dir()
    assert runtime.is_dir()


def test_remove_yes_deletes_workspace_and_runtime(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    other = ws / "agents" / "other-agent"
    other.mkdir()
    (other / "agent.md").write_text("---\ndescription: other\n---\n", encoding="utf-8")
    result = _remove(ws, "demo-agent", "--yes")
    assert result.returncode == 0, result.stderr
    assert not agent.exists()
    assert not (fake_groot["agents"] / "demo-agent").exists()
    assert (other / "agent.md").is_file()
    assert "重启 Groot" in result.stdout


def test_remove_missing_runtime_ok(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    runtime = fake_groot["agents"] / "demo-agent"
    for f in runtime.iterdir():
        f.unlink()
    runtime.rmdir()
    result = _remove(ws, "demo-agent", "--yes")
    assert result.returncode == 0, result.stderr
    assert not agent.exists()


def test_remove_rejects_non_agent_dir(ws: Path, fake_groot):
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:9900\n",
        encoding="utf-8",
    )
    other = ws / "agents" / "notes"
    other.mkdir(parents=True)
    (other / "keep.txt").write_text("keep", encoding="utf-8")
    result = _remove(ws, "notes", "--yes")
    assert result.returncode != 0
    assert "不是 Agent 目录" in result.stderr
    assert (other / "keep.txt").is_file()


@pytest.mark.parametrize(
    ("name", "expected"),
    [("groot", "保留名"), ("bad.name", "不符合命名规则"), ("1abc", "不符合命名规则")],
)
def test_remove_rejects_invalid_or_groot_name(ws: Path, fake_groot, name, expected):
    _setup(ws, fake_groot)
    result = _remove(ws, name, "--yes")
    assert result.returncode != 0
    assert expected in result.stderr
    assert (fake_groot["agents"] / "demo-agent").is_dir()


def test_remove_unknown_option_errors(ws: Path, fake_groot):
    _setup(ws, fake_groot)
    result = _remove(ws, "demo-agent", "--bogus")
    assert result.returncode == 2


def test_remove_does_not_touch_same_name_plugin(ws: Path, fake_groot):
    agent = _setup(ws, fake_groot)
    plugin = ws / "plugins" / "demo-agent"
    (plugin / "app").mkdir(parents=True)
    (plugin / "requirements.txt").write_text("", encoding="utf-8")
    host_plugin = fake_groot["plugins"] / "demo-agent"
    host_plugin.mkdir(parents=True)
    result = _remove(ws, "demo-agent", "--yes")
    assert result.returncode == 0, result.stderr
    assert not agent.exists()
    assert not (fake_groot["agents"] / "demo-agent").exists()
    assert (plugin / "requirements.txt").is_file()
    assert host_plugin.is_dir()
