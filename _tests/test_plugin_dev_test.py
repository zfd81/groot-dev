"""plugin/test.sh 与 plugin/sync-venv.sh：惰性测试环境准备、venv 同步与模板检查。"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from conftest import SKILL_DIR, run_script


def _write_config(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {fake_groot['groot_home']}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: ""\n',
        encoding="utf-8",
    )


def _env(fake_groot: dict[str, Path], **extra: str) -> dict[str, str]:
    env = {
        "PATH": f"{fake_groot['bin_dir']}:{os.environ['PATH']}",
        "FAKE_GROOT_HOME": str(fake_groot["groot_home"]),
        "FAKE_LOG": str(fake_groot["log"]),
    }
    env.update(extra)
    return env


def _test(ws, fake_groot, fake_skill_dir, *args: str, env: dict[str, str] | None = None):
    return run_script(
        "plugin/test.sh",
        *args,
        cwd=ws,
        env=env or _env(fake_groot),
        base_dir=fake_skill_dir,
    )


def _sync(ws, fake_groot, fake_skill_dir, *args: str, env: dict[str, str] | None = None):
    return run_script(
        "plugin/sync-venv.sh",
        *args,
        cwd=ws,
        env=env or _env(fake_groot),
        base_dir=fake_skill_dir,
    )


def test_test_sh_missing_shared_venv_guides_groot_plugins_init(
    ws, fake_groot, fake_skill_dir
):
    _write_config(ws, fake_groot)
    shutil.rmtree(fake_groot["plugins"] / ".venv")
    result = _test(ws, fake_groot, fake_skill_dir)
    assert result.returncode != 0
    assert "groot plugins init" in result.stderr


def test_test_sh_prepares_tests_scaffold_and_venv_lazily(
    ws, fake_groot, fake_skill_dir
):
    _write_config(ws, fake_groot)
    assert not (ws / "_tests").exists()
    result = _test(ws, fake_groot, fake_skill_dir, "-q")
    assert result.returncode == 0, result.stderr
    for name in ("conftest.py", "pytest.ini", "test_plugin_logging.py"):
        assert (ws / "_tests" / name).is_file(), name
    assert (ws / "_tests" / ".venv" / "bin" / "python").is_file()
    log = fake_groot["log"].read_text(encoding="utf-8")
    assert "-m pytest" in log
    assert "_tests" in log


def _install_stub_workspace_venv(ws: Path) -> Path:
    bin_dir = ws / "_tests" / ".venv" / "bin"
    bin_dir.mkdir(parents=True)
    python = bin_dir / "python"
    python.write_text(
        """#!/usr/bin/env bash
if [ -n "${FAKE_LOG:-}" ]; then printf 'test-venv-python %s\\n' "$*" >> "$FAKE_LOG"; fi
case "$*" in
  *"-c import pytest"*)
    case " ${FAKE_MISSING:-} " in *" pytest "*) exit 1 ;; esac
    exit 0
    ;;
  *"-c import httpx"*)
    case " ${FAKE_MISSING:-} " in *" httpx "*) exit 1 ;; esac
    exit 0
    ;;
  *"-m pip"*)
    exit 0
    ;;
esac
exit 0
""",
        encoding="utf-8",
    )
    python.chmod(0o755)
    return python


def test_test_sh_installs_missing_pytest_via_module_pip(
    ws, fake_groot, fake_skill_dir
):
    _write_config(ws, fake_groot)
    _install_stub_workspace_venv(ws)
    env = _env(fake_groot, FAKE_MISSING="pytest")
    result = _test(ws, fake_groot, fake_skill_dir, env=env)
    assert result.returncode == 0, result.stderr
    log = fake_groot["log"].read_text(encoding="utf-8")
    assert "-m pip install pytest" in log
    assert "venv-python -m pip install pytest" in log
    assert "venv-bin-pip" not in log
    assert "test-venv-python -m pytest" in log


def test_test_sh_default_targets_tests_dir(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _install_stub_workspace_venv(ws)
    result = _test(ws, fake_groot, fake_skill_dir)
    assert result.returncode == 0, result.stderr
    log = fake_groot["log"].read_text(encoding="utf-8").splitlines()
    assert log[-1].endswith("_tests")
    (ws / "_tests" / "t").mkdir(parents=True)
    result = _test(
        ws, fake_groot, fake_skill_dir, "_tests/t/test_main.py", "-v"
    )
    assert result.returncode == 0, result.stderr
    log = fake_groot["log"].read_text(encoding="utf-8").splitlines()
    assert log[-1].endswith("_tests/t/test_main.py -v")


def test_test_sh_option_values_not_treated_as_paths(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _install_stub_workspace_venv(ws)
    for args in (["-k", "foo"], ["-m", "slow"], ["--maxfail", "1"]):
        result = _test(ws, fake_groot, fake_skill_dir, *args)
        assert result.returncode == 0, result.stderr
        last = fake_groot["log"].read_text(encoding="utf-8").splitlines()[-1]
        assert "-c " in last and "pytest.ini" in last
        assert f"{ws}/_tests" in last or "/_tests " in last + " ", last
        for arg in args:
            assert arg in last


def test_plugin_test_help(skill_dir):
    result = run_script("plugin/test.sh", "--help", cwd=skill_dir)
    assert result.returncode == 0
    assert "用法" in result.stdout


def test_sync_venv_help(skill_dir):
    result = run_script("plugin/sync-venv.sh", "--help", cwd=skill_dir)
    assert result.returncode == 0
    assert "用法" in result.stdout


def test_sync_venv_rejects_arguments(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    result = _sync(ws, fake_groot, fake_skill_dir, "unexpected")
    assert result.returncode != 0
    assert "未知参数" in result.stderr


def test_sync_venv_recopies_test_env(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    first = _sync(ws, fake_groot, fake_skill_dir)
    assert first.returncode == 0, first.stderr
    assert "_tests/.venv" in first.stdout
    assert (ws / "_tests" / ".venv" / "bin" / "python").is_file()
    marker = fake_groot["plugins"] / ".venv" / "NEW_DEP_MARKER"
    marker.write_text("1", encoding="utf-8")
    assert not (ws / "_tests" / ".venv" / "NEW_DEP_MARKER").exists()
    result = _sync(ws, fake_groot, fake_skill_dir)
    assert result.returncode == 0, result.stderr
    assert (ws / "_tests" / ".venv" / "NEW_DEP_MARKER").exists()


def test_sync_venv_failure_keeps_old_venv(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    first = _sync(ws, fake_groot, fake_skill_dir)
    assert first.returncode == 0, first.stderr
    old_marker = ws / "_tests" / ".venv" / "OLD_MARKER"
    old_marker.write_text("old", encoding="utf-8")
    env = _env(fake_groot, FAKE_VENV_MISSING="httpx", FAKE_PIP_FAIL="1")
    result = _sync(ws, fake_groot, fake_skill_dir, env=env)
    assert result.returncode != 0
    assert old_marker.is_file()


def test_sync_venv_pip_failure_leaves_no_venv(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    env = _env(fake_groot, FAKE_VENV_MISSING="pytest", FAKE_PIP_FAIL="1")
    result = _sync(ws, fake_groot, fake_skill_dir, env=env)
    assert result.returncode != 0
    assert "install" in result.stderr or "安装" in result.stderr
    assert not (ws / "_tests" / ".venv").exists()


def test_sync_venv_missing_venv_python_fails_cleanly(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    (fake_groot["plugins"] / ".venv" / "bin" / "python").unlink()
    result = _sync(ws, fake_groot, fake_skill_dir)
    assert result.returncode != 0
    assert "python" in result.stderr
    assert not (ws / "_tests" / ".venv").exists()


def test_plugin_readme_template_uses_merged_layout_paths():
    text = (
        SKILL_DIR / "templates" / "plugin" / "plugin-readme.md"
    ).read_text(encoding="utf-8")
    assert "-r plugins/<插件名>/requirements.txt" in text
    assert "$GROOT_URL/plugins/<插件名>" in text
    assert "./gd plugin publish <插件名>" in text
    assert "./gd plugin dev <插件名>" in text
    for old in ("gplugins.yaml", "GROOT_BASE_URL", "./gp "):
        assert old not in text, old
    assert "-r <插件名>/requirements.txt" not in text


def _run_logging_template(tmp_path: Path, plugin_source: str) -> int:
    base = tmp_path / "logcheck"
    shutil.rmtree(base, ignore_errors=True)
    (base / "_tests").mkdir(parents=True)
    tpl = SKILL_DIR / "templates" / "plugin" / "test_plugin_logging.py"
    shutil.copy(tpl, base / "_tests" / "test_plugin_logging.py")
    plugin = base / "plugins" / "demo" / "app"
    plugin.mkdir(parents=True)
    (plugin / "__init__.py").write_text("", encoding="utf-8")
    (plugin / "main.py").write_text(plugin_source, encoding="utf-8")
    proc = subprocess.run(
        ["python3", "-m", "pytest", "_tests/test_plugin_logging.py", "-q"],
        cwd=base,
        capture_output=True,
        text=True,
    )
    return proc.returncode


def test_plugin_logging_template_rejects_logging_module_and_print(tmp_path):
    bad_cases = [
        "import logging\n\ndef handle():\n    logging.info('x')\n",
        "import logging as lg\n\ndef handle():\n    lg.warning('x')\n",
        "from logging import info\n\ndef handle():\n    info('x')\n",
        "def handle():\n    print('x')\n",
    ]
    for source in bad_cases:
        assert _run_logging_template(tmp_path, source) != 0, source
    good = (
        "from groot_plugin_sdk import get_logger\n"
        "log = get_logger(__name__)\n"
        "def handle():\n    log.info('ok')\n"
    )
    assert _run_logging_template(tmp_path, good) == 0


def test_conftest_template_sdk_dir_uses_numeric_version_order(tmp_path, monkeypatch):
    monkeypatch.delenv("GROOT_DEV_WORKSPACE", raising=False)
    ws = tmp_path / "ws"
    (ws / "_tests").mkdir(parents=True)
    (ws / ".groot-dev.yaml").write_text(
        f"GROOT_HOME: {tmp_path / 'groot'}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: ""\n',
        encoding="utf-8",
    )
    sdk_root = tmp_path / "groot" / "plugins" / ".sdk"
    for version in ("1.9.0", "1.10.0"):
        d = sdk_root / version / "groot_plugin_sdk"
        d.mkdir(parents=True)
        (d / "launcher.py").write_text("", encoding="utf-8")
    source = (
        SKILL_DIR / "templates" / "plugin" / "conftest.py"
    ).read_text(encoding="utf-8")
    prefix = source.split("_SDK = _sdk_dir()")[0]
    ns = {"__file__": str(ws / "_tests" / "conftest.py"), "__name__": "tpl_conftest"}
    exec(compile(prefix, str(ws / "_tests" / "conftest.py"), "exec"), ns)
    chosen = ns["_sdk_dir"]()
    assert chosen.name == "1.10.0", chosen


def _make_plugin(ws: Path, name: str) -> Path:
    d = ws / "plugins" / name
    (d / "app").mkdir(parents=True)
    (d / "app" / "__init__.py").write_text("", encoding="utf-8")
    (d / "app" / "main.py").write_text("", encoding="utf-8")
    return d


def _dev(ws, fake_groot, fake_skill_dir, *args: str, env: dict[str, str] | None = None):
    return run_script(
        "plugin/dev.sh",
        *args,
        cwd=ws,
        env=env or _env(fake_groot),
        base_dir=fake_skill_dir,
    )


def test_dev_help_lists_log_options(skill_dir):
    result = run_script("plugin/dev.sh", "--help", cwd=skill_dir)
    assert result.returncode == 0
    for option in ("--log-level", "--log-levels", "--log-format"):
        assert option in result.stdout


def test_dev_rejects_unknown_log_level(ws, fake_groot, fake_skill_dir):
    result = _dev(ws, fake_groot, fake_skill_dir, "does-not-exist", "--log-level", "verbose")
    assert result.returncode == 2
    assert "--log-level" in result.stderr


def test_dev_rejects_unknown_log_format(ws, fake_groot, fake_skill_dir):
    result = _dev(ws, fake_groot, fake_skill_dir, "does-not-exist", "--log-format", "xml")
    assert result.returncode == 2
    assert "--log-format" in result.stderr


def test_dev_rejects_invalid_log_levels_json(ws, fake_groot, fake_skill_dir):
    result = _dev(
        ws, fake_groot, fake_skill_dir, "does-not-exist", "--log-levels", '{"demo":debug}'
    )
    assert result.returncode == 2
    assert "--log-levels" in result.stderr


def test_dev_missing_workspace_or_plugin_errors(ws, fake_groot, fake_skill_dir):
    result = _dev(ws, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "工作区" in result.stderr
    _write_config(ws, fake_groot)
    result = _dev(ws, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "app/main.py" in result.stderr


def test_dev_missing_sdk_errors(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    _make_plugin(ws, "demo")
    shutil.rmtree(fake_groot["plugins"] / ".sdk")
    result = _dev(ws, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "SDK" in result.stderr


def test_dev_resolves_plugin_relative_to_workspace(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    # 旧平铺布局 ws/demo 不再被识别为插件。
    old = ws / "demo" / "app"
    old.mkdir(parents=True)
    (old / "__init__.py").write_text("", encoding="utf-8")
    (old / "main.py").write_text("", encoding="utf-8")
    result = _dev(ws, fake_groot, fake_skill_dir, "demo")
    assert result.returncode != 0
    assert "app/main.py" in result.stderr

    plugin = _make_plugin(ws, "demo")
    sub = ws / "nested" / "dir"
    sub.mkdir(parents=True)
    python_bin = fake_groot["plugins"] / ".venv" / "bin" / "python"
    python_bin.write_text(
        """#!/usr/bin/env bash
set -u
if [ -n "${FAKE_LOG:-}" ]; then
  link_target="$(cd "$PWD/${FAKE_LINK_NAME:?}" 2>/dev/null && pwd -P || true)"
  printf 'venv-python PYTHONPATH=%s LOG=%s LEVELS=%s FORMAT=%s ARGS=%s LINK=%s\\n' "${PYTHONPATH:-}" "${GROOT_PLUGIN_LOG_LEVEL:-}" "${GROOT_PLUGIN_LOG_LEVELS:-}" "${GROOT_PLUGIN_LOG_FORMAT:-}" "$*" "$link_target" >> "$FAKE_LOG"
fi
exit 0
""",
        encoding="utf-8",
    )
    env = _env(fake_groot, FAKE_LINK_NAME="demo")
    result = _dev(
        sub,
        fake_groot,
        fake_skill_dir,
        "demo",
        "--log-level",
        "debug",
        "--log-format",
        "json",
        env=env,
    )
    assert result.returncode == 0, result.stderr
    log = fake_groot["log"].read_text(encoding="utf-8")
    assert "groot_plugin_sdk.launcher --dev --only demo" in log
    assert "LOG=debug" in log
    assert "FORMAT=json" in log
    assert ".sdk/1.1.0" in log
    assert f"LINK={plugin.resolve()}" in log


def test_dev_rejects_invalid_names_and_traversal(ws, fake_groot, fake_skill_dir):
    _write_config(ws, fake_groot)
    for bad in ("../x", "Bad_Name", "healthz", "a/b"):
        result = _dev(ws, fake_groot, fake_skill_dir, bad)
        assert result.returncode != 0, bad
        assert "插件名" in result.stderr, bad
