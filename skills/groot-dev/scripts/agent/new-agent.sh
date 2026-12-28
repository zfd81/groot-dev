#!/usr/bin/env bash
# 创建 Agent 骨架：<工作区>/agents/<agent>/{agent.md,README.md,mcp/,skills/}。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: ./gd agent new <agent>

在当前 Groot 开发工作区 agents/<agent>/ 创建 Agent 骨架：
  agents/<agent>/agent.md      系统提示词与 frontmatter 骨架（替换 @AGENT_NAME@）
  agents/<agent>/README.md     使用手册骨架（7 节固定骨架）
  agents/<agent>/mcp/          MCP 配置目录
  agents/<agent>/skills/       Skill 目录

Agent 名即目录名：匹配 ^[A-Za-z][A-Za-z0-9_-]{0,30}$，不能是保留名 groot。
插件与 Agent 分属 plugins/ 与 agents/ 两个容器，允许同名。
模板：技能目录 templates/agent/agent.md、templates/agent/agent-readme.md、templates/agent/skill.md。
USAGE
}

case "${1:-}" in
  ""|-h|--help)
    usage
    [ -n "${1:-}" ] || exit 1
    exit 0
    ;;
esac
if [ $# -ne 1 ]; then
  echo "错误: 只能指定一个 Agent 名" >&2
  usage >&2
  exit 2
fi

name="$1"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=/dev/null
. "$script_dir/../_common.sh"

if ! printf '%s' "$name" | grep -Eq '^[A-Za-z][A-Za-z0-9_-]{0,30}$'; then
  echo "错误: Agent 名 '$name' 不符合命名规则 '^[A-Za-z][A-Za-z0-9_-]{0,30}\$'（最长 31 字符）" >&2
  exit 1
fi
if [ "$name" = "groot" ]; then
  echo "错误: groot 是平台保留名，不能作为 Agent 名" >&2
  exit 1
fi

agent_dir="$workspace_root/agents/$name"
if [ -e "$agent_dir" ] || [ -L "$agent_dir" ]; then
  # 没有 agent.md 的目录不是 Agent（如辅助目录）：空目录可忽略后复用，
  # 其余已存在的目标一律报错，避免覆盖已有内容。
  if [ -d "$agent_dir" ] && [ ! -L "$agent_dir" ] \
    && [ ! -e "$agent_dir/agent.md" ] \
    && [ -z "$(ls -A "$agent_dir" 2>/dev/null || true)" ]; then
    :
  else
    echo "错误: 工作区中已存在目标 $agent_dir" >&2
    exit 1
  fi
fi

tpl_dir="$templates_dir/agent"
for tpl in agent.md agent-readme.md; do
  if [ ! -f "$tpl_dir/$tpl" ]; then
    echo "错误: 技能模板缺失: $tpl_dir/$tpl" >&2
    exit 1
  fi
done

mkdir -p "$workspace_root/agents"
mkdir -p "$agent_dir/mcp" "$agent_dir/skills"

python3 - "$tpl_dir/agent.md" "$agent_dir/agent.md" "$name" <<'PY'
import sys
from pathlib import Path
tpl, target, name = sys.argv[1:4]
text = Path(tpl).read_text(encoding="utf-8").replace("@AGENT_NAME@", name)
Path(target).write_text(text, encoding="utf-8")
PY
python3 - "$tpl_dir/agent-readme.md" "$agent_dir/README.md" "$name" <<'PY'
import sys
from pathlib import Path
tpl, target, name = sys.argv[1:4]
text = Path(tpl).read_text(encoding="utf-8").replace("@AGENT_NAME@", name)
Path(target).write_text(text, encoding="utf-8")
PY

cat <<EOF
已创建 Agent 骨架: $agent_dir
  agent.md   系统提示词与 frontmatter 骨架
  README.md  使用手册骨架（7 节，逐节补齐后删除 TODO）
  mcp/       MCP 配置（模板见技能目录 templates/agent/mcp-*.json）
  skills/    Skill 目录（模板见技能目录 templates/agent/skill.md）

下一步:
  1. 补全 agent.md 与 README.md
  2. 校验: ./gd agent check $name
  3. 部署: ./gd agent deploy ${name}，然后重启 Groot
  4. 冒烟: ./gd agent smoke $name
EOF
