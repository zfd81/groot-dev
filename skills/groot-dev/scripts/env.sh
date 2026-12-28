#!/usr/bin/env bash
# 输出当前工作区配置对应的 export 语句，供手动命令使用：
#   eval "$(./gd env)"
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd env

输出可 eval 的 export 语句：GROOT_HOME、GROOT_URL、GROOT_SOURCE_CACHE_DIR，
以及非空时的 GROOT_API_KEY（stdout 不是终端时输出；在终端直接运行时只打印注释，不显示 Key）。
示例:
  eval "$(./gd env)"
USAGE
}

case "${1:-}" in
  "" ) ;;
  -h|--help) usage; exit 0 ;;
  *) echo "错误: env.sh 不接受参数: $1" >&2; usage >&2; exit 2 ;;
esac

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/_common.sh"

printf 'export GROOT_HOME=%q\n' "$GROOT_HOME"
printf 'export GROOT_URL=%q\n' "$GROOT_URL"
printf 'export GROOT_SOURCE_CACHE_DIR=%q\n' "$GROOT_SOURCE_CACHE_DIR"
if [ -n "$GROOT_API_KEY" ]; then
  if [ -t 1 ]; then
    printf '# GROOT_API_KEY 已配置（直接运行不显示；用 eval "$(./gd env)" 载入）\n'
  else
    printf 'export GROOT_API_KEY=%q\n' "$GROOT_API_KEY"
  fi
fi
