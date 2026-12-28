"""agent/new-agent.sh：Agent 骨架生成与命名校验。"""

from __future__ import annotations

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


def _setup_ws(ws: Path) -> None:
    (ws / ".groot-dev.yaml").write_text(
        "GROOT_HOME: ~/.groot\nGROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )


def _new(ws: Path, *args: str):
    return run_script("agent/new-agent.sh", *args, cwd=ws)


def test_new_creates_skeleton(ws: Path) -> None:
    _setup_ws(ws)
    result = _new(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    agent = ws / "agents" / "demo-agent"
    assert (agent / "agent.md").is_file()
    assert (agent / "README.md").is_file()
    assert (agent / "mcp").is_dir()
    assert (agent / "skills").is_dir()
    assert not (ws / "demo-agent").exists()
    agent_md = (agent / "agent.md").read_text(encoding="utf-8")
    assert agent_md.startswith("---\n")
    assert "description:" in agent_md
    assert "demo-agent" in agent_md
    assert "@AGENT_NAME@" not in agent_md
    readme = (agent / "README.md").read_text(encoding="utf-8")
    assert "demo-agent" in readme
    assert "@AGENT_NAME@" not in readme
    assert ".groot-dev.yaml" in readme
    for section in README_SECTIONS:
        assert section in readme, section
    for stale in (".groot-agent.yaml", "gen-skills", "apis/"):
        assert stale not in readme
    for command in ("./gd agent check", "./gd agent deploy", "./gd agent smoke", "./gd env"):
        assert command in readme
    assert "./gd agent env" not in readme
    assert "./gd agent check demo-agent" in result.stdout


@pytest.mark.parametrize("name", ["1abc", "groot", "has.dot", "a" * 32, "中文名", "a b"])
def test_new_rejects_invalid_names(ws: Path, name: str) -> None:
    _setup_ws(ws)
    result = _new(ws, name)
    assert result.returncode != 0
    assert "错误" in result.stderr
    assert not (ws / "agents" / name).exists()


def test_new_rejects_existing_dir(ws: Path) -> None:
    _setup_ws(ws)
    existing = ws / "agents" / "demo-agent"
    existing.mkdir(parents=True)
    (existing / "keep.txt").write_text("keep", encoding="utf-8")
    result = _new(ws, "demo-agent")
    assert result.returncode != 0
    assert "已存在" in result.stderr
    assert (existing / "keep.txt").read_text(encoding="utf-8") == "keep"
    assert not (existing / "agent.md").exists()


def test_new_accepts_max_length_and_uppercase(ws: Path) -> None:
    _setup_ws(ws)
    name = "A" + "a" * 30
    result = _new(ws, name)
    assert result.returncode == 0, result.stderr
    assert (ws / "agents" / name / "agent.md").is_file()


def test_new_rejects_groot_name(ws: Path) -> None:
    _setup_ws(ws)
    result = _new(ws, "groot")
    assert result.returncode != 0
    assert "错误" in result.stderr
    assert "groot 是平台保留名" in result.stderr
    assert not (ws / "agents" / "groot").exists()


def test_new_allows_same_name_as_plugin(ws: Path) -> None:
    _setup_ws(ws)
    (ws / "plugins" / "demo-agent").mkdir(parents=True)
    result = _new(ws, "demo-agent")
    assert result.returncode == 0, result.stderr
    assert (ws / "agents" / "demo-agent" / "agent.md").is_file()


def test_new_rejects_existing_non_agent_dir_and_ignores_it_for_others(ws: Path) -> None:
    _setup_ws(ws)
    notes = ws / "agents" / "notes"
    notes.mkdir(parents=True)
    assert not (notes / "agent.md").exists()
    result = _new(ws, "notes")
    assert result.returncode != 0
    assert "已存在" in result.stderr
    assert not (notes / "agent.md").exists()
    other = _new(ws, "demo-agent")
    assert other.returncode == 0, other.stderr
    assert (ws / "agents" / "demo-agent" / "agent.md").is_file()
    assert list(notes.iterdir()) == []


def test_new_rejects_existing_host_agent_dir(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\nGROOT_URL: http://localhost:8080\n",
        encoding="utf-8",
    )
    host_agent = fake_groot["agents"] / "demo-agent"
    host_agent.mkdir(parents=True, exist_ok=True)
    (host_agent / "agent.md").write_text("keep\n", encoding="utf-8")
    result = _new(ws, "demo-agent")
    assert result.returncode != 0
    assert "宿主" in result.stderr
    assert not (ws / "agents" / "demo-agent").exists()
    assert (host_agent / "agent.md").read_text(encoding="utf-8") == "keep\n"
