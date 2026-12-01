#!/usr/bin/env bash
# 服务器端一键更新脚本（在项目根目录执行）
# 用法：
#   bash deploy/deploy.sh              # 安装依赖 + 构建前端 + 重启服务
#   SKIP_FRONTEND=1 bash deploy/deploy.sh   # 前端已在本机构建并上传 dist 时跳过 npm
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/jju-employment}"
SERVICE_NAME="${SERVICE_NAME:-jju-employment}"
PORT="${PORT:-8090}"
PYTHON_BIN="${PYTHON_BIN:-python3.11}"

cd "$APP_DIR"

echo "==> 1/6 检查运行目录"
test -d backend/app || { echo "找不到 backend/app，请确认 APP_DIR=$APP_DIR"; exit 1; }
mkdir -p backend/data/resumes backend/logs

echo "==> 2/6 准备 Python 虚拟环境"
if [ ! -x backend/.venv/bin/python ]; then
  "$PYTHON_BIN" -m venv backend/.venv
fi
backend/.venv/bin/pip install --upgrade pip >/dev/null
backend/.venv/bin/pip install -r backend/requirements.txt

echo "==> 3/6 检查生产配置"
if [ ! -f backend/.env ]; then
  echo "缺少 backend/.env，请先复制 deploy/env.production.example 并修改密钥/数据库密码/校园网段"
  exit 1
fi
if grep -q "change-me\|CHANGE_TO_CAMPUS_EGRESS_CIDR" backend/.env; then
  echo "警告：backend/.env 仍含占位值（SECRET_KEY 或校园网段），请修改后再上线"
fi

echo "==> 4/6 构建前端"
if [ "${SKIP_FRONTEND:-0}" = "1" ]; then
  echo "跳过前端构建，使用现有 frontend/dist"
else
  (cd frontend && npm ci && npm run build)
fi
test -f frontend/dist/index.html || { echo "frontend/dist/index.html 不存在"; exit 1; }

echo "==> 5/6 安装并重启 systemd 服务"
sudo cp deploy/jju-employment.service "/etc/systemd/system/${SERVICE_NAME}.service"
sudo systemctl daemon-reload
sudo systemctl enable "$SERVICE_NAME" >/dev/null
sudo systemctl restart "$SERVICE_NAME"

echo "==> 6/6 健康检查"
sleep 2
curl -fsS "http://127.0.0.1:${PORT}/api/system/health" | tee /dev/stderr
echo
sudo systemctl --no-pager --lines=10 status "$SERVICE_NAME" || true
