#!/usr/bin/env bash
# 删除插件：默认只打印将删除的路径，加 --yes 才执行；不读写 plugin.yaml。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd plugin remove <插件名> [--yes]

删除一个 Groot 插件的三处产物：
  1. 工作区源码目录  <工作区>/plugins/<插件名>
  2. 宿主插件目录    $GROOT_HOME/plugins/<插件名>
  3. 测试目录        <工作区>/_tests/<插件名>

默认只打印将删除的路径与人工清理提示，不改动任何文件；加 --yes 才执行删除。
不修改 $GROOT_HOME/plugins/plugin.yaml：请按插件 README 说明手工删除其中
permission.<插件名> 权限键；共享 .venv 中新装的业务依赖也需人工清理。
删除后需重启 Groot 生效。
USAGE
}

yes=0
name=""
for arg in "$@"; do
  case "$arg" in
    -h|--help) usage; exit 0 ;;
    --yes) yes=1 ;;
    -*) echo "错误: 未知参数 $arg" >&2; usage >&2; exit 2 ;;
    *)
      if [ -n "$name" ]; then
        echo "错误: 只能指定一个插件名（已有 ${name}，又收到 ${arg}）" >&2
        exit 2
      fi
      name="$arg"
      ;;
  esac
done
if [ -z "$name" ]; then usage >&2; exit 1; fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"

if [[ ! "$name" =~ ^[a-z0-9][a-z0-9_-]*$ ]]; then
  echo "错误: 插件名 '$name' 不符合命名规则 ^[a-z0-9][a-z0-9_-]*$" >&2
  exit 1
fi
if [ "$name" = "healthz" ]; then
  echo "错误: healthz 是 SDK 保留名，不能作为插件名" >&2
  exit 1
fi

src="$workspace_root/plugins/$name"
host="$plugins_dir/$name"
tests="$workspace_root/_tests/$name"

if [ "$yes" -ne 1 ]; then
  cat <<EOF
将删除以下路径（尚未删除，确认后加 --yes 执行）:
  源码目录: $src
  宿主目录: $host
  测试目录: $tests
提醒:
  - 手工删除 \$GROOT_HOME/plugins/plugin.yaml 中该插件的 permission 键
  - 手工检查共享 $GROOT_HOME/plugins/.venv 中该插件新装的业务依赖
  - 删除后需重启 Groot 才生效
EOF
  exit 0
fi

for path in "$src" "$host" "$tests"; do
  if [ -e "$path" ] || [ -L "$path" ]; then
    rm -rf "$path"
    echo "已删除: $path"
  else
    echo "不存在，跳过: $path"
  fi
done

cat <<EOF
删除完成。
提醒:
  - 手工删除 \$GROOT_HOME/plugins/plugin.yaml 中该插件的 permission 键
  - 手工检查共享 $GROOT_HOME/plugins/.venv 中该插件新装的业务依赖
  - 重启 Groot 后才生效
EOF
