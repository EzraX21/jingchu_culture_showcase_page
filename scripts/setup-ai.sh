#!/usr/bin/env bash
#
# 一键配置 AI（DeepSeek 或任意 OpenAI 兼容 LLM）
# 用法：
#   ./scripts/setup-ai.sh                              # 交互式输入 API Key
#   ./scripts/setup-ai.sh --key sk-xxx                 # 命令行传入
#   LLM_API_KEY=sk-xxx ./scripts/setup-ai.sh           # 环境变量传入
#   ./scripts/setup-ai.sh --base-url https://api.deepseek.com/v1 --model deepseek-chat --key sk-xxx
#
# 行为：
#   1. 若根目录无 .env，则从 .env.example 复制生成
#   2. 写入 LLM_BASE_URL / LLM_MODEL / LLM_API_KEY（保留其它配置项）
#   3. 调用一次 /chat/completions 验证凭据是否可用
#
# 说明：.env 已被 .gitignore 忽略，脚本不会把 API Key 写入仓库。
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT/.env"
ENV_EXAMPLE="$ROOT/.env.example"

BASE_URL="${LLM_BASE_URL:-https://api.deepseek.com/v1}"
MODEL="${LLM_MODEL:-deepseek-chat}"
API_KEY="${LLM_API_KEY:-}"
SKIP_VERIFY=0

usage() {
  cat <<'EOF'
用法: ./scripts/setup-ai.sh [选项]

选项:
  --base-url URL    OpenAI 兼容接口地址（默认 https://api.deepseek.com/v1）
  --model NAME      模型名（默认 deepseek-chat）
  --key KEY         API Key（也可用环境变量 LLM_API_KEY，或运行后交互输入）
  --skip-verify     只写配置，不调用模型验证
  -h, --help        显示帮助

示例:
  ./scripts/setup-ai.sh --key sk-xxxx
  ./scripts/setup-ai.sh --base-url https://api.moonshot.cn/v1 --model moonshot-v1-8k --key sk-xxxx
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --base-url) BASE_URL="${2:-}"; shift 2 ;;
    --model) MODEL="${2:-}"; shift 2 ;;
    --key) API_KEY="${2:-}"; shift 2 ;;
    --skip-verify) SKIP_VERIFY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "错误：未知参数 $1（用 --help 查看用法）" >&2; exit 2 ;;
  esac
done

# 去掉结尾斜杠，避免拼出 //chat/completions
BASE_URL="${BASE_URL%/}"

if [[ -z "$BASE_URL" ]]; then
  echo "错误：BASE_URL 不能为空" >&2
  exit 2
fi
if [[ -z "$MODEL" ]]; then
  echo "错误：模型名不能为空" >&2
  exit 2
fi

if [[ -z "$API_KEY" ]]; then
  if [[ -t 0 ]]; then
    # 交互式输入，不回显
    read -rsp "请输入 API Key（输入不回显）: " API_KEY
    echo
  else
    echo "错误：未提供 API Key。请用 --key KEY 或环境变量 LLM_API_KEY。" >&2
    exit 2
  fi
fi
if [[ -z "$API_KEY" ]]; then
  echo "错误：API Key 不能为空" >&2
  exit 2
fi

# 1. 生成 .env
if [[ ! -f "$ENV_FILE" ]]; then
  cp "$ENV_EXAMPLE" "$ENV_FILE"
  echo "✓ 已从 .env.example 生成 .env"
fi

# 2. 写入/更新三个变量（保留其余配置）
set_var() {
  local key="$1" value="$2" file="$3"
  if grep -qE "^[[:space:]]*${key}=" "$file"; then
    # 值含特殊字符时用 | 分隔符做安全替换
    awk -v key="$key" -v val="$value" \
      'BEGIN{FS=OFS="="} $1==key{$0=key"="val} {print}' "$file" > "$file.tmp"
    mv "$file.tmp" "$file"
  else
    printf '%s=%s\n' "$key" "$value" >> "$file"
  fi
}
set_var LLM_BASE_URL "$BASE_URL" "$ENV_FILE"
set_var LLM_MODEL "$MODEL" "$ENV_FILE"
set_var LLM_API_KEY "$API_KEY" "$ENV_FILE"
echo "✓ 已写入 .env："
grep -E '^LLM_(BASE_URL|MODEL)=' "$ENV_FILE" | sed 's/^/    /'
grep -E '^LLM_API_KEY=' "$ENV_FILE" | sed -E 's/=(.{6}).*/=\1****/' | sed 's/^/    /'

# 3. 连通性验证
if [[ "$SKIP_VERIFY" == "1" ]]; then
  echo "✓ 已跳过验证（--skip-verify）。启动后端：python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"
  exit 0
fi

echo -n "→ 验证模型连通性… "
HTTP_CODE="$(curl -sS -m 40 -o /tmp/setup-ai-verify.json -w '%{http_code}' \
  "$BASE_URL/chat/completions" \
  -H "Authorization: Bearer $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"只回复：OK\"}],\"max_tokens\":8}")"

if [[ "$HTTP_CODE" == "200" ]]; then
  REPLY_TEXT="$(python3 -c 'import json,sys;d=json.load(open("/tmp/setup-ai-verify.json"));print((d["choices"][0]["message"]["content"] or "").strip())' 2>/dev/null || echo '')"
  rm -f /tmp/setup-ai-verify.json
  echo "成功${REPLY_TEXT:+（模型回复：$REPLY_TEXT）}"
  echo
  echo "全部就绪。启动后端后即可使用："
  echo "  python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000"
  echo "  前端开发：npm run dev"
else
  echo "失败（HTTP $HTTP_CODE）"
  echo "响应：$(head -c 400 /tmp/setup-ai-verify.json 2>/dev/null || echo '无')"
  rm -f /tmp/setup-ai-verify.json
  echo
  echo "请检查 BASE_URL / MODEL / API Key 是否正确。" >&2
  exit 1
fi
