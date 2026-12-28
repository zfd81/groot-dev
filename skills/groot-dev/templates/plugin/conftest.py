"""共享测试夹具：读取 .groot-dev.yaml、注入 SDK 路径，用 build_app 构建插件应用。

测试目录约定：_tests/<plugin-name>/test_main.py。
不启动真实 uvicorn，也不访问外网。
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest


def _workspace_root() -> Path:
    """工作区根：优先 GROOT_DEV_WORKSPACE，否则按本文件位置推导（_tests 的上一级）。"""
    configured = os.environ.get("GROOT_DEV_WORKSPACE", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parent.parent


REPO_ROOT = _workspace_root()
CONFIG_FILE = REPO_ROOT / ".groot-dev.yaml"
TOKEN = "test-token"


def _load_config() -> dict[str, str]:
    """解析 .groot-dev.yaml 的顶层 "KEY: value"（扁平 YAML，不引入 PyYAML）。"""
    if not CONFIG_FILE.is_file():
        raise RuntimeError(f"缺少配置文件 {CONFIG_FILE}")
    values: dict[str, str] = {}
    for raw in CONFIG_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.split("#", 1)[0].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if key:
            values[key] = os.path.expanduser(os.path.expandvars(value))
    return values


_CONFIG = _load_config()


def _resolve(value: str) -> Path:
    """绝对路径原样使用；相对路径按仓库根目录解析。"""
    path = Path(value)
    return path if path.is_absolute() else REPO_ROOT / path


GROOT_HOME = _resolve(_CONFIG.get("GROOT_HOME") or (Path.home() / ".groot"))
PLUGINS_DIR = GROOT_HOME / "plugins"
GROOT_URL = _CONFIG.get("GROOT_URL", "").rstrip("/")
GROOT_API_KEY = _CONFIG.get("GROOT_API_KEY", "")


def _sdk_dir() -> Path:
    """返回 $GROOT_HOME/plugins/.sdk 下最新且带 launcher 的版本目录。"""
    sdk_root = PLUGINS_DIR / ".sdk"

    def version_key(path: Path) -> tuple[int, ...]:
        return tuple(int(part) for part in re.findall(r"\d+", path.name))

    candidates = sorted(
        (
            path
            for path in sdk_root.iterdir()
            if (path / "groot_plugin_sdk" / "launcher.py").is_file()
        ),
        key=version_key,
    ) if sdk_root.is_dir() else []
    if not candidates:
        raise RuntimeError(
            f"找不到 Python SDK：{sdk_root}/<版本>/groot_plugin_sdk/launcher.py；"
            "检查 .groot-dev.yaml 的 GROOT_HOME，并让 Groot 至少启动一次插件进程"
        )
    return candidates[-1]


_SDK = _sdk_dir()
if str(_SDK) not in sys.path:
    sys.path.insert(0, str(_SDK))

from fastapi.testclient import TestClient  # noqa: E402
from groot_plugin_sdk.launcher import build_app  # noqa: E402


@pytest.fixture(autouse=True)
def _clean_log_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """清除日志环境变量，让 get_logger 在每个测试里确定地回退到 INFO。"""
    for key in (
        "GROOT_PLUGIN_LOG_LEVEL",
        "GROOT_PLUGIN_LOG_LEVELS",
        "GROOT_PLUGIN_LOG_FORMAT",
    ):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture
def internal_token() -> str:
    """SDK 内部令牌；请求头为 X-Groot-Internal-Token。"""
    return TOKEN


@pytest.fixture
def groot_base_url() -> str:
    """.groot-dev.yaml 中的 Groot 服务地址，供集成测试使用。"""
    return GROOT_URL


@pytest.fixture
def groot_api_key() -> str:
    """.groot-dev.yaml 中的 API Key；为空表示未配置，集成测试应跳过。"""
    return GROOT_API_KEY


@pytest.fixture
def client_for(tmp_path: Path):
    """返回工厂：client_for(插件名) -> 进入 lifespan 的 TestClient（需 with）。

    插件名即 plugins/<插件名> 的目录名；临时插件根里的软链名也是该名字
    （仅测试夹具使用，不是发布），因此请求路径是 /<名字>。不做 -/_ 转换。
    """
    plugins_root = tmp_path / "plugins"
    plugins_root.mkdir(exist_ok=True)

    def _make(name: str) -> TestClient:
        source = REPO_ROOT / "plugins" / name
        if not (source / "app" / "main.py").is_file():
            raise FileNotFoundError(
                f"插件目录不存在或缺少 app/main.py: {source}（插件 {name}）"
            )
        link = plugins_root / name
        if not link.is_symlink() and not link.exists():
            link.symlink_to(source, target_is_directory=True)
        app, _results = build_app(plugins_root, [name], TOKEN)
        return TestClient(app)

    return _make
