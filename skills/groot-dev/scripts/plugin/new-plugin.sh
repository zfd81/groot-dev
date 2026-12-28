#!/usr/bin/env bash
# 创建插件：插件名原样作为工作区 plugins/<插件名> 目录名与宿主目录名，不做 -/_ 换算。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd plugin new <插件名>

插件名同时是工作区 plugins/<插件名> 目录名和宿主目录名，如 aa-bb 或 aa_bb，原样使用不做转换。
名称需匹配 ^[a-z0-9][a-z0-9_-]*$，且不能是 healthz；也不能与 plugins/ 下已有插件归一（-/_）后重名。
创建流程:
  1. groot plugins create <name>       # 二进制内嵌模板
  2. 把 $GROOT_HOME/plugins/<name> 移入工作区 plugins/<name>
  3. 把工作区 plugins/<name> 真实复制回 $GROOT_HOME/plugins/<name>
  4. 创建 _tests/<name>/、插件 README.md 骨架并准备测试环境
USAGE
}

case "${1:-}" in
  ""|-h|--help) usage; [ -n "${1:-}" ] || exit 1; exit 0 ;;
esac

name="$1"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# _env.sh 内部 source ../_common.sh（工作区配置、templates_dir 等）并提供 ensure_test_env
# shellcheck source=/dev/null
. "$script_dir/_env.sh"

if [[ ! "$name" =~ ^[a-z0-9][a-z0-9_-]*$ ]]; then
  echo "错误: 插件名 '$name' 不符合命名规则 ^[a-z0-9][a-z0-9_-]*$" >&2
  exit 1
fi
if [ "$name" = "healthz" ]; then
  echo "错误: healthz 是 SDK 保留名，不能作为插件名" >&2
  exit 1
fi

if [ -e "$workspace_root/plugins/$name" ] || [ -L "$workspace_root/plugins/$name" ]; then
  echo "错误: 工作区中已存在插件目录 $workspace_root/plugins/${name}" >&2
  exit 1
fi

normalized="${name//_/-}"
for dir in "$workspace_root/plugins"/*/; do
  [ -d "$dir" ] || continue
  existing="$(basename "$dir")"
  if [ "${existing//_/-}" = "$normalized" ]; then
    echo "错误: 插件名 '$name' 与已有插件 '$existing' 归一后重名（- 与 _ 换算后相同），不能共存" >&2
    exit 1
  fi
done

if [ -e "$plugins_dir/$name" ] || [ -L "$plugins_dir/$name" ]; then
  echo "错误: 宿主插件目录已存在 $plugins_dir/${name}，请先确认并清理" >&2
  exit 1
fi
if [ ! -d "$plugins_dir" ]; then
  echo "错误: 插件环境未初始化: $plugins_dir 不存在（检查 .groot-dev.yaml 的 GROOT_HOME，或运行 groot plugins init）" >&2
  exit 1
fi
if [ ! -x "$plugins_dir/.venv/bin/python" ]; then
  echo "错误: 共享测试环境不存在: $plugins_dir/.venv/bin/python；先执行 groot plugins init 创建 Groot 插件环境" >&2
  exit 1
fi
if ! command -v groot >/dev/null 2>&1; then
  echo "错误: 找不到 groot 命令（检查 PATH）" >&2
  exit 1
fi
if ! command -v rsync >/dev/null 2>&1; then
  echo "错误: 找不到 rsync，无法发布插件（创建前检查，避免只建到工作区）" >&2
  exit 1
fi

echo "==> groot plugins create $name"
groot plugins create "$name"

if [ ! -d "$plugins_dir/$name" ]; then
  echo "错误: groot plugins create 未生成目录 $plugins_dir/${name}" >&2
  exit 1
fi

echo "==> 移入工作区 plugins/$name"
mkdir -p "$workspace_root/plugins"
mv "$plugins_dir/$name" "$workspace_root/plugins/$name"

echo "==> 复制回宿主真实目录（名称保持 ${name}）"
"$script_dir/publish-plugin.sh" "$name"

mkdir -p "$workspace_root/_tests/$name"

readme="$workspace_root/plugins/$name/README.md"
if [ ! -e "$readme" ] && [ -f "$templates_dir/plugin/plugin-readme.md" ]; then
  python3 - "$templates_dir/plugin/plugin-readme.md" "$readme" "$name" <<'PY'
import sys
from pathlib import Path
tpl, target, name = sys.argv[1:4]
text = Path(tpl).read_text(encoding="utf-8").replace("<插件名>", name)
Path(target).write_text(text, encoding="utf-8")
PY
fi

echo "==> 准备测试环境"
ensure_test_env

cat <<EOF
已创建插件 ${name}
  源码目录: $workspace_root/plugins/$name
  宿主目录: $plugins_dir/${name}（真实目录）
  测试目录: $workspace_root/_tests/$name
  用户手册: $readme
  访问路径: ${GROOT_URL}/plugins/$name

下一步:
  1. 编辑 plugins/$name/app/main.py、plugins/$name/README.md，按需补 config.example.yaml 与 requirements.txt
  2. 快速调试: ./gd plugin dev $name
  3. 重启 Groot 后通过 ${GROOT_URL}/plugins/$name 联调
  4. 改动后重新 ./gd plugin publish $name 再重启 Groot
  5. 权限配置按 README 手工写入 \$GROOT_HOME/plugins/plugin.yaml 并重启
EOF
