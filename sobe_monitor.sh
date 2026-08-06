#!/usr/bin/env bash
set -e

cd /home/genesis/Prg/Broker/terminal_trader/

if [ ! -x ./venv/bin/python ]; then
  python3 -m venv ./venv
fi

./venv/bin/python -m pip install --upgrade pip >/dev/null 2>&1 || true
./venv/bin/python -m pip install -r requirements.txt >/dev/null 2>&1 || true
./venv/bin/python monitor_bolsa.py
###############################
# export OPENAI_API_KEY="sua-chave-de-api-aqui"
