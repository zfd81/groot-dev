"""技能仓库测试夹具：假 GROOT_HOME、假技能目录、假 curl、运行技能脚本。"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "groot-dev"
SCRIPTS_DIR = SKILL_DIR / "scripts"
TEMPLATES_DIR = SKILL_DIR / "templates"


def _write_executable(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@pytest.fixture
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture
def skill_dir() -> Path:
    return SKILL_DIR


def make_fake_groot(tmp_path: Path) -> dict[str, Path]:
    """构造一个假的 GROOT_HOME 与 PATH，供脚本做真实子进程测试。"""
    groot_home = tmp_path / "groot_home"
    plugins = groot_home / "plugins"
    agents = groot_home / "agents"
    agents.mkdir(parents=True, exist_ok=True)
    sdk = plugins / ".sdk" / "1.1.0" / "groot_plugin_sdk"
    sdk.mkdir(parents=True)
    (sdk / "__init__.py").write_text("", encoding="utf-8")
    (sdk / "launcher.py").write_text("", encoding="utf-8")
    (plugins / "requirements.txt").write_text(
        "fastapi>=0.110\nuvicorn[standard]>=0.29\npython-multipart>=0.0.9\n",
        encoding="utf-8",
    )
    venv_bin = plugins / ".venv" / "bin"
    _write_executable(
        venv_bin / "python",
        """#!/usr/bin/env bash
set -u
if [ -n "${FAKE_LOG:-}" ]; then printf 'venv-python PYTHONPATH=%s LOG=%s LEVELS=%s FORMAT=%s ARGS=%s\\n' "${PYTHONPATH:-}" "${GROOT_PLUGIN_LOG_LEVEL:-}" "${GROOT_PLUGIN_LOG_LEVELS:-}" "${GROOT_PLUGIN_LOG_FORMAT:-}" "$*" >> "$FAKE_LOG"; fi
case " $* " in
  *" -m pip "*)
    [ -n "${FAKE_PIP_FAIL:-}" ] && exit 1
    exit 0
    ;;
  *" -c "*)
    args="$*"
    for m in pytest httpx; do
      case "$args" in
        *"$m"*)
          case " ${FAKE_VENV_MISSING:-} " in
            *" $m "*) exit 1 ;;
          esac
          ;;
      esac
    done
    exit 0
    ;;
esac
exit 0
""",
    )
    # pip 入口故意记录，若被脚本直接调用可被测试发现。
    _write_executable(
        venv_bin / "pip",
        """#!/usr/bin/env bash
if [ -n "${FAKE_LOG:-}" ]; then printf 'venv-bin-pip %s\\n' "$*" >> "$FAKE_LOG"; fi
exit 0
""",
    )
    bin_dir = tmp_path / "bin"
    _write_executable(
        bin_dir / "groot",
        """#!/usr/bin/env bash
if [ -n "${FAKE_LOG:-}" ]; then printf 'groot %s\\n' "$*" >> "$FAKE_LOG"; fi
case "${1:-}" in
  --version) echo "Groot Agent v1.0.0"; exit 0 ;;
  plugins)
    case "${2:-}" in
      create)
        name="${3:?missing name}"
        if [ -n "${FAKE_GROOT_FAIL_CREATE:-}" ]; then
          echo "fake groot create failure" >&2
          exit 1
        fi
        target="$FAKE_GROOT_HOME/plugins/$name"
        mkdir -p "$target/app"
        : > "$target/app/__init__.py"
        printf 'async def handle() -> dict:\\n    return {}\\n' > "$target/app/main.py"
        printf '# 插件业务依赖清单\\n' > "$target/requirements.txt"
        echo "created $name"
        exit 0
        ;;
    esac
    ;;
esac
exit 0
""",
    )
    log = tmp_path / "fake.log"
    return {
        "groot_home": groot_home,
        "plugins": plugins,
        "agents": agents,
        "bin_dir": bin_dir,
        "log": log,
    }


@pytest.fixture
def fake_groot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    env = make_fake_groot(tmp_path)
    monkeypatch.setenv("FAKE_GROOT_HOME", str(env["groot_home"]))
    monkeypatch.setenv("FAKE_LOG", str(env["log"]))
    return env


@pytest.fixture
def fake_skill_dir(tmp_path: Path) -> Path:
    """把技能目录（脚本+模板）复制到临时目录，允许测试记录/替换内容。"""
    dst = tmp_path / "skill_copy"
    shutil.copytree(SKILL_DIR, dst)
    return dst


def run_script(
    script: str,
    *args: str,
    cwd: Path,
    env: dict[str, str] | None = None,
    base_dir: Path | None = None,
    timeout: int = 60,
) -> subprocess.CompletedProcess[str]:
    scripts = (base_dir / "scripts") if base_dir else SCRIPTS_DIR
    full_env = os.environ.copy()
    full_env.pop("GROOT_DEV_WORKSPACE", None)
    full_env.pop("GROOT_DEV_SKILL", None)
    full_env.pop("GROOT_URL", None)
    full_env.pop("GROOT_API_KEY", None)
    full_env.pop("GROOT_SESSION", None)
    if env:
        full_env.update(env)
    return subprocess.run(
        ["bash", str(scripts / script), *args],
        cwd=str(cwd),
        env=full_env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


@pytest.fixture
def run():
    return run_script


@pytest.fixture
def ws(tmp_path: Path, fake_groot: dict[str, Path]) -> Path:
    """一个已具备假 GROOT_HOME、空工作区目录的测试工作区。"""
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace


@pytest.fixture
def fake_curl(tmp_path: Path) -> dict[str, Path]:
    """假 curl：按 URL 回放 JSON 与状态码，并把参数写入日志。"""
    bin_dir = tmp_path / "curl-bin"
    bin_dir.mkdir()
    log = tmp_path / "curl.log"
    script = bin_dir / "curl"
    script.write_text(
        """#!/usr/bin/env bash
set -euo pipefail
if [ -n "${FAKE_CURL_LOG:-}" ]; then printf '%s\\n' "$*" >> "$FAKE_CURL_LOG"; fi
url=""
for a in "$@"; do
  case "$a" in
    http://*|https://*) url="$a" ;;
  esac
done
health_body='{"status":"healthy","checks":{"mcp_servers":{"info":[{"name":"api-proxy","tools_count":1}]},"skills":{"info":{"count":2}}}}'
models_body='{"data":[{"id":"m1"},{"id":"m2"}]}'
chat_body='{"id":"c1","session_id":"s1","choices":[{"message":{"content":"正常"}}]}'
tools_body='[{"name":"api-proxy","tools":[{"name":"call_api"}]}]'
skills_body='["demo-skill","api-demo"]'
body="$health_body"
code="${FAKE_HEALTH_CODE:-200}"
case "$url" in
  */web/health) body="${FAKE_HEALTH_BODY:-$health_body}"; code="${FAKE_HEALTH_CODE:-200}" ;;
  */models) body="${FAKE_MODELS_BODY:-$models_body}"; code="${FAKE_MODELS_CODE:-200}" ;;
  */chat/completions) body="${FAKE_CHAT_BODY:-$chat_body}"; code="${FAKE_CHAT_CODE:-200}" ;;
  */web/tools) body="${FAKE_TOOLS_BODY:-$tools_body}"; code="${FAKE_TOOLS_CODE:-200}" ;;
  */web/skills) body="${FAKE_SKILLS_BODY:-$skills_body}"; code="${FAKE_SKILLS_CODE:-200}" ;;
esac
printf '%s\\n%s' "$body" "$code"
""",
        encoding="utf-8",
    )
    script.chmod(0o755)
    return {"bin": bin_dir, "log": log}
