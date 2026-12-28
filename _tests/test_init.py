"""init.sh：统一 Groot 开发工作区初始化、幂等与已有文件保护。"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from conftest import run_script

GITIGNORE_ENTRIES = [
    ".groot-dev.yaml",
    "__pycache__/",
    "*.py[cod]",
    ".venv/",
    "_tests/.venv/",
    ".pytest_cache/",
    "models/",
    ".env",
    ".DS_Store",
    ".superpowers/",
    "plugins/*/config.yaml",
    "plugins/*/config.json",
]


def _env(fake_groot: dict[str, Path], **extra: str) -> dict[str, str]:
    env = {
        "PATH": f"{fake_groot['bin_dir']}:{os.environ['PATH']}",
        "FAKE_GROOT_HOME": str(fake_groot["groot_home"]),
        "FAKE_LOG": str(fake_groot["log"]),
    }
    env.update(extra)
    return env


def _init(
    ws: Path,
    fake_groot: dict[str, Path],
    *extra: str,
    base_dir: Path,
    env: dict[str, str] | None = None,
):
    return run_script(
        "init.sh",
        "--groot-home",
        str(fake_groot["groot_home"]),
        "--url",
        "http://localhost:9999",
        "--api-key",
        "test-key",
        *extra,
        cwd=ws,
        env=env or _env(fake_groot),
        base_dir=base_dir,
    )


def _gd_env(fake_groot: dict[str, Path], home: Path, **extra: str) -> dict[str, str]:
    env = os.environ.copy()
    for key in ("GROOT_DEV_SKILL", "GROOT_DEV_WORKSPACE", "GROOT_URL", "GROOT_API_KEY"):
        env.pop(key, None)
    env["HOME"] = str(home)
    env["CLAUDE_CONFIG_DIR"] = str(home / ".claude")
    env["PATH"] = f"{fake_groot['bin_dir']}:{env.get('PATH', '')}"
    env.update(extra)
    return env


def _stub(path: Path, marker: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f'#!/usr/bin/env bash\nprintf \'%s\\n\' "{marker}"\n',
        encoding="utf-8",
    )
    path.chmod(0o755)


def test_init_creates_workspace_files(
    skill_dir: Path, ws: Path, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    result = _init(ws, fake_groot, base_dir=fake_skill_dir)
    assert result.returncode == 0, result.stderr
    config = (ws / ".groot-dev.yaml").read_text(encoding="utf-8")
    assert f"GROOT_HOME: {fake_groot['groot_home']}" in config
    assert "GROOT_URL: http://localhost:9999" in config
    assert 'GROOT_API_KEY: "test-key"' in config
    assert "__VAR__" in config
    gd = ws / "gd"
    assert gd.is_file()
    assert os.access(gd, os.X_OK)
    assert str(fake_skill_dir.resolve()) in gd.read_text(encoding="utf-8")
    for name in ("AGENTS.md", "CLAUDE.md"):
        rules = (ws / name).read_text(encoding="utf-8")
        assert "<!-- groot-dev:start -->" in rules, name
        assert "<!-- groot-dev:end -->" in rules, name
        assert "plugins/" in rules and "agents/" in rules, name
        assert "Superpowers" in rules, name
    lines = (ws / ".gitignore").read_text(encoding="utf-8").splitlines()
    for entry in GITIGNORE_ENTRIES:
        assert entry in lines, entry


def test_init_does_not_create_plugin_tests_env_or_git(ws: Path, fake_groot: dict[str, Path]) -> None:
    result = run_script(
        "init.sh",
        "--groot-home",
        str(fake_groot["groot_home"]),
        cwd=ws,
        env=_env(fake_groot),
    )
    assert result.returncode == 0, result.stderr
    assert not (ws / "_tests").exists()
    assert not (ws / ".git").exists()
    assert not (ws / "plugins").exists()
    assert not (ws / "agents").exists()


def test_init_existing_config_preserved_until_force(ws: Path, fake_groot: dict[str, Path]) -> None:
    assert run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        "--url", "http://localhost:7777",
        cwd=ws,
        env=_env(fake_groot),
    ).returncode == 0
    before = (ws / ".groot-dev.yaml").read_text(encoding="utf-8")
    result = run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        "--url", "http://localhost:1234",
        cwd=ws,
        env=_env(fake_groot),
    )
    assert result.returncode == 0, result.stderr
    assert ".groot-dev.yaml" in result.stdout
    assert (ws / ".groot-dev.yaml").read_text(encoding="utf-8") == before
    # 保留配置时仍补齐 gd 与规则
    assert (ws / "gd").is_file() and os.access(ws / "gd", os.X_OK)
    assert "<!-- groot-dev:start -->" in (ws / "AGENTS.md").read_text(encoding="utf-8")
    forced = run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        "--url", "http://localhost:1234",
        "--force",
        cwd=ws,
        env=_env(fake_groot),
    )
    assert forced.returncode == 0, forced.stderr
    assert "GROOT_URL: http://localhost:1234" in (ws / ".groot-dev.yaml").read_text(encoding="utf-8")


def test_init_idempotent_rules_and_gitignore(ws: Path, fake_groot: dict[str, Path]) -> None:
    (ws / "CLAUDE.md").write_text("# 我的项目规则\n\n保留这段。", encoding="utf-8")
    (ws / "AGENTS.md").write_text("# 已有 AGENTS 规则\n", encoding="utf-8")
    (ws / ".gitignore").write_text("node_modules/\n", encoding="utf-8")
    assert run_script(
        "init.sh", "--groot-home", str(fake_groot["groot_home"]),
        cwd=ws, env=_env(fake_groot),
    ).returncode == 0
    assert run_script(
        "init.sh", "--groot-home", str(fake_groot["groot_home"]), "--force",
        cwd=ws, env=_env(fake_groot),
    ).returncode == 0
    claude = (ws / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("# 我的项目规则\n\n保留这段。\n")
    assert claude.count("<!-- groot-dev:start -->") == 1
    assert claude.count("<!-- groot-dev:end -->") == 1
    agents = (ws / "AGENTS.md").read_text(encoding="utf-8")
    assert agents.startswith("# 已有 AGENTS 规则\n")
    assert agents.count("<!-- groot-dev:start -->") == 1
    assert agents.count("<!-- groot-dev:end -->") == 1
    gitignore = (ws / ".gitignore").read_text(encoding="utf-8")
    assert "node_modules/" in gitignore
    lines = gitignore.splitlines()
    for entry in GITIGNORE_ENTRIES:
        assert lines.count(entry) == 1, entry


def test_init_preserves_gitignore_without_trailing_newline(
    ws: Path, fake_groot: dict[str, Path]
) -> None:
    (ws / ".gitignore").write_text("# keep me", encoding="utf-8")
    assert run_script(
        "init.sh", "--groot-home", str(fake_groot["groot_home"]),
        cwd=ws, env=_env(fake_groot),
    ).returncode == 0
    lines = (ws / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "# keep me"
    for entry in GITIGNORE_ENTRIES:
        assert entry in lines, entry


def test_init_rejects_nonexistent_skill_dir(ws: Path, tmp_path: Path) -> None:
    missing = tmp_path / "no-such-skill"
    result = run_script("init.sh", "--skill-dir", str(missing), cwd=ws)
    assert result.returncode == 1
    assert "技能目录不存在" in result.stderr
    assert str(missing) in result.stderr
    assert not (ws / ".groot-dev.yaml").exists()
    assert not (ws / "gd").exists()


def test_init_rejects_unknown_option(ws: Path) -> None:
    result = run_script("init.sh", "--no-such-option", cwd=ws)
    assert result.returncode == 2
    assert "未知参数" in result.stderr


def test_init_help(skill_dir: Path) -> None:
    result = subprocess.run(
        ["bash", str(skill_dir / "scripts" / "init.sh"), "--help"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "用法" in result.stdout


def test_init_warns_when_groot_missing(
    ws: Path, tmp_path: Path, monkeypatch
) -> None:
    parts = [
        entry
        for entry in os.environ.get("PATH", "").split(os.pathsep)
        if entry and not (Path(entry) / "groot").exists()
    ]
    result = run_script("init.sh", cwd=ws, env={"PATH": os.pathsep.join(parts)})
    assert result.returncode == 0, result.stderr
    output = result.stdout + result.stderr
    assert "警告" in output
    assert "groot" in output


def test_init_workspace_path_with_spaces(
    tmp_path: Path, fake_groot: dict[str, Path]
) -> None:
    ws = tmp_path / "my ws"
    ws.mkdir()
    home = tmp_path / "home"
    home.mkdir()
    result = run_script(
        "init.sh",
        "--groot-home", str(fake_groot["groot_home"]),
        cwd=ws,
        env=_env(fake_groot, HOME=str(home), CLAUDE_CONFIG_DIR=str(home / ".claude")),
    )
    assert result.returncode == 0, result.stderr
    gd = ws / "gd"
    assert gd.is_file() and os.access(gd, os.X_OK)
    help_result = subprocess.run(
        [str(gd), "help"],
        cwd=str(ws),
        env=_gd_env(fake_groot, home),
        capture_output=True,
        text=True,
    )
    assert help_result.returncode == 0, help_result.stderr
    assert "用法" in help_result.stdout
    assert "<!-- groot-dev:start -->" in (ws / "AGENTS.md").read_text(encoding="utf-8")


def test_generated_gd_resolves_skill_dir(
    ws: Path, tmp_path: Path, monkeypatch, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    result = _init(ws, fake_groot, "--skill-dir", str(fake_skill_dir), base_dir=fake_skill_dir)
    assert result.returncode == 0, result.stderr
    _stub(
        fake_skill_dir / "scripts" / "plugin" / "new-plugin.sh",
        "stub:new-plugin:$*",
    )

    home = tmp_path / "home"
    home.mkdir()
    # 1) GROOT_DEV_SKILL 优先
    r = subprocess.run(
        [str(ws / "gd"), "plugin", "new", "abc"],
        cwd=str(ws),
        env=_gd_env(fake_groot, home, GROOT_DEV_SKILL=str(fake_skill_dir)),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "stub:new-plugin:abc"

    # 2) $HOME/.agents/skills/groot-dev 优先于 Claude 插件缓存
    agents_scripts = home / ".agents" / "skills" / "groot-dev" / "scripts"
    (agents_scripts / "plugin").mkdir(parents=True)
    (agents_scripts / "_common.sh").write_text("# stub\n", encoding="utf-8")
    _stub(agents_scripts / "plugin" / "new-plugin.sh", "AGENTS_SKILL")
    cache_scripts = (
        home
        / ".claude"
        / "plugins"
        / "cache"
        / "market"
        / "groot-dev"
        / "1.0.0"
        / "skills"
        / "groot-dev"
        / "scripts"
    )
    (cache_scripts / "plugin").mkdir(parents=True)
    (cache_scripts / "_common.sh").write_text("# stub\n", encoding="utf-8")
    _stub(cache_scripts / "plugin" / "new-plugin.sh", "CLAUDE_CACHE")
    r = subprocess.run(
        [str(ws / "gd"), "plugin", "new", "abc"],
        cwd=str(ws),
        env=_gd_env(fake_groot, home),
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "AGENTS_SKILL"

    # 3) 找不到任何技能目录时报错
    broken = ws / "gd_broken"
    broken.write_text(
        (ws / "gd").read_text(encoding="utf-8").replace(
            str(fake_skill_dir.resolve()), "/nonexistent/groot-dev-skill"
        ),
        encoding="utf-8",
    )
    broken.chmod(0o755)
    empty_home = tmp_path / "empty_home"
    empty_home.mkdir()
    r = subprocess.run(
        [str(broken), "plugin", "new", "abc"],
        cwd=str(ws),
        env=_gd_env(fake_groot, empty_home),
        capture_output=True,
        text=True,
    )
    assert r.returncode != 0
    assert "找不到 groot-dev 技能目录" in r.stderr


def test_generated_gd_prefers_standard_dirs_over_claude_cache(
    ws: Path, tmp_path: Path, monkeypatch, fake_groot: dict[str, Path], fake_skill_dir: Path
) -> None:
    result = _init(ws, fake_groot, "--skill-dir", str(fake_skill_dir), base_dir=fake_skill_dir)
    assert result.returncode == 0, result.stderr

    home = tmp_path / "home"
    home.mkdir()
    cache_scripts = (
        home
        / ".claude"
        / "plugins"
        / "cache"
        / "market"
        / "groot-dev"
        / "1.10.0"
        / "skills"
        / "groot-dev"
        / "scripts"
    )
    cache_scripts.mkdir(parents=True)
    (cache_scripts / "_common.sh").write_text("# stub\n", encoding="utf-8")
    _stub(cache_scripts / "env.sh", "FROM_CACHE")

    for rel, marker in (
        (".agents/skills/groot-dev", "FROM_AGENTS_DIR"),
        (".codex/skills/groot-dev", "FROM_CODEX_DIR"),
    ):
        scripts = home / rel / "scripts"
        scripts.mkdir(parents=True)
        (scripts / "_common.sh").write_text("# stub\n", encoding="utf-8")
        _stub(scripts / "env.sh", marker)

    def run_gd() -> str:
        r = subprocess.run(
            [str(ws / "gd"), "env"],
            cwd=str(ws),
            env=_gd_env(fake_groot, home),
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    assert run_gd() == "FROM_AGENTS_DIR"
    import shutil

    shutil.rmtree(home / ".agents")
    assert run_gd() == "FROM_CODEX_DIR"
    shutil.rmtree(home / ".codex")
    assert run_gd() == "FROM_CACHE"
