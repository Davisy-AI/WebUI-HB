#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="/home/davisy/webui-hb"

cd "${PROJECT_DIR}"
mkdir -p backend/storage/original backend/storage/result
touch backend/app.db

apt-get update -y
apt-get install -y docker.io docker-compose-plugin
systemctl enable --now docker
usermod -aG docker davisy || true

docker --version
docker compose version

docker compose up -d --build
docker compose ps
