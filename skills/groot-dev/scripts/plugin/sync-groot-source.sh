#!/usr/bin/env bash
# 同步 Groot 官方源码（GitHub master）到用户级缓存：只读参考，不含 .git。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: sync-groot-source.sh

Groot 只维护 master 分支，本脚本始终从 https://github.com/zfd81/groot.git 同步 master：
  - 每次浅克隆 master 到临时目录，再整体替换用户缓存目录
  - 缓存位置: ${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src
  - 目标目录不含 .git，也不保留任何未提交/未跟踪文件
  - 同步失败时保留原有缓存不变
USAGE
}

case "${1:-}" in
  "" ) ;;
  -h|--help) usage; exit 0 ;;
  *) echo "错误: 本脚本不接受参数，始终同步 master" >&2; exit 1 ;;
esac

for tool in git tar; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "错误: 找不到 $tool 命令" >&2
    exit 1
  fi
done

repo_url="https://github.com/zfd81/groot.git"
branch="master"
cache_dir="${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src"

if [ "$cache_dir" = "/" ] || [ "$cache_dir" = "$HOME" ]; then
  echo "错误: 缓存目录不安全，拒绝覆盖: $cache_dir" >&2
  exit 1
fi

tmp="$(mktemp -d)"
parent="$(dirname "$cache_dir")"
stage=""
backup=""
cleanup() {
  rm -rf "$tmp"
  if [ -n "$stage" ]; then rm -rf "$stage"; fi
  if [ -n "$backup" ]; then rm -rf "$backup"; fi
}
trap cleanup EXIT

echo "==> 浅克隆 $branch 到临时目录"
clone_ok=0
for attempt in 1 2 3; do
  echo "    第 $attempt/3 次尝试"
  if git clone --depth 1 --single-branch --branch "$branch" "$repo_url" "$tmp/src"; then
    clone_ok=1
    break
  fi
  rm -rf "$tmp/src"
  if [ "$attempt" -lt 3 ]; then
    echo "    克隆中断，5 秒后重试" >&2
    sleep 5
  fi
done
if [ "$clone_ok" -ne 1 ]; then
  echo "错误: 克隆 $repo_url 失败（已重试 3 次）；原有缓存未改动" >&2
  exit 1
fi

echo "==> 生成源码快照（不含 .git）"
mkdir -p "$parent"
stage="$(mktemp -d "$parent/.groot-src.XXXXXX")"
if ! git -C "$tmp/src" archive --format=tar HEAD | tar -xf - -C "$stage"; then
  echo "错误: 生成源码快照失败；原有缓存未改动" >&2
  exit 1
fi

if [ -e "$cache_dir" ] || [ -L "$cache_dir" ]; then
  backup="$parent/.groot-src.old.$$"
  rm -rf "$backup"
  if ! mv "$cache_dir" "$backup"; then
    echo "错误: 无法备份原有缓存 ${cache_dir}；原有缓存未改动" >&2
    exit 1
  fi
fi
if ! mv "$stage" "$cache_dir"; then
  if [ -n "$backup" ]; then
    if mv "$backup" "$cache_dir"; then
      backup=""
    else
      echo "错误: 替换缓存失败且无法恢复旧缓存，旧副本保留在 $backup" >&2
      backup=""
    fi
  fi
  echo "错误: 无法安装新源码缓存到 $cache_dir" >&2
  exit 1
fi
stage=""
if [ -n "$backup" ]; then
  rm -rf "$backup"
  backup=""
fi

echo "源码缓存: $cache_dir"
git -C "$tmp/src" log -1 --format='当前源码: %h %s'
