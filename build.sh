#!/usr/bin/env bash
# Lệnh build trên Render: cài Python + Node, build React, chuẩn bị static & ảnh mẫu.
set -o errexit
cd "$(dirname "$0")"

pip install -r backend/requirements.txt

if ! command -v npm >/dev/null 2>&1; then
  echo ">> Cài Node.js 22 (môi trường build chưa có npm)"
  curl -fsSL https://nodejs.org/dist/v22.12.0/node-v22.12.0-linux-x64.tar.xz -o /tmp/node.tar.xz
  mkdir -p "$HOME/node" && tar -xJf /tmp/node.tar.xz -C "$HOME/node" --strip-components=1
  export PATH="$HOME/node/bin:$PATH"
fi

cd frontend
npm ci --no-audit --no-fund
VITE_API_URL=/api npm run build
rm -rf ../backend/frontend_dist && cp -r dist ../backend/frontend_dist

cd ../backend
python manage.py collectstatic --noinput
python manage.py prepare_media
