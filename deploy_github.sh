#!/bin/bash
set -e

REPO_URL="$1"
if [ -z "$REPO_URL" ]; then
  echo "Uso: ./deploy_github.sh https://github.com/SEU_USUARIO/monitor-bolsa.git"
  exit 1
fi

cd "$(dirname "$0")"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git init
fi

git branch -M main

git add .

if git diff --cached --quiet; then
  echo "Nenhuma alteração nova para enviar."
else
  git commit -m "Primeiro deploy do projeto"
fi

if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$REPO_URL"
else
  git remote set-url origin "$REPO_URL"
fi

git push -u origin main
