# 被其它脚本 source，不直接执行：定位技能目录与工作区并加载 .groot-dev.yaml。
# 工作区 = 包含 .groot-dev.yaml 的目录；GROOT_DEV_WORKSPACE 可显式指定，否则从 $PWD 向上查找。
# 配置只支持扁平 YAML（顶层 KEY: value），不引入 yq/PyYAML。
shopt -u patsub_replacement 2>/dev/null || true

scripts_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
skill_dir="$(cd "$scripts_dir/.." && pwd)"
templates_dir="$skill_dir/templates"

_find_workspace() {
  local dir
  if [ -n "${GROOT_DEV_WORKSPACE:-}" ]; then
    if [ -d "$GROOT_DEV_WORKSPACE" ] && [ -f "$GROOT_DEV_WORKSPACE/.groot-dev.yaml" ]; then
      (cd "$GROOT_DEV_WORKSPACE" && pwd -P)
      return 0
    fi
    if [ -d "$GROOT_DEV_WORKSPACE" ]; then
      echo "错误: GROOT_DEV_WORKSPACE 不是工作区（目录里缺少 .groot-dev.yaml）: $GROOT_DEV_WORKSPACE" >&2
    else
      echo "错误: GROOT_DEV_WORKSPACE 指向的目录不存在: $GROOT_DEV_WORKSPACE" >&2
    fi
    return 1
  fi
  dir="$(pwd -P)"
  while :; do
    if [ -f "$dir/.groot-dev.yaml" ]; then
      printf '%s\n' "$dir"
      return 0
    fi
    if [ "$dir" = "/" ] || [ -z "$dir" ]; then
      break
    fi
    dir="$(dirname "$dir")"
  done
  echo "错误: 当前目录不在 Groot 开发工作区（向上找不到 .groot-dev.yaml）；先在目标目录运行 bash <技能目录>/scripts/init.sh 初始化工作区，或设置 GROOT_DEV_WORKSPACE" >&2
  return 1
}

workspace_root="$(_find_workspace)" || exit 1
config_file="$workspace_root/.groot-dev.yaml"

# config_get KEY：输出配置值；未找到时返回 1。支持 ~ / ${HOME} / $HOME 展开与去引号、行内注释。
config_get() {
  local want="${1:-}" line key value
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    case "$line" in ''|'#'*) continue ;; esac
    case "$line" in *:*) ;; *) continue ;; esac
    key="${line%%:*}"
    value="${line#*:}"
    key="${key#"${key%%[![:space:]]*}"}"
    key="${key%"${key##*[![:space:]]}"}"
    value="${value#"${value%%[![:space:]]*}"}"
    value="${value%%#*}"
    value="${value%"${value##*[![:space:]]}"}"
    case "$value" in
      \"*\") value="${value#\"}"; value="${value%\"}" ;;
      \'*\') value="${value#\'}"; value="${value%\'}" ;;
    esac
    [ "$key" = "$want" ] || continue
    value="${value//\$\{HOME\}/$HOME}"
    value="${value//\$HOME/$HOME}"
    case "$value" in
      "~") value="$HOME" ;;
      "~/"*) value="$HOME/${value#\~/}" ;;
    esac
    printf '%s' "$value"
    return 0
  done < "$config_file"
  return 1
}

GROOT_HOME="$(config_get GROOT_HOME || printf '')"
GROOT_URL="$(config_get GROOT_URL || printf '')"
GROOT_API_KEY="$(config_get GROOT_API_KEY || printf '')"

if [ -z "$GROOT_HOME" ]; then
  echo "错误: $config_file 缺少 GROOT_HOME" >&2
  exit 1
fi
if [ -z "$GROOT_URL" ]; then
  echo "错误: $config_file 缺少 GROOT_URL" >&2
  exit 1
fi

# 相对路径按工作区根解析（~ 与 $HOME 已由 config_get 展开）
case "$GROOT_HOME" in
  /*) ;;
  *) GROOT_HOME="$workspace_root/$GROOT_HOME" ;;
esac

GROOT_SOURCE_CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/groot-dev/groot-src"
plugins_dir="$GROOT_HOME/plugins"
agents_dir="$GROOT_HOME/agents"

export GROOT_HOME GROOT_URL GROOT_API_KEY GROOT_SOURCE_CACHE_DIR
export GROOT_DEV_WORKSPACE="$workspace_root"
export GROOT_DEV_SKILL="$skill_dir"

# preflight_files FILE...：扫描文件里的 __VAR__ 占位符，变量未定义或为空则报错返回非 0，不写文件。
preflight_files() {
  local f line rest var failed=0 value
  for f in "$@"; do
    [ -f "$f" ] || continue
    while IFS= read -r line || [ -n "$line" ]; do
      rest="$line"
      while [[ "$rest" =~ __([A-Z][A-Z0-9_]*)__ ]]; do
        var="${BASH_REMATCH[1]}"
        if ! value="$(config_get "$var")"; then
          echo "未定义的配置变量: ${var}（出现在 ${f}；请在 .groot-dev.yaml 中补上）" >&2
          failed=1
        elif [ -z "$value" ]; then
          echo "配置变量为空: ${var}（出现在 ${f}；请在 .groot-dev.yaml 中填写）" >&2
          failed=1
        fi
        rest="${rest//"${BASH_REMATCH[0]}"/}"
      done
    done < "$f"
  done
  return "$failed"
}

# render_file FILE：把 FILE 中的 __VAR__ 替换为 .groot-dev.yaml 同名变量值（原地写回，保留 ${VAR}，保留文件权限位）。
render_file() {
  local f="$1" line rest var value placeholder new tmp mode
  [ -f "$f" ] || return 0
  mode="$(stat -f '%Lp' "$f" 2>/dev/null || stat -c '%a' "$f" 2>/dev/null || true)"
  tmp="$(mktemp "${f}.render.XXXXXX")" || return 1
  while IFS= read -r line || [ -n "$line" ]; do
    rest="$line"
    while [[ "$rest" =~ __([A-Z][A-Z0-9_]*)__ ]]; do
      placeholder="${BASH_REMATCH[0]}"
      var="${BASH_REMATCH[1]}"
      if ! value="$(config_get "$var")"; then
        rm -f "$tmp"
        echo "未定义的配置变量: ${var}（出现在 ${f}；请在 .groot-dev.yaml 中补上）" >&2
        return 1
      fi
      if [ -z "$value" ]; then
        rm -f "$tmp"
        echo "配置变量为空: ${var}（出现在 ${f}；请在 .groot-dev.yaml 中填写）" >&2
        return 1
      fi
      new="${rest//"$placeholder"/$value}"
      if [ "$new" = "$rest" ]; then
        rm -f "$tmp"
        echo "占位符无法替换: ${placeholder}（出现在 ${f}）" >&2
        return 1
      fi
      rest="$new"
    done
    printf '%s\n' "$rest" >> "$tmp"
  done < "$f"
  if [ -n "$mode" ]; then
    chmod "$mode" "$tmp" 2>/dev/null || true
  fi
  mv "$tmp" "$f"
}
