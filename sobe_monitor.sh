#!/usr/bin/env bash

cd /home/genesis/Prg/Broker/terminal_trader/
python3 -m venv brok
source venv/bin/activate
python3 monitor_bolsa.py
###############################
# export OPENAI_API_KEY="sua-chave-de-api-aqui"
