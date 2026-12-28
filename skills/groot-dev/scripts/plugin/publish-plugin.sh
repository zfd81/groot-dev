#!/usr/bin/env bash
# 把工作区 plugins/<插件名> 真实复制到 $GROOT_HOME/plugins：插件名即目录名，原样使用。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd plugin publish <插件名>
      ./gd plugin publish --all

插件名即工作区 plugins/ 下的目录名，原样使用不做转换；宿主目录名与插件名相同。
发布前检查与 plugins/ 下其它插件 -/_ 归一后是否重名（与 --all 相同）。
发布时先把插件复制到宿主插件目录下的临时目录，成功后整体替换，不创建目录软链。
config.json / config.yaml 与 models/ 会一起复制；README.md 与 config.example.* 不复制。
宿主里的修改会被下次发布覆盖。复制或替换失败时保留原有插件，不留半成品。
--all 扫描工作区 plugins/ 下的插件目录（不以 _/. 开头），先做名称与 -/_ 归一重名预检，
有冲突时不发布任何插件。
USAGE
}

case "${1:-}" in
  ""|-h|--help) usage; [ -n "${1:-}" ] || exit 1; exit 0 ;;
esac

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"

if [ ! -d "$plugins_dir" ]; then
  echo "错误: 插件环境未初始化: $plugins_dir 不存在（检查 .groot-dev.yaml 的 GROOT_HOME，或运行 groot plugins init）" >&2
  exit 1
fi
if ! command -v rsync >/dev/null 2>&1; then
  echo "错误: 找不到 rsync，无法发布插件" >&2
  exit 1
fi

validate_name() {
  local name="$1"
  if [[ ! "$name" =~ ^[a-z0-9][a-z0-9_-]*$ ]]; then
    echo "错误: 插件名 '$name' 不符合命名规则 ^[a-z0-9][a-z0-9_-]*$" >&2
    return 1
  fi
  if [ "$name" = "healthz" ]; then
    echo "错误: healthz 是 SDK 保留名，不能作为插件名" >&2
    return 1
  fi
}

publish_one() {
  local name="$1" src dst stage backup
  src="$workspace_root/plugins/$name"
  dst="$plugins_dir/$name"
  if [ ! -d "$src" ]; then
    echo "错误: 插件目录不存在: ${src}（插件 ${name}）" >&2
    return 1
  fi
  if [ ! -f "$src/app/__init__.py" ] || [ ! -f "$src/app/main.py" ] || [ ! -f "$src/requirements.txt" ]; then
    echo "错误: $src 不是有效插件（缺少 app/__init__.py、app/main.py 或 requirements.txt）" >&2
    return 1
  fi
  if [ -L "$dst" ]; then
    :
  elif [ -e "$dst" ] && [ ! -d "$dst" ]; then
    echo "错误: $dst 已存在且不是目录，拒绝覆盖" >&2
    return 1
  fi

  stage="$plugins_dir/.$name.publish.$$"
  backup="$plugins_dir/.$name.old.$$"
  rm -rf "$stage" "$backup"
  if ! mkdir -p "$stage"; then
    echo "错误: 无法创建临时发布目录 $stage" >&2
    return 1
  fi
  if ! rsync -a \
      --exclude '.git' --exclude '__pycache__' --exclude '*.pyc' \
      --exclude '.DS_Store' --exclude '.venv' \
      --exclude 'README.md' --exclude 'config.example.*' \
      "$src/" "$stage/"; then
    rm -rf "$stage"
    echo "错误: 复制 $name 失败，原有插件未改动" >&2
    return 1
  fi
  if [ ! -f "$stage/app/main.py" ] || [ ! -f "$stage/requirements.txt" ]; then
    rm -rf "$stage"
    echo "错误: 复制结果不完整，原有插件未改动" >&2
    return 1
  fi

  if [ -L "$dst" ]; then
    if ! rm -f "$dst" || [ -L "$dst" ]; then
      rm -rf "$stage"
      echo "错误: 无法移除旧软链 ${dst}，原有插件未改动" >&2
      return 1
    fi
    echo "已移除旧软链: $dst"
  elif [ -d "$dst" ]; then
    if ! mv "$dst" "$backup"; then
      rm -rf "$stage"
      echo "错误: 无法备份旧副本 ${dst}，原有插件未改动" >&2
      return 1
    fi
  fi

  if ! mv "$stage" "$dst"; then
    if [ -d "$backup" ]; then
      if ! mv "$backup" "$dst"; then
        echo "错误: 替换失败且无法恢复，旧副本保留在 $backup" >&2
      fi
    fi
    rm -rf "$stage"
    echo "错误: 无法安装新副本到 $dst" >&2
    return 1
  fi
  rm -rf "$backup"
  if [ -L "$dst" ] || [ ! -d "$dst" ]; then
    echo "错误: 发布后 $dst 不是真实目录" >&2
    return 1
  fi
  echo "已发布: $name -> $dst"
}

if [ "$1" = "--all" ]; then
  if [ ! -d "$workspace_root/plugins" ]; then
    echo "错误: 工作区内未发现插件（plugins/ 下没有插件目录）" >&2
    exit 1
  fi
  repo_names=()
  for dir in "$workspace_root/plugins"/*/; do
    [ -d "$dir" ] || continue
    name="$(basename "$dir")"
    case "$name" in
      _*|.*) continue ;;
    esac
    repo_names+=("$name")
  done
  if [ "${#repo_names[@]}" -eq 0 ]; then
    echo "错误: 工作区内未发现插件（plugins/ 下没有插件目录）" >&2
    exit 1
  fi

  failed=0
  checked=()
  for name in ${repo_names[@]+"${repo_names[@]}"}; do
    validate_name "$name" || failed=1
    norm="${name//_/-}"
    for prev in ${checked[@]+"${checked[@]}"}; do
      if [ "${prev//_/-}" = "$norm" ]; then
        echo "错误: $name 与 $prev 归一后重名（- 与 _ 换算后相同），Groot 会把它们标记为无效插件" >&2
        failed=1
      fi
    done
    checked+=("$name")
  done
  if [ "$failed" -ne 0 ]; then
    echo "名称预检未通过，未发布任何插件" >&2
    exit 1
  fi

  for name in ${repo_names[@]+"${repo_names[@]}"}; do
    publish_one "$name" || failed=1
  done
  if [ "$failed" -ne 0 ]; then
    echo "部分插件未发布，请按上面的错误处理" >&2
    exit 1
  fi
else
  name="$1"
  validate_name "$name" || exit 1
  for dir in "$workspace_root/plugins"/*/; do
    [ -d "$dir" ] || continue
    other="$(basename "$dir")"
    case "$other" in
      _*|.*) continue ;;
    esac
    if [ "$other" != "$name" ] && [ "${other//_/-}" = "${name//_/-}" ]; then
      echo "错误: $name 与 $other 归一后重名（- 与 _ 换算后相同），不能共存" >&2
      exit 1
    fi
  done
  publish_one "$name"
fi

echo "完成。改动插件代码后需要重新 ./gd plugin publish <插件名> 并重启 Groot 才会生效。"
