#!/usr/bin/env bash
# 用 SDK dev 模式启动单个插件：插件名原样作为 plugins/<插件名> 目录名与临时软链名。临时软链仅 dev 调试使用，不是发布。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd plugin dev <插件名> [--log-level LEVEL] [--log-levels JSON] [--log-format FORMAT]

插件名即工作区 plugins/ 下的目录名（如 aa-bb 或 aa_bb），原样使用不做转换。
脚本在临时插件根目录里建立同名软链，再用 SDK dev 模式启动，
因此调试路径是 /<插件名>。端口打印在 stderr。
dev 模式不校验 API Key 与权限点，也不经过 Groot 代理。

日志参数（均可选，缺省沿用环境变量）：
  --log-level LEVEL     debug/info/warn/warning/error，映射到 GROOT_PLUGIN_LOG_LEVEL
  --log-levels JSON     按插件名调级，如 '{"web-search":"debug"}'，映射到 GROOT_PLUGIN_LOG_LEVELS
  --log-format FORMAT   text/json，映射到 GROOT_PLUGIN_LOG_FORMAT
USAGE
}

name=""
log_level=""
log_levels=""
log_format=""
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --log-level)  log_level="${2:-}"; shift 2 || { usage >&2; exit 2; } ;;
    --log-levels) log_levels="${2:-}"; shift 2 || { usage >&2; exit 2; } ;;
    --log-format) log_format="${2:-}"; shift 2 || { usage >&2; exit 2; } ;;
    -*) echo "错误: 未知参数 $1" >&2; usage >&2; exit 2 ;;
    *)
      if [ -n "$name" ]; then
        echo "错误: 只能指定一个插件名（已有 ${name}，又收到 $1）" >&2
        exit 2
      fi
      name="$1"; shift ;;
  esac
done
if [ -z "$name" ]; then usage >&2; exit 1; fi
if [[ ! "$name" =~ ^[a-z0-9][a-z0-9_-]*$ ]]; then
  echo "错误: 插件名 '$name' 不符合命名规则 ^[a-z0-9][a-z0-9_-]*$" >&2
  exit 1
fi
if [ "$name" = "healthz" ]; then
  echo "错误: 插件名不能是 SDK 保留名 healthz" >&2
  exit 1
fi
case "$log_level" in
  ""|debug|info|warn|warning|error) ;;
  *) echo "错误: --log-level 只能是 debug/info/warn/warning/error" >&2; exit 2 ;;
esac
case "$log_format" in
  ""|text|json) ;;
  *) echo "错误: --log-format 只能是 text/json" >&2; exit 2 ;;
esac
if [ -n "$log_levels" ]; then
  if ! printf '%s' "$log_levels" | python3 -c 'import json,sys; assert isinstance(json.load(sys.stdin), dict)' 2>/dev/null; then
    echo "错误: --log-levels 必须是 JSON 对象" >&2
    exit 2
  fi
fi
[ -n "$log_level" ] && export GROOT_PLUGIN_LOG_LEVEL="$log_level"
[ -n "$log_levels" ] && export GROOT_PLUGIN_LOG_LEVELS="$log_levels"
[ -n "$log_format" ] && export GROOT_PLUGIN_LOG_FORMAT="$log_format"

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"

src="$workspace_root/plugins/$name"
if [ ! -f "$src/app/main.py" ]; then
  echo "错误: 找不到插件目录 $src/app/main.py（插件 ${name}）" >&2
  exit 1
fi

python_bin="$plugins_dir/.venv/bin/python"
if [ ! -x "$python_bin" ]; then
  echo "错误: 共享解释器不存在: ${python_bin}（先运行 groot plugins init）" >&2
  exit 1
fi

sdk_dir="$(find "$plugins_dir/.sdk" -mindepth 1 -maxdepth 1 -type d -print 2>/dev/null | sort -V | tail -n 1 || true)"
if [ -z "$sdk_dir" ] || [ ! -f "$sdk_dir/groot_plugin_sdk/launcher.py" ]; then
  echo "错误: 找不到 SDK: $plugins_dir/.sdk/<版本>/groot_plugin_sdk（先让 Groot 至少启动一次插件进程）" >&2
  exit 1
fi

tmp_root="$(mktemp -d)"
cleanup() { rm -rf "$tmp_root"; }
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

ln -s "$src" "$tmp_root/$name"

echo "SDK: $sdk_dir" >&2
echo "插件: ${name}" >&2
cd "$tmp_root"
PYTHONPATH="$sdk_dir" "$python_bin" -m groot_plugin_sdk.launcher --dev --only "$name"
