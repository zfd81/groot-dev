"""结构性约束：插件业务日志统一走 SDK get_logger，不自行配置 logging。

扫描工作区 plugins/ 容器下非 _ / . 开头且含 app/main.py 的插件目录。
"""

from __future__ import annotations

import ast
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
PLUGINS_ROOT = REPO_ROOT / "plugins"


def _plugin_dirs() -> list[Path]:
    if not PLUGINS_ROOT.is_dir():
        return []
    result = []
    for child in sorted(PLUGINS_ROOT.iterdir()):
        if not child.is_dir() or child.name.startswith(("_", ".")):
            continue
        if (child / "app" / "main.py").is_file():
            result.append(child)
    return result


def _sources():
    count = 0
    for plugin in _plugin_dirs():
        for path in sorted(plugin.rglob("*.py")):
            if "__pycache__" in path.parts or ".venv" in path.parts:
                continue
            count += 1
            yield path
    if not _plugin_dirs():
        return
    assert count > 0, "未找到任何插件源码"


def _tree(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_no_legacy_logging_api():
    violations = []
    for path in _sources():
        for node in ast.walk(_tree(path)):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute):
                name = func.attr
            elif isinstance(func, ast.Name):
                name = func.id
            else:
                continue
            if name in {"getLogger", "basicConfig", "addHandler", "print"}:
                violations.append(
                    f"{path.relative_to(REPO_ROOT)}:{node.lineno} {name}"
                )
    assert violations == []


def test_no_direct_logging_module_import():
    violations = []
    for path in _sources():
        for node in ast.walk(_tree(path)):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == "logging" or alias.name.startswith("logging."):
                        violations.append(
                            f"{path.relative_to(REPO_ROOT)}:{node.lineno} import {alias.name}"
                        )
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module == "logging" or module.startswith("logging."):
                    violations.append(
                        f"{path.relative_to(REPO_ROOT)}:{node.lineno} from {module} import ..."
                    )
    assert violations == []


def test_logger_comes_from_sdk():
    for path in _sources():
        tree = _tree(path)
        if not any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "get_logger"
            for node in ast.walk(tree)
        ):
            continue
        assert any(
            isinstance(node, ast.ImportFrom)
            and node.module == "groot_plugin_sdk"
            and any(alias.name == "get_logger" for alias in node.names)
            for node in ast.walk(tree)
        ), f"{path} 使用 get_logger 但未从 groot_plugin_sdk 导入"
