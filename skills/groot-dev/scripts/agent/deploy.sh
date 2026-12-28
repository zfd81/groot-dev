#!/usr/bin/env bash
# 把工作区 agents/ 下的 Agent 部署到本机 Groot 工作目录并渲染 __VAR__。
#
# 用法：./gd agent deploy [--dry-run|-n] [agent...]
#   - 省略 Agent 名：部署工作区 agents/ 下全部直接含 agent.md 的 Agent
#   - 指定 Agent 名：只部署列出的 Agent
# 机器相关配置来自工作区根 .groot-dev.yaml。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd agent deploy [--dry-run|-n] [agent...]

把工作区 agents/<agent>/ 同步到 $GROOT_HOME/agents/<agent>/ 并渲染 __VAR__ 占位符。
  --dry-run, -n   只预览（rsync itemize-changes），不写任何文件
  省略 Agent 名    部署 agents/ 下全部直接含 agent.md 的 Agent
  指定 Agent 名    只部署列出的 Agent

规则：
  - agents/ 下直接含 agent.md 的子目录 = Agent，目录名即 Agent 名
  - Agent 根级 README.md 是仓库侧文档，不部署；skills 下的 README.md 保留
  - 占位符 __VAR__ 取 .groot-dev.yaml 同名变量，未定义或为空时在预检阶段中止
  - 只在 agent.md、mcp/*.json、skills/*/SKILL.md 中渲染 __VAR__，其它文件原样复制
  - 增量覆盖、不删除目标目录中多出来的文件
  - 不自动重启 Groot；部署完成后按提示重启并冒烟
USAGE
}

DRY_RUN=0
TARGETS=()
for arg in "$@"; do
  case "$arg" in
    --dry-run|-n) DRY_RUN=1 ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "未知参数: $arg" >&2; usage >&2; exit 2 ;;
    *) TARGETS+=("$arg") ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"

if ! command -v rsync >/dev/null 2>&1; then
  echo "错误: 找不到 rsync，无法部署" >&2
  exit 1
fi
if [ -z "$GROOT_HOME" ] || [ ! -d "$GROOT_HOME" ]; then
  echo "错误: GROOT_HOME 不存在: ${GROOT_HOME:-<未配置>}（检查 .groot-dev.yaml 的 GROOT_HOME）" >&2
  exit 1
fi

agents_root="$workspace_root/agents"

# 解析目标
DEPLOY_ALL=0
AGENTS=()
if [ "${#TARGETS[@]}" -eq 0 ]; then
  DEPLOY_ALL=1
else
  for t in "${TARGETS[@]}"; do
    if ! printf '%s' "$t" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,30}$'; then
      echo "错误: Agent 名不合规（命名规则 ^[A-Za-z][A-Za-z0-9_-]{0,30}\$）: $t" >&2
      exit 1
    fi
    if [ "$t" = "groot" ]; then
      echo "错误: 保留名不能作为部署目标: $t" >&2
      exit 1
    fi
    if [ ! -f "$agents_root/$t/agent.md" ]; then
      echo "错误: 未知目标: ${t}（缺少 agents/${t}/agent.md）" >&2
      exit 1
    fi
    AGENTS+=("$t")
  done
fi

if [ "$DEPLOY_ALL" -eq 1 ] && [ -d "$agents_root" ]; then
  for dir in "$agents_root"/*/; do
    [ -d "$dir" ] || continue
    [ -f "$dir/agent.md" ] || continue
    AGENTS+=("$(basename "$dir")")
  done
fi

if [ "${#AGENTS[@]}" -eq 0 ]; then
  echo "错误: 未发现 Agent（agents/ 下没有直接含 agent.md 的目录；先用 ./gd agent new <agent> 创建）" >&2
  exit 1
fi

# 收集预检源文件
preflight_srcs=()
for name in "${AGENTS[@]}"; do
  adir="$agents_root/$name"
  preflight_srcs+=("$adir/agent.md")
  for f in "$adir"/mcp/*.json; do
    [ -f "$f" ] && preflight_srcs+=("$f")
  done
  for f in "$adir"/skills/*/SKILL.md; do
    [ -f "$f" ] && preflight_srcs+=("$f")
  done
done

if ! preflight_files "${preflight_srcs[@]}"; then
  echo "部署已中止：先补齐 .groot-dev.yaml 中的配置变量" >&2
  exit 1
fi

RSYNC=(rsync -a --exclude '.DS_Store' --exclude '.gitkeep' --exclude '/README.md')
if [ "$DRY_RUN" -eq 1 ]; then
  RSYNC+=(--dry-run --itemize-changes)
fi

deployed=()
for name in "${AGENTS[@]}"; do
  src="$agents_root/$name"
  dst="$GROOT_HOME/agents/$name"
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "[dry-run] 将部署 Agent: $name -> $dst"
    "${RSYNC[@]}" "$src/" "$dst/" || true
    continue
  fi
  mkdir -p "$dst"
  "${RSYNC[@]}" "$src/" "$dst/"
  # 只渲染本次从源同步过去的文件；目标目录里残留的旧文件不预检也不改写
  if [ -f "$dst/agent.md" ]; then
    render_file "$dst/agent.md" || exit 1
  fi
  for f in "$src"/mcp/*.json; do
    [ -f "$f" ] || continue
    render_file "$dst/mcp/$(basename "$f")" || exit 1
  done
  for f in "$src"/skills/*/SKILL.md; do
    [ -f "$f" ] || continue
    render_file "$dst/${f#"$src"/}" || exit 1
  done
  extra=""
  if [ -f "$dst/README.md" ]; then
    extra="${extra} README.md"
  fi
  for f in "$dst"/mcp/*.json; do
    [ -f "$f" ] || continue
    base="$(basename "$f")"
    if [ ! -f "$src/mcp/$base" ]; then
      extra="${extra} mcp/$base"
    fi
  done
  for d in "$dst"/skills/*/; do
    [ -d "$d" ] || continue
    sname="$(basename "$d")"
    if [ ! -d "$src/skills/$sname" ]; then
      extra="${extra} skills/$sname"
    fi
  done
  if [ -n "$extra" ]; then
    echo "提示: 目标目录 $dst 存在源目录没有的旧文件（未删除，避免误删运行期内容）:${extra}"
  fi
  deployed+=("$name")
done

if [ "$DRY_RUN" -eq 1 ]; then
  echo "[dry-run] 未写入任何文件"
  exit 0
fi

echo "已部署 Agent: ${deployed[*]} -> $GROOT_HOME/agents/"
echo
echo "生效方式："
echo "  - agent.md / mcp/*.json 改动需要重启 Groot"
echo "  - skills/ 改动下一次请求即生效"
echo "  - Agent 目录下的 README.md 是仓库侧文档，不随部署发布；目标目录若已有旧 README.md，请人工删除"
echo "  - 本脚本不自动重启 Groot：请先确认再重启"
echo "  - 部署后核对: curl -s ${GROOT_URL}/web/health | jq '.checks.mcp_servers'"
echo "  - 重启后冒烟验证: ./gd agent smoke <agent>"
