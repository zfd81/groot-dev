#!/usr/bin/env bash
# 用工作区 _tests/.venv 运行 _tests 下的 pytest；参数原样传给 pytest。
# 带路径参数时不再自动附加 _tests，便于只跑单个文件。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: test.sh [pytest 参数...]

用工作区 _tests/.venv 的 Python 以 -m pytest 运行测试：
  - 不带路径参数时自动附加 _tests
  - 带路径参数（非 - 开头）时原样传给 pytest
  - 缺 pytest/httpx 时用 "$venv/bin/python" -m pip install 自动补装
首次运行会自动补齐 _tests/ 脚手架，并从共享环境 $GROOT_HOME/plugins/.venv
惰性复制 _tests/.venv（共享环境缺失时先执行 groot plugins init）。
USAGE
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_env.sh"

ensure_test_env

venv="$workspace_root/_tests/.venv"
if [ ! -x "$venv/bin/python" ]; then
  echo "错误: 测试环境不存在: $venv/bin/python；先执行 ./gd plugin sync-venv（共享环境缺失时先执行 groot plugins init）" >&2
  exit 1
fi

for pkg in pytest httpx; do
  if ! "$venv/bin/python" -c "import $pkg" >/dev/null 2>&1; then
    echo "==> 在测试环境中安装 $pkg"
    if ! "$venv/bin/python" -m pip install "$pkg" >/dev/null; then
      echo "错误: 安装 $pkg 失败；手动执行: $venv/bin/python -m pip install $pkg" >&2
      exit 1
    fi
  fi
done

has_path=0
takes_value=0
for arg in "$@"; do
  if [ "$takes_value" -eq 1 ]; then
    takes_value=0
    continue
  fi
  case "$arg" in
    -k|-m|-p|-c|-o|-W|-n|--maxfail|--ignore|--ignore-glob|--deselect|--rootdir|--junitxml|--log-level|--log-format|--basetemp|--confcutdir|--import-mode|--tb|--capture|--timeout|--durations|--durations-min)
      takes_value=1
      ;;
    -*) ;;
    *) has_path=1 ;;
  esac
done

cd "$workspace_root"
if [ "$has_path" -eq 1 ]; then
  exec "$venv/bin/python" -m pytest -c "$workspace_root/_tests/pytest.ini" --rootdir "$workspace_root" "$@"
fi
exec "$venv/bin/python" -m pytest -c "$workspace_root/_tests/pytest.ini" --rootdir "$workspace_root" "$workspace_root/_tests" "$@"
