# Monitor Bolsa

Aplicação Dash para simulação de trading com gráfico, carteira, stop loss e watchlist.

## Executar localmente

```bash
cd /home/genesis/Prg/Broker/terminal_trader
bash launch.sh
```

A aplicação ficará disponível em http://0.0.0.0:8050.

## Publicar no GitHub

```bash
cd /home/genesis/Prg/Broker/terminal_trader
bash deploy_github.sh https://github.com/SEU_USUARIO/monitor-bolsa.git
```

Se o push falhar com erro de autenticação, use um Personal Access Token do GitHub em vez da senha normal.

## Publicar no Render

1. Crie um repositório no GitHub.
2. Envie este projeto para o GitHub.
3. Acesse https://render.com e crie um novo Web Service.
4. Conecte o repositório.
5. Use estas configurações:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python monitor_bolsa.py`
6. O app será publicado e receberá uma URL pública.

## Arquivos de deploy

- `requirements.txt`
- `Procfile`
- `runtime.txt`
- `launch.sh`
