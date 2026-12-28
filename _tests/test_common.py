"""_common.sh 与 env.sh：工作区发现与扁平 YAML 配置解析。"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
from pathlib import Path


def _bash(skill_dir: Path, cwd: Path, code: str, env: dict[str, str] | None = None):
    script = f'. "{skill_dir}/scripts/_common.sh"\n{code}\n'
    full_env = os.environ.copy()
    full_env.pop("GROOT_DEV_WORKSPACE", None)
    full_env.pop("GROOT_DEV_SKILL", None)
    full_env.pop("GROOT_URL", None)
    full_env.pop("GROOT_API_KEY", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        ["bash", "-c", script],
        cwd=str(cwd),
        env=full_env,
        capture_output=True,
        text=True,
    )


def _write_config(ws: Path, text: str) -> None:
    (ws / ".groot-dev.yaml").write_text(text, encoding="utf-8")


def _basic_config(groot_home: str = "~/.groot") -> str:
    return (
        f"GROOT_HOME: {groot_home}\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "secret"\n'
    )


def test_finds_workspace_upward(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "a" / "b" / "c"
    ws.mkdir(parents=True)
    _write_config(ws, _basic_config())
    deep = ws / "d" / "e"
    deep.mkdir(parents=True)
    result = _bash(skill_dir, deep, 'printf "%s" "$workspace_root"')
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout).resolve() == ws.resolve()


def test_workspace_env_overrides(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config())
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    result = _bash(
        skill_dir, elsewhere, 'printf "%s" "$workspace_root"',
        {"GROOT_DEV_WORKSPACE": str(ws)},
    )
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout).resolve() == ws.resolve()


def test_workspace_env_without_config_errors_clearly(skill_dir: Path, tmp_path: Path) -> None:
    empty = tmp_path / "empty-ws"
    empty.mkdir()
    result = _bash(skill_dir, tmp_path, "true", {"GROOT_DEV_WORKSPACE": str(empty)})
    assert result.returncode != 0
    assert "不是工作区" in result.stderr
    assert "No such file" not in result.stderr


def test_missing_config_errors(skill_dir: Path, tmp_path: Path) -> None:
    result = _bash(skill_dir, tmp_path, "true")
    assert result.returncode != 0
    assert ".groot-dev.yaml" in result.stderr


def test_config_expands_home_quotes_and_strips_inline_comment(
    skill_dir: Path, tmp_path: Path
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        'GROOT_HOME: "~/groot"\n'
        "GROOT_URL: http://localhost:8080\n"
        "GROOT_API_KEY: abc # 注释\n",
    )
    result = _bash(skill_dir, ws, 'printf "%s|%s" "$GROOT_HOME" "$GROOT_API_KEY"')
    assert result.returncode == 0, result.stderr
    home = os.environ["HOME"]
    assert result.stdout == f"{home}/groot|abc"


def test_relative_groot_home_resolved_from_workspace(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config("relative/groot"))
    result = _bash(skill_dir, ws, 'printf "%s" "$GROOT_HOME"')
    assert result.returncode == 0, result.stderr
    assert Path(result.stdout).resolve() == (ws / "relative" / "groot").resolve()


def test_missing_required_keys_errors(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, 'GROOT_HOME: "~/.groot"\n')
    result = _bash(skill_dir, ws, "true")
    assert result.returncode != 0
    assert "GROOT_URL" in result.stderr


def test_config_get_returns_1_for_missing(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config())
    result = _bash(skill_dir, ws, "config_get NOPE >/dev/null || echo missing")
    assert result.returncode == 0
    assert result.stdout.strip() == "missing"


def test_config_value_with_spaces(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        'GROOT_HOME: "/tmp/my groot"\n'
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "secret"\n',
    )
    result = _bash(skill_dir, ws, 'printf "%s|%s" "$(config_get GROOT_HOME)" "$GROOT_HOME"')
    assert result.returncode == 0, result.stderr
    assert result.stdout == "/tmp/my groot|/tmp/my groot"


def _clean_env(**extra: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in ("GROOT_DEV_WORKSPACE", "GROOT_DEV_SKILL", "GROOT_URL", "GROOT_API_KEY", "GROOT_SESSION"):
        env.pop(key, None)
    env.update(extra)
    return env


def test_env_sh_outputs_exports_and_hides_key_on_tty(
    skill_dir: Path, tmp_path: Path
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        "GROOT_HOME: ~/.groot\n"
        "GROOT_URL: http://localhost:8080\n"
        'GROOT_API_KEY: "secret-key"\n',
    )
    cache_home = tmp_path / "cache"
    env = _clean_env(XDG_CACHE_HOME=str(cache_home))
    env_sh = skill_dir / "scripts" / "env.sh"
    result = subprocess.run(
        ["bash", str(env_sh)],
        cwd=str(ws),
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    assert "export GROOT_HOME=" in result.stdout
    assert "export GROOT_URL=" in result.stdout
    assert f"export GROOT_SOURCE_CACHE_DIR={cache_home}/groot-dev/groot-src" in result.stdout
    assert any(
        line.startswith("export GROOT_API_KEY=") and "secret-key" in line
        for line in result.stdout.splitlines()
    )
    assert "export API_DIR=" not in result.stdout
    assert "export LIMBS_BIN=" not in result.stdout

    if shutil.which("script"):
        tty = subprocess.run(
            ["script", "-q", "/dev/null", "bash", str(env_sh)],
            cwd=str(ws),
            capture_output=True,
            text=True,
            env=env,
        )
        assert tty.returncode == 0, tty.stderr
        assert "secret-key" not in tty.stdout


def test_env_sh_roundtrips_value_with_spaces(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        'GROOT_HOME: "/tmp/my groot"\n'
        "GROOT_URL: http://localhost:8080\n",
    )
    env_sh = shlex.quote(str(skill_dir / "scripts" / "env.sh"))
    result = subprocess.run(
        ["bash", "-c", f'eval "$(bash {env_sh})"; printf "%s" "$GROOT_HOME"'],
        cwd=str(ws),
        capture_output=True,
        text=True,
        env=_clean_env(),
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "/tmp/my groot"


def test_env_sh_supports_help(skill_dir: Path) -> None:
    result = subprocess.run(
        ["bash", str(skill_dir / "scripts" / "env.sh"), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "用法" in result.stdout


def test_preflight_files_detects_missing_and_empty_var(
    skill_dir: Path, tmp_path: Path
) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(
        ws,
        "GROOT_HOME: ~/.groot\n"
        "GROOT_URL: http://localhost:8080\n"
        'EMPTY_VAR: ""\n'
        "OK_VAR: val\n",
    )
    missing = ws / "missing.txt"
    missing.write_text("x __MISSING__\n", encoding="utf-8")
    empty = ws / "empty.txt"
    empty.write_text("x __EMPTY_VAR__\n", encoding="utf-8")
    ok = ws / "ok.txt"
    ok.write_text("x __OK_VAR__ ${KEEP}\n", encoding="utf-8")

    r1 = _bash(skill_dir, ws, f'preflight_files "{missing}"')
    assert r1.returncode != 0
    assert "未定义的配置变量: MISSING" in r1.stderr

    r2 = _bash(skill_dir, ws, f'preflight_files "{empty}"')
    assert r2.returncode != 0
    assert "配置变量为空: EMPTY_VAR" in r2.stderr

    r3 = _bash(skill_dir, ws, f'preflight_files "{ok}"')
    assert r3.returncode == 0, r3.stderr


def test_render_file_replaces_dunder_only(skill_dir: Path, tmp_path: Path) -> None:
    ws = tmp_path / "ws"
    ws.mkdir()
    _write_config(ws, _basic_config() + "OK_VAR: val\n")
    target = ws / "target.txt"
    original = "__OK_VAR__ ${ENV} $" + "{LIMBS_STYLE}\n第二行 __OK_VAR__\n"
    target.write_text(original, encoding="utf-8")
    target.chmod(0o755)

    result = _bash(skill_dir, ws, f'render_file "{target}"')
    assert result.returncode == 0, result.stderr
    assert target.read_text(encoding="utf-8") == (
        "val ${ENV} $" + "{LIMBS_STYLE}\n第二行 val\n"
    )
    assert (target.stat().st_mode & 0o777) == 0o755
