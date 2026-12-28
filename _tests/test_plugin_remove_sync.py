"""plugin/remove-plugin.sh 与 plugin/sync-groot-source.sh。"""

from __future__ import annotations

import os
from pathlib import Path

from conftest import run_script


def _write_config(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: ""\n',
        encoding="utf-8",
    )


def _make_plugin(ws: Path, name: str) -> None:
    (ws / "plugins" / name / "app").mkdir(parents=True)
    (ws / "plugins" / name / "app" / "__init__.py").write_text("", encoding="utf-8")
    (ws / "plugins" / name / "app" / "main.py").write_text("", encoding="utf-8")
    (ws / "plugins" / name / "requirements.txt").write_text("", encoding="utf-8")


def _remove(ws, fake_skill_dir, *args: str):
    return run_script(
        "plugin/remove-plugin.sh", *args, cwd=ws, base_dir=fake_skill_dir
    )


def test_remove_dry_run_lists_paths_and_keeps_everything(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _make_plugin(ws, "demo")
    (fake_groot["plugins"] / "demo").mkdir()
    (ws / "_tests" / "demo").mkdir(parents=True)
    result = _remove(ws, fake_skill_dir, "demo")
    assert result.returncode == 0, result.stderr
    assert (ws / "plugins" / "demo").exists()
    assert (fake_groot["plugins"] / "demo").exists()
    assert (ws / "_tests" / "demo").exists()
    assert str(ws / "plugins" / "demo") in result.stdout
    assert str(fake_groot["plugins"] / "demo") in result.stdout
    assert str(ws / "_tests" / "demo") in result.stdout
    assert "plugin.yaml" in result.stdout
    assert "重启 Groot" in result.stdout


def test_remove_yes_deletes_all_three_and_handles_missing(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _make_plugin(ws, "demo")
    (fake_groot["plugins"] / "demo").mkdir()
    (ws / "_tests" / "demo").mkdir(parents=True)
    result = _remove(ws, fake_skill_dir, "demo", "--yes")
    assert result.returncode == 0, result.stderr
    assert not (ws / "plugins" / "demo").exists()
    assert not (fake_groot["plugins"] / "demo").exists()
    assert not (ws / "_tests" / "demo").exists()
    again = _remove(ws, fake_skill_dir, "demo", "--yes")
    assert again.returncode == 0, again.stderr
    assert "不存在" in again.stdout or "跳过" in again.stdout


def test_remove_does_not_touch_plugin_yaml(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _make_plugin(ws, "demo")
    yaml_file = fake_groot["plugins"] / "plugin.yaml"
    original = "# 注释\npermission:\n  demo: chat\n  other: status\n"
    yaml_file.write_text(original, encoding="utf-8")
    result = _remove(ws, fake_skill_dir, "demo", "--yes")
    assert result.returncode == 0, result.stderr
    assert yaml_file.read_text(encoding="utf-8") == original


def test_remove_rejects_invalid_name_and_healthz(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    for bad in ("Bad_Name", "healthz"):
        result = _remove(ws, fake_skill_dir, bad, "--yes")
        assert result.returncode == 1, bad
        assert "插件名" in result.stderr, bad
        assert not (ws / "plugins" / bad).exists()
    for unknown in ("-x", "--bogus"):
        result = _remove(ws, fake_skill_dir, unknown)
        assert result.returncode == 2, unknown
        assert "未知参数" in result.stderr, unknown


def _write_fake_git(bin_dir: Path, log: Path) -> None:
    script = """#!/usr/bin/env bash
printf 'git %s\\n' "$*" >> "$FAKE_LOG"
case "$1" in
  clone)
    if [ -n "${FAKE_GIT_FAIL_CLONE:-}" ]; then exit 1; fi
    target="${@: -1}"
    mkdir -p "$target/docs" "$target/.git"
    printf 'doc\\n' > "$target/docs/x.md"
    printf 'module groot\\n' > "$target/go.mod"
    exit 0
    ;;
  -C)
    if [ "$3" = "archive" ]; then
      cd "$2" || exit 1
      tar -cf - docs/x.md go.mod
      exit 0
    fi
    if [ "$3" = "log" ]; then
      echo "abc123 fake commit"
      exit 0
    fi
    ;;
esac
exit 0
"""
    git = bin_dir / "git"
    git.write_text(script, encoding="utf-8")
    git.chmod(0o755)
    sleep = bin_dir / "sleep"
    sleep.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
    sleep.chmod(0o755)


def test_sync_rejects_arguments(skill_dir, tmp_path):
    result = run_script("plugin/sync-groot-source.sh", "extra", cwd=tmp_path)
    assert result.returncode == 1
    assert "不接受参数" in result.stderr


def test_sync_clones_github_master_and_excludes_git(tmp_path):
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    log = tmp_path / "git.log"
    _write_fake_git(fake_bin, log)
    cache_home = tmp_path / "cache"
    env = {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "XDG_CACHE_HOME": str(cache_home),
        "FAKE_LOG": str(log),
    }
    result = run_script("plugin/sync-groot-source.sh", cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    git_log = log.read_text(encoding="utf-8")
    assert "https://github.com/zfd81/groot.git" in git_log
    assert "--branch master" in git_log
    assert "--depth 1" in git_log
    assert "--single-branch" in git_log
    assert "archive" in git_log
    cache = cache_home / "groot-dev" / "groot-src"
    assert str(cache) in result.stdout
    assert (cache / "docs" / "x.md").is_file()
    assert not (cache / ".git").exists()


def test_sync_replaces_existing_cache_and_cleans_stage(tmp_path):
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    log = tmp_path / "git.log"
    _write_fake_git(fake_bin, log)
    cache_home = tmp_path / "cache"
    cache = cache_home / "groot-dev" / "groot-src"
    cache.mkdir(parents=True)
    (cache / "old.txt").write_text("old\n", encoding="utf-8")
    env = {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "XDG_CACHE_HOME": str(cache_home),
        "FAKE_LOG": str(log),
    }
    result = run_script("plugin/sync-groot-source.sh", cwd=tmp_path, env=env)
    assert result.returncode == 0, result.stderr
    assert (cache / "docs" / "x.md").is_file()
    assert not (cache / "old.txt").exists()
    assert not list(cache.parent.glob(".groot-src.*"))


def test_sync_failure_keeps_existing_cache(tmp_path):
    fake_bin = tmp_path / "fake-bin"
    fake_bin.mkdir()
    log = tmp_path / "git.log"
    _write_fake_git(fake_bin, log)
    cache_home = tmp_path / "cache"
    cache = cache_home / "groot-dev" / "groot-src"
    cache.mkdir(parents=True)
    (cache / "keep.txt").write_text("keep", encoding="utf-8")
    env = {
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "XDG_CACHE_HOME": str(cache_home),
        "FAKE_LOG": str(log),
        "FAKE_GIT_FAIL_CLONE": "1",
    }
    result = run_script("plugin/sync-groot-source.sh", cwd=tmp_path, env=env)
    assert result.returncode != 0
    assert (cache / "keep.txt").read_text(encoding="utf-8") == "keep"
    assert log.read_text(encoding="utf-8").count("clone") == 3


def test_help(skill_dir, tmp_path):
    for script in ("plugin/remove-plugin.sh", "plugin/sync-groot-source.sh"):
        result = run_script(script, "--help", cwd=tmp_path)
        assert result.returncode == 0, script
        assert "用法" in result.stdout, script
