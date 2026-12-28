# 插件域公共：确保工作区 _tests 脚手架与 _tests/.venv（共享环境的副本）。
# 被 scripts/plugin/*.sh source，不直接执行；内部 source ../_common.sh。
# shellcheck source=/dev/null
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/../_common.sh"

# ensure_test_env：补齐 _tests/ 下 conftest.py、pytest.ini、test_plugin_logging.py；
# 若 _tests/.venv/bin/python 不可执行则调用 sync_test_venv 惰性复制共享环境。
ensure_test_env() {
  local tests_dir="$workspace_root/_tests"
  local tpl src
  mkdir -p "$tests_dir" || return 1
  for tpl in conftest.py pytest.ini test_plugin_logging.py; do
    src="$templates_dir/plugin/$tpl"
    if [ ! -f "$src" ]; then
      echo "错误: 技能模板缺失: $src" >&2
      return 1
    fi
    if [ ! -e "$tests_dir/$tpl" ]; then
      cp "$src" "$tests_dir/$tpl" || return 1
    fi
  done
  if [ ! -x "$tests_dir/.venv/bin/python" ]; then
    sync_test_venv || return 1
  fi
  return 0
}

# sync_test_venv：无条件重建 _tests/.venv（从 $GROOT_HOME/plugins/.venv 复制并补装 pytest/httpx）。
# 先复制到临时目录、校验解释器与依赖，成功后原子替换；任何失败清理临时目录并保留原环境。
sync_test_venv() {
  local shared_venv="$GROOT_HOME/plugins/.venv"
  local tests_dir="$workspace_root/_tests"
  local venv="$tests_dir/.venv"
  local stage backup pkg
  if [ ! -d "$shared_venv" ]; then
    echo "错误: 共享测试环境不存在: ${shared_venv}；先执行 groot plugins init 创建 Groot 插件环境" >&2
    return 1
  fi
  if [ ! -x "$shared_venv/bin/python" ]; then
    echo "错误: 共享测试环境缺少解释器: ${shared_venv}/bin/python；先执行 groot plugins init 修复" >&2
    return 1
  fi
  mkdir -p "$tests_dir" || return 1
  stage="$tests_dir/.venv.init.$$"
  rm -rf "$stage"
  if ! cp -a "$shared_venv" "$stage"; then
    rm -rf "$stage"
    echo "错误: 复制共享 .venv 失败: ${shared_venv}" >&2
    return 1
  fi
  if [ ! -x "$stage/bin/python" ]; then
    rm -rf "$stage"
    echo "错误: 复制的测试环境缺少解释器: ${stage}/bin/python；共享环境可能已损坏" >&2
    return 1
  fi
  for pkg in pytest httpx; do
    if ! "$stage/bin/python" -c "import $pkg" >/dev/null 2>&1; then
      echo "==> 在测试环境中安装 $pkg"
      if ! "$stage/bin/python" -m pip install "$pkg" >/dev/null; then
        rm -rf "$stage"
        echo "错误: 安装 ${pkg} 失败；原有测试环境未改动。联网后手动执行: ${venv}/bin/python -m pip install ${pkg}，或重新运行 ./gd plugin sync-venv" >&2
        return 1
      fi
    fi
  done
  backup=""
  if [ -e "$venv" ] || [ -L "$venv" ]; then
    backup="$tests_dir/.venv.old.$$"
    rm -rf "$backup"
    if ! mv "$venv" "$backup"; then
      rm -rf "$stage"
      echo "错误: 无法备份原有测试环境 ${venv}" >&2
      return 1
    fi
  fi
  if ! mv "$stage" "$venv"; then
    rm -rf "$stage"
    if [ -n "$backup" ]; then
      mv "$backup" "$venv" || true
    fi
    echo "错误: 无法安装测试环境到 ${venv}" >&2
    return 1
  fi
  if [ -n "$backup" ]; then
    rm -rf "$backup"
  fi
  return 0
}
