"""plugin/new-plugin.sh：建骨架、移入工作区 plugins/、复制到宿主、测试目录与 README。"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from conftest import run_script


def _env(fake_groot: dict[str, Path]) -> dict[str, str]:
    return {
        "PATH": f"{fake_groot['bin_dir']}:{os.environ['PATH']}",
        "FAKE_GROOT_HOME": str(fake_groot["groot_home"]),
        "FAKE_LOG": str(fake_groot["log"]),
    }


def _write_config(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: ""\n',
        encoding="utf-8",
    )


def _new(ws: Path, fake_groot, fake_skill_dir, *args: str, env=None):
    e = _env(fake_groot)
    if env:
        e.update(env)
    return run_script("plugin/new-plugin.sh", *args, cwd=ws, env=e, base_dir=fake_skill_dir)


def _fake_log(fake_groot) -> str:
    log = fake_groot["log"]
    return log.read_text(encoding="utf-8") if log.exists() else ""


def test_new_plugin_scaffolds_and_publishes(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    result = _new(ws, fake_groot, fake_skill_dir, "demo-one")
    assert result.returncode == 0, result.stderr
    src = ws / "plugins" / "demo-one"
    assert (src / "app" / "main.py").is_file()
    assert (src / "app" / "__init__.py").is_file()
    assert (src / "requirements.txt").is_file()
    readme = (src / "README.md").read_text(encoding="utf-8")
    assert readme.splitlines()[0] == "# demo-one"
    assert "<插件名>" not in readme
    host = fake_groot["plugins"] / "demo-one"
    assert host.is_dir() and not host.is_symlink()
    assert (host / "app" / "main.py").is_file()
    assert (ws / "_tests" / "demo-one").is_dir()
    assert (ws / "_tests" / ".venv" / "bin" / "python").is_file()
    assert "groot plugins create demo-one" in _fake_log(fake_groot)
    assert "./gd plugin dev demo-one" in result.stdout
    assert "http://localhost:8080/plugins/demo-one" in result.stdout
    for word in ("publish", "重启"):
        assert word in result.stdout


def test_rejects_invalid_name(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    for bad in ("Bad_Name", "-x", "healthz", "a b"):
        result = _new(ws, fake_groot, fake_skill_dir, bad)
        assert result.returncode != 0, bad
        assert "插件名" in result.stderr
        assert not (ws / "plugins" / bad).exists()
    assert "plugins create" not in _fake_log(fake_groot)


def test_rejects_existing_workspace_or_host_dir(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    (ws / "plugins" / "taken").mkdir(parents=True)
    result = _new(ws, fake_groot, fake_skill_dir, "taken")
    assert result.returncode != 0
    assert "已存在" in result.stderr
    (fake_groot["plugins"] / "hosted").mkdir(parents=True)
    result = _new(ws, fake_groot, fake_skill_dir, "hosted")
    assert result.returncode != 0
    assert "已存在" in result.stderr
    assert not (ws / "plugins" / "hosted").exists()


def test_rejects_normalized_duplicate_name(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    (ws / "plugins" / "foo_bar").mkdir(parents=True)
    result = _new(ws, fake_groot, fake_skill_dir, "foo-bar")
    assert result.returncode != 0
    assert "归一" in result.stderr or "重名" in result.stderr
    assert not (ws / "plugins" / "foo-bar").exists()
    assert "plugins create" not in _fake_log(fake_groot)


def test_requires_shared_venv_before_create(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    shutil.rmtree(fake_groot["plugins"] / ".venv")
    result = _new(ws, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "groot plugins init" in result.stderr
    assert "groot plugins create" not in _fake_log(fake_groot)
    assert not (ws / "plugins" / "demo").exists()


def test_create_failure_leaves_no_workspace_dir(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    result = _new(
        ws, fake_groot, fake_skill_dir, "willfail", env={"FAKE_GROOT_FAIL_CREATE": "1"}
    )
    assert result.returncode != 0
    assert not (ws / "plugins" / "willfail").exists()


def test_requires_workspace(ws, fake_groot, fake_skill_dir):
    outside = ws / "outside"
    outside.mkdir()
    result = _new(outside, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "工作区" in result.stderr


def test_help(skill_dir):
    result = run_script("plugin/new-plugin.sh", "--help", cwd=skill_dir)
    assert result.returncode == 0
    assert "<插件名>" in result.stdout
