#!/usr/bin/env bash
# 重新复制共享 $GROOT_HOME/plugins/.venv 到工作区 _tests/.venv（原子替换，失败保留旧环境）。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: sync-venv.sh

无条件重建工作区 _tests/.venv：从 $GROOT_HOME/plugins/.venv 复制并补装 pytest/httpx。
先复制到临时目录、校验解释器与依赖，成功后原子替换；失败保留原有 _tests/.venv。
USAGE
}

case "${1:-}" in
  -h|--help) usage; exit 0 ;;
esac
if [ $# -gt 0 ]; then
  echo "错误: 未知参数 $1" >&2
  usage >&2
  exit 2
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"
# shellcheck source=/dev/null
. "$script_dir/_env.sh"

sync_test_venv

echo "已同步测试环境: $workspace_root/_tests/.venv（共享环境的副本，仅用于 pytest）"
