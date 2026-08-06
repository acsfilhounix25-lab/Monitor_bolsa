#!/bin/bash
set -e

REPO_URL="$1"
if [ -z "$REPO_URL" ]; then
  echo "Uso: ./deploy_github.sh https://github.com/SEU_USUARIO/monitor-bolsa.git"
  exit 1
fi

cd "$(dirname "$0")"

git init

git branch -M main
git add .
git commit -m "Primeiro deploy do projeto"
git remote add origin "$REPO_URL"
git push -u origin main
