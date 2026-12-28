#!/usr/bin/env bash
# 初始化 Groot 开发工作区：写 .groot-dev.yaml、gd、工作区规则与 .gitignore。
set -euo pipefail

usage() {
  cat <<'USAGE'
用法: init.sh [--groot-home PATH] [--url URL] [--api-key KEY]
              [--skill-dir PATH] [--force]

在当前目录初始化 Groot 开发工作区（当前目录作为工作区根）：
  --groot-home PATH  本机 Groot 工作目录，默认 ~/.groot
  --url URL          本机 Groot 访问地址，默认 http://localhost:8080
  --api-key KEY      Groot API Key，默认空
  --skill-dir PATH   技能目录（默认按本脚本位置推导），写入 gd 的默认定位路径
  --force            已存在 .groot-dev.yaml 时覆盖重写（不加则保留原配置，仅补齐 gd/规则/.gitignore）

不创建 _tests/、不复制 .venv、不触碰 $GROOT_HOME、不建 plugins/ 或 agents/、不执行 git init、
不自动提交。其他资产变量（__VAR__ 占位符）不通过参数传入：需要时直接编辑 .groot-dev.yaml
追加同名 KEY: VALUE。
USAGE
}

groot_home_arg=""
base_url="http://localhost:8080"
api_key=""
skill_dir_arg=""
force=0

while [ $# -gt 0 ]; do
  case "$1" in
    --groot-home) [ $# -ge 2 ] || { usage >&2; exit 2; }; groot_home_arg="$2"; shift 2 ;;
    --url)        [ $# -ge 2 ] || { usage >&2; exit 2; }; base_url="$2"; shift 2 ;;
    --api-key)    [ $# -ge 2 ] || { usage >&2; exit 2; }; api_key="$2"; shift 2 ;;
    --skill-dir)  [ $# -ge 2 ] || { usage >&2; exit 2; }; skill_dir_arg="$2"; shift 2 ;;
    --force)      force=1; shift ;;
    -h|--help)    usage; exit 0 ;;
    *) echo "错误: 未知参数 $1" >&2; usage >&2; exit 2 ;;
  esac
done

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -n "$skill_dir_arg" ]; then
  if [ ! -d "$skill_dir_arg" ]; then
    echo "错误: 技能目录不存在: $skill_dir_arg" >&2
    exit 1
  fi
  skill_dir="$(cd "$skill_dir_arg" && pwd -P)"
else
  skill_dir="$(cd "$script_dir/.." && pwd -P)"
fi
templates_dir="$skill_dir/templates"
workspace="$(pwd -P)"

if [ ! -f "$templates_dir/gd" ] || [ ! -f "$templates_dir/workspace-rules.md" ]; then
  echo "错误: 技能模板目录不完整: $templates_dir" >&2
  exit 1
fi

# 1) 本机配置（已有配置且未 --force 时保留原文件，仅补齐 gd、规则与 .gitignore）
config_path="$workspace/.groot-dev.yaml"
existing_config=0
if [ -f "$config_path" ] && [ "$force" -ne 1 ]; then
  existing_config=1
  echo "提示: 已存在 ${config_path}，保留原配置（覆盖请加 --force）"
else
  groot_home_written="${groot_home_arg:-~/.groot}"
  {
    printf '%s\n' '# Groot 开发工作区配置（由 groot-dev init.sh 生成；扁平 YAML，值里不要出现 #）'
    printf '%s\n' '# 本文件已被 git 忽略（含本机路径与 Key，不要提交）；字段示例见技能目录 templates/config.example.yaml。'
    printf 'GROOT_HOME: %s\n' "$groot_home_written"
    printf 'GROOT_URL: %s\n' "$base_url"
    printf 'GROOT_API_KEY: "%s"\n' "$api_key"
    printf '%s\n' '# 资产（mcp/*.json、agent.md、skills/*/SKILL.md）里每出现一个 __VAR__ 占位符，'
    printf '%s\n' '# 就按占位符名字在这里追加一行同名 KEY: VALUE；变量名与取值由该 MCP/资产决定，没有固定清单。'
    printf '%s\n' '# ${ENV} 由 Groot 运行期展开，不写进本文件。'
  } > "$config_path"
fi

# 2) 入口命令 gd：每次用模板重新生成（内嵌技能目录绝对路径，755）
python3 - "$templates_dir/gd" "$workspace/gd" "$skill_dir" <<'PY'
import sys
from pathlib import Path

tpl, target, skill = sys.argv[1:4]
text = Path(tpl).read_text(encoding="utf-8").replace("@SKILL_DIR@", skill)
Path(target).write_text(text, encoding="utf-8")
Path(target).chmod(0o755)
PY

# 3) 工作区规则：缺失则复制；已有文件保留原文并追加带标记片段（幂等）
for agent_file in AGENTS.md CLAUDE.md; do
  target="$workspace/$agent_file"
  if [ ! -e "$target" ]; then
    cp "$templates_dir/workspace-rules.md" "$target"
  elif ! grep -q '<!-- groot-dev:start -->' "$target"; then
    if [ -s "$target" ] && [ "$(tail -c 1 "$target" | wc -l | tr -d ' ')" = "0" ]; then
      printf '\n' >> "$target"
    fi
    cat "$templates_dir/workspace-rules.md" >> "$target"
  fi
done

# 4) .gitignore：确保末尾换行后幂等追加条目
gitignore="$workspace/.gitignore"
[ -e "$gitignore" ] || : > "$gitignore"
if [ -s "$gitignore" ] && [ "$(tail -c 1 "$gitignore" | wc -l | tr -d ' ')" = "0" ]; then
  printf '\n' >> "$gitignore"
fi
for entry in \
  '.groot-dev.yaml' \
  '__pycache__/' \
  '*.py[cod]' \
  '.venv/' \
  '_tests/.venv/' \
  '.pytest_cache/' \
  'models/' \
  '.env' \
  '.DS_Store' \
  '.superpowers/' \
  'plugins/*/config.yaml' \
  'plugins/*/config.json'; do
  if ! grep -qxF "$entry" "$gitignore"; then
    printf '%s\n' "$entry" >> "$gitignore"
  fi
done

# 5) 环境检查
if ! command -v groot >/dev/null 2>&1; then
  echo "警告: PATH 中找不到 groot 命令；创建与发布插件前需要安装并初始化 Groot" >&2
fi

found_sp=0
for sp_root in "${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "$HOME/.agents" "$HOME/.codex"; do
  [ -d "$sp_root" ] || continue
  if find "$sp_root" -maxdepth 6 -iname '*superpowers*' -print -quit 2>/dev/null | grep -q .; then
    found_sp=1
    break
  fi
done
if [ "$found_sp" -ne 1 ]; then
  echo "提示: 未检测到 Superpowers（或兼容技能集）；可在所用 agent 中安装 Superpowers（如 superpowers@claude-plugins-official 或对应 agent 的 skills/plugins 机制）" >&2
fi

if [ "$existing_config" -eq 1 ]; then
  echo "已接入 Groot 开发工作区（保留已有配置）: $workspace"
else
  echo "已初始化 Groot 开发工作区: $workspace"
fi
cat <<EOF
  配置:       $workspace/.groot-dev.yaml（已 git 忽略，不要提交）
  入口命令:   $workspace/gd
  工作区规则: $workspace/AGENTS.md、$workspace/CLAUDE.md
  源码缓存:   \${XDG_CACHE_HOME:-~/.cache}/groot-dev/groot-src

下一步:
  1. 创建插件: ./gd plugin new <插件名>（首次会惰性准备 _tests/ 测试环境）
  2. 创建 Agent: ./gd agent new <agent>
  3. 查看用法: ./gd help

EOF
