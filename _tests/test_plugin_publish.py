"""plugin/publish-plugin.sh：真实复制、排除规则、失败保护与 --all 预检。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import run_script


def _setup_ws(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: ""\n',
        encoding="utf-8",
    )


def _make_plugin(ws: Path, name: str) -> Path:
    d = ws / "plugins" / name
    (d / "app").mkdir(parents=True)
    (d / "app" / "__init__.py").write_text("", encoding="utf-8")
    (d / "app" / "main.py").write_text("async def handle():\n    return {}\n", encoding="utf-8")
    (d / "requirements.txt").write_text("# deps\n", encoding="utf-8")
    (d / "README.md").write_text("# doc\n", encoding="utf-8")
    (d / "config.example.yaml").write_text("key: v\n", encoding="utf-8")
    (d / "config.yaml").write_text("key: real\n", encoding="utf-8")
    (d / "models").mkdir()
    (d / "models" / "w.bin").write_bytes(b"weights")
    return d


def _publish(ws: Path, fake_skill_dir: Path, *args: str, env=None):
    return run_script("plugin/publish-plugin.sh", *args, cwd=ws, env=env, base_dir=fake_skill_dir)


def test_publishes_as_real_directory_and_excludes_readme_example(
    ws, fake_groot, fake_skill_dir
):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "demo")
    result = _publish(ws, fake_skill_dir, "demo")
    assert result.returncode == 0, result.stderr
    dst = fake_groot["plugins"] / "demo"
    assert dst.is_dir() and not dst.is_symlink()
    assert (dst / "app" / "main.py").is_file()
    assert (dst / "requirements.txt").is_file()
    assert (dst / "config.yaml").is_file()
    assert (dst / "models" / "w.bin").is_file()
    assert not (dst / "README.md").exists()
    assert not (dst / "config.example.yaml").exists()
    assert "重启 Groot" in result.stdout


def test_replaces_legacy_symlink(ws, fake_groot, fake_skill_dir, tmp_path):
    _setup_ws(ws, fake_groot)
    plugin = _make_plugin(ws, "demo")
    legacy = fake_groot["plugins"] / "demo"
    legacy.symlink_to(plugin, target_is_directory=True)
    result = _publish(ws, fake_skill_dir, "demo")
    assert result.returncode == 0, result.stderr
    assert legacy.is_dir() and not legacy.is_symlink()
    assert (legacy / "app" / "main.py").is_file()


def test_invalid_or_incomplete_plugin_rejected(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    plugin = _make_plugin(ws, "demo")
    (plugin / "requirements.txt").unlink()
    result = _publish(ws, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "不是有效插件" in result.stderr
    assert not (fake_groot["plugins"] / "demo").exists()


def test_publish_all_preflight_detects_normalized_collision(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "aa-bb")
    _make_plugin(ws, "aa_bb")
    result = _publish(ws, fake_skill_dir, "--all")
    assert result.returncode != 0
    assert "归一" in result.stderr
    assert not (fake_groot["plugins"] / "aa-bb").exists()
    assert not (fake_groot["plugins"] / "aa_bb").exists()


def test_publish_single_rejects_normalized_collision(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "foo-bar")
    _make_plugin(ws, "foo_bar")
    for name in ("foo-bar", "foo_bar"):
        result = _publish(ws, fake_skill_dir, name)
        assert result.returncode != 0, name
        assert "归一" in result.stderr, name
        assert not (fake_groot["plugins"] / "foo-bar").exists()
        assert not (fake_groot["plugins"] / "foo_bar").exists()


def test_publish_single_ignores_normalized_same_name_agent(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "foo-bar")
    agent_dir = ws / "agents" / "foo_bar"
    agent_dir.mkdir(parents=True)
    (agent_dir / "agent.md").write_text("---\ndescription: x\n---\n", encoding="utf-8")
    result = _publish(ws, fake_skill_dir, "foo-bar")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["plugins"] / "foo-bar" / "app" / "main.py").is_file()


def test_publish_all_skips_underscore_and_dot_dirs(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "good-one")
    (ws / "plugins" / "_scripts").mkdir()
    (ws / "plugins" / ".hidden").mkdir()
    result = _publish(ws, fake_skill_dir, "--all")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["plugins"] / "good-one" / "app" / "main.py").is_file()
    assert not (fake_groot["plugins"] / "_scripts").exists()
    assert not (fake_groot["plugins"] / ".hidden").exists()


def test_publish_all_without_plugins_dir_reports_no_plugins(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    result = _publish(ws, fake_skill_dir, "--all")
    assert result.returncode != 0
    out = result.stdout + result.stderr
    assert "未发现插件" in out or "没有插件" in out
    assert "No such file" not in result.stderr
    (ws / "plugins").mkdir()
    result = _publish(ws, fake_skill_dir, "--all")
    assert result.returncode != 0
    out = result.stdout + result.stderr
    assert "未发现插件" in out or "没有插件" in out


def test_publish_all_ignores_same_name_agent(ws, fake_groot, fake_skill_dir):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "demo")
    agent_dir = ws / "agents" / "demo"
    agent_dir.mkdir(parents=True)
    (agent_dir / "agent.md").write_text("---\ndescription: x\n---\n", encoding="utf-8")
    result = _publish(ws, fake_skill_dir, "--all")
    assert result.returncode == 0, result.stderr
    assert (fake_groot["plugins"] / "demo" / "app" / "main.py").is_file()
    assert (agent_dir / "agent.md").is_file()
    assert not (fake_groot["agents"] / "demo").exists()


def test_publish_failure_keeps_old_copy(ws, fake_groot, fake_skill_dir, tmp_path):
    _setup_ws(ws, fake_groot)
    _make_plugin(ws, "demo")
    old = fake_groot["plugins"] / "demo"
    (old / "app").mkdir(parents=True)
    (old / "app" / "main.py").write_text("OLD\n", encoding="utf-8")
    fail_bin = tmp_path / "fail-bin"
    fail_bin.mkdir()
    fake_rsync = fail_bin / "rsync"
    fake_rsync.write_text("#!/usr/bin/env bash\nexit 1\n", encoding="utf-8")
    fake_rsync.chmod(0o755)
    env = {"PATH": f"{fail_bin}:{os.environ['PATH']}"}
    result = _publish(ws, fake_skill_dir, "demo", env=env)
    assert result.returncode != 0
    assert (old / "app" / "main.py").read_text(encoding="utf-8") == "OLD\n"
    assert not list(fake_groot["plugins"].glob(".demo.*"))


def test_help(skill_dir):
    result = run_script("plugin/publish-plugin.sh", "--help", cwd=skill_dir)
    assert result.returncode == 0
    assert "--all" in result.stdout
