"""templates/gd：入口命令解析技能目录并分发 plugin/agent/env 子命令。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from conftest import run_script


def _stub(path: Path, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "#!/usr/bin/env bash\nprintf '%s\\n' \"stub:" + name + ":$*\"\n",
        encoding="utf-8",
    )
    path.chmod(0o755)


def _gd_env(fake_groot: dict[str, Path], home: Path, **extra: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in ("GROOT_DEV_SKILL", "GROOT_DEV_WORKSPACE", "GROOT_URL", "GROOT_API_KEY"):
        env.pop(key, None)
    env["HOME"] = str(home)
    env["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    env["PATH"] = f"{fake_groot['bin_dir']}:{env.get('PATH', '')}"
    env.update(extra)
    return env


PLUGIN_SCRIPTS = [
    "new-plugin.sh",
    "dev.sh",
    "test.sh",
    "publish-plugin.sh",
    "remove-plugin.sh",
    "sync-groot-source.sh",
    "sync-venv.sh",
]
AGENT_SCRIPTS = ["new-agent.sh", "check.sh", "deploy.sh", "smoke.sh", "remove-agent.sh"]


def _setup(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> tuple[Path, Path]:
    result = run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        "--skill-dir", str(fake_skill_dir),
        cwd=ws,
        env=_gd_env(fake_groot, tmp_path / "home_unused"),
        base_dir=fake_skill_dir,
    )
    assert result.returncode == 0, result.stderr
    for name in PLUGIN_SCRIPTS:
        _stub(fake_skill_dir / "scripts" / "plugin" / name, name)
    for name in AGENT_SCRIPTS:
        _stub(fake_skill_dir / "scripts" / "agent" / name, name)
    _stub(fake_skill_dir / "scripts" / "env.sh", "env.sh")
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    return ws, home


def _run_gd(ws: Path, fake_groot: dict[str, Path], home: Path, *args: str, cwd: Path | None = None):
    return subprocess.run(
        [str(ws / "gd"), *args],
        cwd=str(cwd or ws),
        env=_gd_env(fake_groot, home),
        capture_output=True,
        text=True,
    )


def test_gd_no_args_prints_usage_exit_0(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    r = _run_gd(ws, fake_groot, home)
    assert r.returncode == 0, r.stderr
    assert "用法" in r.stdout


def test_gd_help_exits_0(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    for flag in ("help", "-h", "--help"):
        r = _run_gd(ws, fake_groot, home, flag)
        assert r.returncode == 0, r.stderr
        assert "用法" in r.stdout


def test_gd_plugin_and_agent_group_without_subcommand_print_usage(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    for group in ("plugin", "agent"):
        r = _run_gd(ws, fake_groot, home, group)
        assert r.returncode == 0, r.stderr
        assert "用法" in r.stdout
        assert group in r.stdout


def test_gd_unknown_command_exits_1(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    r = _run_gd(ws, fake_groot, home, "bogus")
    assert r.returncode == 1
    assert "未知" in r.stderr
    for group in ("plugin", "agent"):
        r = _run_gd(ws, fake_groot, home, group, "bogus")
        assert r.returncode == 1, group
        assert "未知" in r.stderr, group


def test_gd_dispatches_plugin_commands(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    cases = [
        (("plugin", "new", "abc"), "stub:new-plugin.sh:abc"),
        (("plugin", "create", "abc"), "stub:new-plugin.sh:abc"),
        (("plugin", "dev", "abc", "--log-level", "DEBUG"), "stub:dev.sh:abc --log-level DEBUG"),
        (("plugin", "test", "-q"), "stub:test.sh:-q"),
        (("plugin", "publish", "--all"), "stub:publish-plugin.sh:--all"),
        (("plugin", "remove", "abc", "--yes"), "stub:remove-plugin.sh:abc --yes"),
        (("plugin", "spull"), "stub:sync-groot-source.sh:"),
        (("plugin", "sync-venv"), "stub:sync-venv.sh:"),
    ]
    for args, expected in cases:
        r = _run_gd(ws, fake_groot, home, *args)
        assert r.returncode == 0, (args, r.stderr)
        assert r.stdout.strip() == expected, args


def test_gd_dispatches_agent_commands(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    cases = [
        (("agent", "new", "abc"), "stub:new-agent.sh:abc"),
        (("agent", "check", "abc"), "stub:check.sh:abc"),
        (("agent", "deploy", "--dry-run", "abc"), "stub:deploy.sh:--dry-run abc"),
        (("agent", "smoke", "demo"), "stub:smoke.sh:demo"),
        (("agent", "remove", "abc", "--yes"), "stub:remove-agent.sh:abc --yes"),
    ]
    for args, expected in cases:
        r = _run_gd(ws, fake_groot, home, *args)
        assert r.returncode == 0, (args, r.stderr)
        assert r.stdout.strip() == expected, args


def test_gd_env_dispatches_to_env_sh(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    r = _run_gd(ws, fake_groot, home, "env")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "stub:env.sh:"


def test_gd_from_subdirectory_finds_workspace(
    ws: Path, tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    sub = ws / "plugins"
    sub.mkdir()
    (fake_skill_dir / "scripts" / "plugin" / "new-plugin.sh").write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"\n'
        '. "$script_dir/../_common.sh"\n'
        "printf 'ws=%s\\nargs=%s\\n' \"$workspace_root\" \"$*\"\n",
        encoding="utf-8",
    )
    r = subprocess.run(
        ["../gd", "plugin", "new", "x"],
        cwd=str(sub),
        env=_gd_env(fake_groot, home),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    lines = r.stdout.strip().splitlines()
    assert lines[0] == f"ws={ws.resolve()}"
    assert lines[1] == "args=x"


def test_gd_works_from_path_with_spaces(
    tmp_path: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    ws = tmp_path / "my ws"
    ws.mkdir()
    ws, home = _setup(ws, tmp_path, fake_groot, fake_skill_dir)
    r = _run_gd(ws, fake_groot, home, "plugin", "new", "abc")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "stub:new-plugin.sh:abc"
    r = _run_gd(ws, fake_groot, home, "env")
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "stub:env.sh:"
