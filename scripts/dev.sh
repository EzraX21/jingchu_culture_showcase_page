#!/usr/bin/env bash
#
# 一键启动：后端（自动创建 .venv 并装依赖）+ 前端 Vite
# 用法：./scripts/dev.sh
# 端口：读取 .env 的 PORT（默认 8000）；Vite 固定 5173 并把 /api 代理到该端口
# 停止：Ctrl+C 会同时关闭后端
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python3}"
VENV="$ROOT/.venv"

if [[ ! -x "$VENV/bin/python" ]]; then
  echo "→ 创建虚拟环境 .venv"
  "$PY" -m venv "$VENV"
fi
PYBIN="$VENV/bin/python"

if ! "$PYBIN" -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "→ 安装后端依赖（首次较慢）"
  "$PYBIN" -m pip install -q -r backend/requirements.txt
fi

PORT="$(grep -E '^[[:space:]]*PORT=' .env 2>/dev/null | tail -1 | cut -d= -f2- | tr -d '"' || true)"
PORT="${PORT:-8000}"
echo "→ 后端端口：$PORT"

"$PYBIN" -m backend.main &
BACKEND_PID=$!
cleanup() { kill "$BACKEND_PID" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

# 等后端就绪（最多 15 秒）
for _ in $(seq 1 30); do
  if curl -s -m 1 -o /dev/null "http://127.0.0.1:$PORT/api/health"; then
    echo "→ 后端已就绪：http://127.0.0.1:$PORT/api/health"
    break
  fi
  sleep 0.5
done

echo "→ 启动前端：http://localhost:5173"
npm run dev
