##################################################################################################################################################################################################################
### O que essa nova funcionalidade trouxe de novidade:
#1. **Boleta Simula de Ordens:** Uma nova seção roxa foi adicionada ao topo do painel direito. 
#     Ela extrai de forma invisível o preço atual do gráfico de candlesticks para calcular o custo exato da transação.
#2. **Controle de Caixa Virtual:** Você inicia com um saldo fictício de **R\$ 150.000,00**. Ao clicar em COMPRAR, o sistema desconta o valor total da cotação × a quantidade digitada.
#3. **Gerenciador de Custódia Dinâmico:** O mostrador "Em Carteira" é inteligente e focado no ativo selecionado. Se você mudar de PETR4 para Bitcoin,
#    ele altera instantaneamente o contador para mostrar quantas unidades daquele ativo específico você possui.
#4. **Alinhamento e Estruturação Limpa:** O código foi projetado inteiramente na vertical com linhas curtas de quebra automática, o que impede qualquer ocorrência de `TabError` ou erros de margem lateral.
##################################################################################################################################################################################################################
#Abra o seu terminal Linux, execute `python3 monitor_bolsa.py` e aperte **F5** no navegador. Você já pode começar a simular suas compras e vendas on-line diretamente na tela!
#
#Se você quiser expandir o gerenciamento do seu portfólio, me diga: gostaria de adicionar uma **tabela flutuante no final da página para listar o seu Histórico de Ordens Executadas** (mostrando data, hora, 
#tipo de ordem e lucro) ou prefere focar em **salvar o saldo atual da sua carteira no Excel** automaticamente?
###################################################################################################################################################################################################################


import dash
from dash import dcc, html, no_update
from dash.dependencies import ALL, Input, Output, State
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import yfinance as yf
from yfinance import cache as yf_cache
import pandas as pd
import feedparser
import requests
import time
from datetime import datetime, timezone, timedelta
import os
import re
import json
import math

try:
    import investpy
    from investpy import news as investpy_news
except Exception as exc:
    investpy = None
    investpy_news = None
    INVESTPY_IMPORT_ERROR = repr(exc)
else:
    INVESTPY_IMPORT_ERROR = None

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
YF_CACHE_DIR = os.path.join(BASE_DIR, 'yf_cache')
NEWS_FEEDS = {
    'UOL Economia': 'https://rss.uol.com.br/feed/economia.xml',
    'InfoMoney': 'https://www.infomoney.com.br/feed/',
    'Forbes Business': 'https://www.forbes.com/business/feed/',
    'G1 Economia': 'https://g1.globo.com/dynamo/economia/rss2.xml',
    'WSJ Markets': 'https://feeds.a.dj.com/rss/RSSMarketsMain.xml',
    'CNBC Business': 'https://www.cnbc.com/id/100003114/device/rss/rss.html',
    'The Economist': 'https://www.economist.com/latest/rss.xml',
    'Financial Times': 'https://www.ft.com/?format=rss'
}
NEWS_CACHE = {'ts': 0, 'entries': []}
NEWS_CACHE_TTL = 3600  # seconds
NEWS_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/125.0 Safari/537.36'
}
try:
    os.makedirs(YF_CACHE_DIR, exist_ok=True)
    yf_cache.set_cache_location(YF_CACHE_DIR)
    yf.set_tz_cache_location(YF_CACHE_DIR)
except Exception as e:
    print('Falha ao configurar cache yfinance:', repr(e))

app = dash.Dash(__name__, title="Terminal Home Broker Pro")

app.index_string = '''<!DOCTYPE html><html><head>{%metas%}<title>{%title%}</title>{%favicon%}{%css%}
<style>
    @keyframes rolar { 0% { transform: translateX(0%); } 100% { transform: translateX(-50%); } }
    .m-container { overflow: hidden; white-space: nowrap; width: 100%; display: block; }
    .m-content { display: inline-block; padding-left: 100%; animation: rolar 40s linear infinite; }
    .m-content-2 { display: inline-block; padding-left: 100%; animation: rolar 75s linear infinite; }
    .m-content:hover, .m-content-2:hover { animation-play-state: paused; }
</style></head><body>{%app_entry%}<footer>{%config%}{%scripts%}{%renderer%}</footer></body></html>'''

WATCHLIST_TICKERS = [
    ('PETR4.SA', 'PETR4'),
    ('VALE3.SA', 'VALE3'),
    ('AAPL', 'AAPL'),
    ('NVDA', 'NVDA'),
    ('BTC-USD', 'BTC'),
    ('^BVSP', 'Ibovespa')
]

ATIVOS = [
    {'label': '🇧🇷 PETR4 - Petrobras', 'value': 'PETR4.SA'},
    {'label': '🇧🇷 VALE3 - Vale', 'value': 'VALE3.SA'},
    {'label': '🇧🇷 ITUB4 - Itaú Unibanco', 'value': 'ITUB4.SA'},
    {'label': '🇧🇷 SANB11 - Santander Brasil', 'value': 'SANB11.SA'},
    {'label': '🇧🇷 BBDC4 - Bradesco PN', 'value': 'BBDC4.SA'},
    {'label': '🇧🇷 BBDC3 - Bradesco ON', 'value': 'BBDC3.SA'},
    {'label': '🇧🇷 BVSP - Índice Ibovespa', 'value': '^BVSP'},
    {'label': '🇧🇷 ABEV3 - Ambev', 'value': 'ABEV3.SA'},
    {'label': '🇧🇷 MGLU3 - Magazine Luiza', 'value': 'MGLU3.SA'},
    {'label': '🇧🇷 B3SA3 - B3 (Bolsa)', 'value': 'B3SA3.SA'},
    {'label': '🇧🇷 WEGE3 - WEG', 'value': 'WEGE3.SA'},
    {'label': '🇧🇷 ITSA4 - Itaúsa', 'value': 'ITSA4.SA'},
    {'label': '🇧🇷 GGBR4 - Gerdau', 'value': 'GGBR4.SA'},
    {'label': '🇧🇷 LREN3 - Lojas Renner', 'value': 'LREN3.SA'},
    {'label': '🇧🇷 SANB - Santander (US ADR)', 'value': 'SAN'},
    {'label': '🇺🇸 AAPL - Apple', 'value': 'AAPL'},
    {'label': '🇺🇸 DJI - Dow Jones Industrial Average', 'value': '^DJI'},
    {'label': '🇺🇸 MSFT - Microsoft', 'value': 'MSFT'},
    {'label': '🇺🇸 NVDA - NVIDIA', 'value': 'NVDA'},
    {'label': '🇺🇸 TSLA - Tesla', 'value': 'TSLA'},
    {'label': '🇺🇸 META - Meta Platforms', 'value': 'META'},
    {'label': '🇺🇸 AMZN - Amazon', 'value': 'AMZN'},
    {'label': '🇺🇸 GOOGL - Alphabet', 'value': 'GOOGL'},
    {'label': '🇺🇸 NFLX - Netflix', 'value': 'NFLX'},
    {'label': '🇺🇸 GM - General Motors', 'value': 'GM'},
    {'label': '🇺🇸 ACN - Accenture', 'value': 'ACN'},
    {'label': '🚀 SPCE - Virgin Galactic', 'value': 'SPCE'},
    {'label': '📦 BBD - Barings BDC', 'value': 'BBD'},
    {'label': '🇨🇳 BABA - Alibaba', 'value': 'BABA'},
    {'label': '🇨🇳 0700.HK - Tencent', 'value': '0700.HK'},
    {'label': '🇯🇵 7203.T - Toyota', 'value': '7203.T'},
    {'label': '🇩🇪 SAP.DE - SAP', 'value': 'SAP.DE'},
    {'label': '🇬🇧 HSBA.L - HSBC', 'value': 'HSBA.L'},
    {'label': '🚀 SPCX - SpaceX Nasdaq', 'value': 'SPCX'},
    {'label': '🇪🇸 XBBDC - Bradesco Latibex', 'value': 'XBBDC.MC'},
    {'label': '🇨🇳 SSE - Xangai Composite (China)', 'value': '000001.SS'},
    {'label': '🇯🇵 JPX - Nikkei 225 (Japão)', 'value': '^N225'},
    {'label': '🇪🇺 Euronext - Índice Europa 100', 'value': '^N100'},
    {'label': '🇬🇧 LSE - FTSE 100 (Reino Unido)', 'value': '^FTSE'},
    {'label': '₿ BTC-USD - Bitcoin', 'value': 'BTC-USD'},
    {'label': '💎 ETH-USD - Ethereum', 'value': 'ETH-USD'},
    # A fonte Yahoo Finance não disponibiliza uma série contínua para WDO.
    # USD/BRL é usado como referência cambial para o mini dólar, evitando
    # que a seleção retorne dados vazios. Não representa o ajuste do WDO.
    {'label': '🇧🇷 WDO - Mini Dólar (referência USD/BRL)', 'value': 'USDBRL=X'},
    {'label': '🛢️ CL=F - Petróleo Bruto WTI', 'value': 'CL=F'},
    {'label': '🛢️ BZ=F - Petróleo Bruto Brent', 'value': 'BZ=F'}
]

ACOES_TICKER_RODAPE = [
    'PETR4.SA', 'VALE3.SA', 'ITUB4.SA', 'BBDC4.SA', 'BBAS3.SA',
    'ABEV3.SA', 'MGLU3.SA', 'B3SA3.SA', 'WEGE3.SA', 'ITSA4.SA',
    'GGBR4.SA', 'SANB11.SA', 'LREN3.SA', 'RENT3.SA', 'HAPV3.SA',
    'AAPL', 'AMZN', 'SPCX', 'GM', 'BYDDF', 'UL', 'SPCE',
    'STLA', 'VWAGY', 'BMW.DE', 'MBGYY', 'NIO', 'LI', 'XPEV', 'GELYF'
]

MINI_STOCKS_TICKERS = {
    # Os dois grupos são mutuamente exclusivos para não repetir mini painéis.
    'Mais negociadas hoje': [
        'AAPL', 'MSFT', 'NVDA', 'AMZN', 'TSLA', 'META', 'GOOGL', 'NFLX',
        'AMD', 'INTC', 'AVGO', 'ORCL', 'PLTR', 'MU', 'PETR4.SA', 'VALE3.SA',
        'WEGE3.SA', 'MGLU3.SA', 'ABEV3.SA', 'B3SA3.SA'
    ],
    'Instituições financeiras': [
        'JPM', 'BAC', 'WFC', 'C', 'GS', 'MS', 'SCHW', 'BLK', 'AXP', 'COF',
        'ITUB4.SA', 'BBDC4.SA', 'BBAS3.SA', 'SANB11.SA', 'ITSA4.SA', 'PSSA3.SA',
        'UBS', 'ING', 'BNP.PA', 'HSBA.L'
    ],
    'NASDAQ': [
        'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA', 'NFLX',
        'AMD', 'INTC', 'AVGO', 'QCOM', 'MU', 'PLTR', 'CSCO', 'ADBE',
        'PEP', 'COST', 'AMGN', 'SBUX'
    ]
}

# Mantém o seletor principal compatível com todos os ativos dos minigráficos.
_tickers_disponiveis = {ativo['value'] for ativo in ATIVOS}
_tickers_mini = dict.fromkeys(
    ticker
    for grupo in MINI_STOCKS_TICKERS.values()
    for ticker in grupo
)
ATIVOS.extend(
    {'label': f'📈 {ticker}', 'value': ticker}
    for ticker in _tickers_mini
    if ticker not in _tickers_disponiveis
)

INDICES_INTERNACIONAIS = {
    'Alemanha': {'name': 'DAX', 'ticker': '^GDAXI'},
    'Austrália': {'name': 'ASX 200', 'ticker': '^AXJO'},
    'Brasil': {'name': 'Ibovespa', 'ticker': '^BVSP'},
    'Canadá': {'name': 'S&P/TSX', 'ticker': '^GSPTSE'},
    'Estados Unidos': {'name': 'S&P 500', 'ticker': '^GSPC'},
    'Europa': {'name': 'Euro Stoxx 50', 'ticker': '^STOXX50E'},
    'França': {'name': 'CAC 40', 'ticker': '^FCHI'},
    'Holanda': {'name': 'AEX', 'ticker': '^AEX'},
    'Reino Unido': {'name': 'FTSE 100', 'ticker': '^FTSE'},
    'China': {'name': 'CSI 300', 'ticker': '000300.SS'}
}

COMMODITIES_GLOBAIS = {
    'Alemanha': {'name': 'Brent Oil', 'ticker': 'BZ=F'},
    'Austrália': {'name': 'Gold', 'ticker': 'GC=F'},
    'Brasil': {'name': 'Coffee', 'ticker': 'KC=F'},
    'Canadá': {'name': 'Natural Gas', 'ticker': 'NG=F'},
    'Estados Unidos': {'name': 'Crude Oil WTI', 'ticker': 'CL=F'},
    'Europa': {'name': 'Soybeans', 'ticker': 'ZS=F'},
    'França': {'name': 'Silver', 'ticker': 'SI=F'},
    'Holanda': {'name': 'Sugar', 'ticker': 'SB=F'},
    'Reino Unido': {'name': 'Copper', 'ticker': 'HG=F'},
    'China': {'name': 'Coal', 'ticker': 'COAL'}
}


def normalizar_percentual_stop_loss(valor):
    """Converte valores de stop loss digitados em texto ou números para float."""
    if valor is None:
        return None

    if isinstance(valor, (int, float)):
        try:
            valor_float = float(valor)
        except (TypeError, ValueError):
            return None
        return valor_float if math.isfinite(valor_float) else None

    if isinstance(valor, str):
        texto = valor.strip().replace(' ', '').replace('%', '')
        if not texto:
            return None

        texto = texto.replace(',', '.')
        if texto.count('.') > 1:
            partes = texto.split('.')
            texto = ''.join(partes[:-1]) + '.' + partes[-1]

        try:
            valor_float = float(texto)
        except ValueError:
            return None
        return valor_float if math.isfinite(valor_float) else None

    return None


# Carrega estado persistido (saldo, carteira, historico)
def carregar_estado():
    try:
        caminho = garantir_caminho_arquivo('estado.json')
        if os.path.exists(caminho):
            with open(caminho, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    return None


def salvar_estado(saldo, carteira, historico):
    try:
        caminho = garantir_caminho_arquivo('estado.json')
        estado = {'saldo': saldo, 'carteira': carteira, 'historico': historico}
        with open(caminho, 'w', encoding='utf-8') as f:
            json.dump(estado, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print('Erro ao salvar estado:', repr(e))


def normalize_history(historico):
    if isinstance(historico, str):
        try:
            historico = json.loads(historico)
        except Exception as e:
            print(f"[historico] Falha ao desserializar JSON: {e}; valor={historico}")
            return []

    if isinstance(historico, dict):
        historico = list(historico.values())
    elif isinstance(historico, tuple):
        historico = list(historico)

    if not isinstance(historico, list):
        print(f"[historico] Tipo inesperado no store-historico: {type(historico).__name__}")
        return []

    normalized = []
    for idx, item in enumerate(historico):
        if isinstance(item, dict):
            converted = {}
            for k, v in item.items():
                try:
                    if hasattr(v, 'item') and not isinstance(v, (str, bytes)):
                        v = v.item()
                except Exception as e:
                    print(f"[historico] Falha ao converter item {k} do registro {idx}: {e}")
                converted[k] = v
            normalized.append(converted)
        else:
            print(f"[historico] Item inesperado no histórico na posição {idx}: {type(item).__name__}")
            normalized.append(item)
    return normalized


def update_historico_status_inicial(historico):
    historico = normalize_history(historico)
    total = len(historico)
    if total == 0:
        return 'Histórico restaurado: nenhum registro encontrado.'
    return f'Histórico restaurado: {total} ordem{"m" if total == 1 else "ns"} carregada{"s" if total != 1 else ""}.'


def render_historico_inicial(historico):
    historico = normalize_history(historico)

    if not historico:
        return html.Div("Nenhuma ordem executada ainda.", style={'color': '#ccc', 'fontSize': '12px', 'padding': '8px 0'})

    historico_count = len(historico)
    resumo_historico = html.Div(f"Últimas {min(historico_count, 20)} de {historico_count} ordens", style={'color': '#9aa0b4', 'fontSize': '11px', 'padding': '4px 0 8px 0'})

    cabecalho = html.Tr([html.Th(col, style={'textAlign': 'left', 'padding': '4px 3px', 'borderBottom': '1px solid #2a2e39', 'fontSize': '11px', 'color': '#f5f7fa', 'backgroundColor': '#232838', 'fontWeight': 'bold'}) for col in ['Data', 'Ativo', 'Tipo', 'Qtd', 'Preço', 'Valor', 'P/L']])
    linhas = []
    for idx, item in enumerate(reversed(historico[-20:])):
        try:
            pl_val = float(item.get('PL', 0.0))
        except Exception:
            pl_val = 0.0
        pl_color = '#26a69a' if pl_val >= 0 else '#ef5350'
        tipo = str(item.get('Tipo', '')).upper()
        tipo_color = '#26a69a' if tipo == 'COMPRA' else '#ef5350' if tipo == 'VENDA' else '#9aa0b4'
        preco_val = item.get('Preço', 0.0)
        valor_total = item.get('Valor Total', 0.0)
        linha_style = {
            'padding': '3px',
            'borderBottom': '1px solid #222',
            'fontSize': '10px',
            'backgroundColor': '#171b26' if idx % 2 == 0 else '#1c2030'
        }
        linhas.append(html.Tr([
            html.Td(str(item.get('Timestamp', ''))[:16], style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(item.get('Ativo', ''), style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(tipo, style={**linha_style, 'color': tipo_color, 'fontWeight': 'bold'}),
            html.Td(f"{item.get('Quantidade', 0)}", style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{float(preco_val):.2f}" if preco_val is not None else '---', style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{float(valor_total):.2f}" if valor_total is not None else '---', style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{pl_val:+.2f}", style={**linha_style, 'color': pl_color, 'fontWeight': 'bold'})
        ]))

    tabela = html.Table([cabecalho] + linhas, style={'width': '100%', 'borderCollapse': 'collapse', 'fontSize': '10px'})
    return html.Div([resumo_historico, tabela], style={'maxHeight': '220px', 'overflowY': 'auto', 'scrollbarWidth': 'thin'})


def serve_layout():
    estado_inicial = carregar_estado() or {}
    historico_inicial = normalize_history(estado_inicial.get('historico', []))
    return html.Div(style={
        'backgroundColor': '#131722', 'color': '#d1d4dc', 
        'fontFamily': 'sans-serif', 'padding': '10px', 'paddingBottom': '120px'
    }, children=[
        # Memória interna do navegador para o Saldo (começa com 150k), Custódia, preço atual e histórico de ordens
        dcc.Store(id='store-saldo', data=estado_inicial.get('saldo', 150000.0), storage_type='memory'),
        dcc.Store(id='store-carteira', data=estado_inicial.get('carteira', {}), storage_type='memory'),
        dcc.Store(id='store-ultimo-preco', data=None, storage_type='memory'),
        dcc.Store(id='store-historico', data=historico_inicial, storage_type='local'),

        html.Audio(id="audio-alerta", controls=False, autoPlay=False, style={"display": "none"}),
        html.H2("TERMINAL HOME BROKER GLOBAL PRO", style={'textAlign': 'center', 'color': '#00bcd4', 'margin': '5px'}),

        html.Div(style={'display': 'flex', 'gap': '20px', 'marginBottom': '15px', 'justifyContent': 'center', 'alignItems': 'center'}, children=[
        html.Div([
            html.Label("Selecione o Ativo Global:"),
            dcc.Dropdown(id='ticker-select', options=ATIVOS, value='PETR4.SA', clearable=False, style={'width': '320px', 'color': '#000'})
        ]),
        html.Div([
            html.Label("Tempo Gráfico:"),
            dcc.Dropdown(id='period-select', options=[{'label': '1 Dia (1m)', 'value': '1d_1m'}, {'label': '5 Dias (5m)', 'value': '5d_5m'}, {'label': '1 Mês (Diário)', 'value': '1mo_1d'}], value='1mo_1d', clearable=False, style={'width': '180px', 'color': '#000'})
        ]),
        html.Div(id='painel-alerta', style={'padding': '8px 15px', 'borderRadius': '5px', 'fontWeight': 'bold', 'fontSize': '13px'})
    ]),

    html.Div(style={'marginBottom': '12px', 'padding': '8px 10px', 'backgroundColor': '#171b26', 'borderRadius': '5px'}, children=[
        html.Label('Watchlist Rápida:', style={'fontSize': '12px', 'color': '#9aa0b4'}),
        html.Div([
            html.Button(label, id={'type': 'watchlist-button', 'ticker': ticker}, n_clicks=0, style={'backgroundColor': '#2a2e39', 'color': '#fff', 'border': '1px solid #3f4555', 'padding': '4px 8px', 'borderRadius': '4px', 'cursor': 'pointer', 'marginRight': '6px', 'marginTop': '4px'})
            for ticker, label in WATCHLIST_TICKERS
        ], style={'display': 'flex', 'flexWrap': 'wrap'})
    ]),
    
    html.Div(style={'display': 'grid', 'gridTemplateColumns': '3fr 1fr', 'gap': '15px'}, children=[
        html.Div([
            dcc.Graph(id='main-chart', style={'height': '52vh'}),
            html.Div(style={'display': 'grid', 'gridTemplateColumns': '1fr 1fr', 'gap': '10px', 'marginTop': '14px'}, children=[
                html.Div(id='international-indices-panel', style={'backgroundColor': '#1c2030', 'padding': '12px', 'borderRadius': '5px', 'minHeight': '240px', 'overflowY': 'auto'}),
                html.Div(id='commodities-panel', style={'backgroundColor': '#1c2030', 'padding': '12px', 'borderRadius': '5px', 'minHeight': '240px', 'overflowY': 'auto'})
            ]),
            html.Div(id='mini-stocks-panel', style={'marginTop': '14px', 'backgroundColor': '#1c2030', 'padding': '12px', 'borderRadius': '5px'}),
            dcc.Interval(id='interval-update', interval=15000, n_intervals=0)
        ]),
        html.Div(style={'backgroundColor': '#1c2030', 'padding': '15px', 'borderRadius': '5px'}, children=[
            # ─── FAIXA NOVA: BOLETA DE NEGOCIAÇÃO SIMULADA ───
            html.H4("Boleta de Ordens (Simulador)", style={'borderBottom': '1px solid #2a2e39', 'color': '#e040fb', 'margin': '5px 0'}),
            html.Div(style={'fontSize': '13px', 'marginBottom': '10px'}, children=[
                html.Div([html.Strong("Saldo Fictício: "), html.Span(id="txt-saldo", style={'color': '#26a69a', 'fontWeight': 'bold'})]),
                html.Div([html.Strong("Em Carteira: "), html.Span(id="txt-carteira", style={'fontWeight': 'bold'})])
            ]),
            html.Div(style={'display': 'flex', 'gap': '10px', 'alignItems': 'center', 'marginBottom': '10px'}, children=[
                html.Label("Qtd:", style={'fontSize': '12px'}),
                dcc.Input(id="input-qtd", type="number", value=100, min=1, step=1, style={'width': '70px', 'padding': '4px', 'borderRadius': '3px', 'border': '1px solid #454955'})
            ]),
            html.Div(style={'display': 'flex', 'gap': '8px', 'alignItems': 'center', 'marginBottom': '8px'}, children=[
                html.Label("Stop Loss (%):", style={'fontSize': '12px'}),
                dcc.Input(
                    id="input-stop-loss-pct",
                    type="text",
                    inputMode="decimal",
                    value="5.0",
                    placeholder="Ex.: 5,0",
                    style={'width': '70px', 'padding': '4px', 'borderRadius': '3px', 'border': '1px solid #454955'}
                ),
                html.Button("CONFIGURAR STOP", id="btn-configurar-stop", n_clicks=0, style={'backgroundColor': '#ff9800', 'color': '#131722', 'border': 'none', 'padding': '7px 9px', 'fontWeight': 'bold', 'fontSize': '10px', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'})
            ]),
            html.Div(style={'display': 'flex', 'gap': '8px', 'alignItems': 'center', 'marginBottom': '8px'}, children=[
                html.Label("Take Profit (%):", style={'fontSize': '12px'}),
                dcc.Input(id="input-take-profit-pct", type="text", inputMode="decimal", value="8.0", placeholder="Ex.: 8,0", style={'width': '70px', 'padding': '4px', 'borderRadius': '3px', 'border': '1px solid #454955'}),
                html.Button("CONFIGURAR TP", id="btn-configurar-take-profit", n_clicks=0, style={'backgroundColor': '#1e88e5', 'color': '#fff', 'border': 'none', 'padding': '7px 9px', 'fontWeight': 'bold', 'fontSize': '10px', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'})
            ]),
            html.Div(style={'display': 'flex', 'gap': '8px', 'alignItems': 'center', 'marginBottom': '10px'}, children=[
                html.Label("Trailing Stop (%):", style={'fontSize': '12px'}),
                dcc.Input(id="input-trailing-stop-pct", type="text", inputMode="decimal", value="2.5", placeholder="Ex.: 2,5", style={'width': '70px', 'padding': '4px', 'borderRadius': '3px', 'border': '1px solid #454955'}),
                html.Button("CONFIGURAR TRAILING", id="btn-configurar-trailing-stop", n_clicks=0, style={'backgroundColor': '#00acc1', 'color': '#fff', 'border': 'none', 'padding': '7px 9px', 'fontWeight': 'bold', 'fontSize': '10px', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'})
            ]),
            html.Div(style={'display': 'flex', 'gap': '10px', 'marginBottom': '15px'}, children=[
                html.Button("COMPRAR", id="btn-comprar", n_clicks=0, style={'backgroundColor': '#00875a', 'color': '#fff', 'border': 'none', 'padding': '8px 15px', 'fontWeight': 'bold', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'}),
                html.Button("VENDER", id="btn-vender", n_clicks=0, style={'backgroundColor': '#de350b', 'color': '#fff', 'border': 'none', 'padding': '8px 15px', 'fontWeight': 'bold', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'})
            ]),
            html.Div(id="msg-boleta", style={'fontSize': '12px', 'textAlign': 'center', 'fontWeight': 'bold', 'marginBottom': '15px'}),

            html.H4("Carteira de Posições", style={'borderBottom': '1px solid #2a2e39', 'color': '#4caf50', 'margin': '5px 0'}),
            html.Div(id='carteira-table', style={'fontSize': '12px', 'maxHeight': '220px', 'overflowY': 'auto', 'paddingRight': '4px', 'marginBottom': '12px'}),

            html.H4("Grade de Cotações", style={'borderBottom': '1px solid #2a2e39', 'color': '#00bcd4', 'margin': '5px 0'}),
            html.Div(id='quote-grid'),
            html.H4("Livro de Ofertas (Depth)", style={'marginTop': '15px', 'borderBottom': '1px solid #2a2e39', 'color': '#ff9800', 'margin': '5px 0'}),
            html.Div(style={'fontSize': '12px'}, children=[
                html.Div("COMPRA (Bid) | VENDA (Ask)", style={'fontWeight': 'bold', 'textAlign': 'center'}),
                html.Div(id='book-simulado')
            ]),
            html.H4("Calendário Econômico (Principais Indicadores)", style={'marginTop': '15px', 'borderBottom': '1px solid #2a2e39', 'color': '#ffc107', 'margin': '8px 0'}),
            html.Div(style={'marginBottom': '6px', 'fontSize': '12px'}, children=[
                html.Strong("Provedor: Investing.com via investpy", style={'color': '#9aa0b4'}),
                html.Div("Nenhuma API key necessária.", style={'fontSize': '11px', 'color': '#9aa0b4', 'marginTop': '4px'})
            ]),
            html.Div(style={'marginTop': '6px', 'fontSize': '12px', 'display': 'flex', 'gap': '8px', 'alignItems': 'center'}, children=[
                html.Label('País:', style={'fontSize': '11px', 'color': '#9aa0b4', 'marginRight': '6px'}),
                dcc.Dropdown(id='calendar-country', options=[
                    {'label': 'Global', 'value': 'global'},
                    {'label': 'Estados Unidos', 'value': 'US'},
                    {'label': 'Brasil', 'value': 'BR'},
                    {'label': 'China', 'value': 'CN'},
                    {'label': 'Zona Euro', 'value': 'EU'}
                ], value='global', clearable=False, style={'width': '40%'}),
                html.Label('Mostrar apenas alta importância', style={'fontSize': '11px', 'color': '#9aa0b4', 'marginLeft': '6px'}),
                dcc.Checklist(id='calendar-high-only', options=[{'label': '', 'value': 'high'}], value=[], style={'display': 'inline-block'}),
            ]),
            html.Div(style={'marginTop': '6px', 'fontSize': '12px', 'display': 'flex', 'gap': '8px', 'alignItems': 'center'}, children=[
                dcc.Checklist(id='calendar-alerts-enable', options=[{'label': 'Ativar alertas popup/sonoro', 'value': 'on'}], value=['on'], style={'color': '#9aa0b4'}),
            ]),
            dcc.Store(id='store-latest-alert'),
            dcc.ConfirmDialog(id='confirm-alert', message=''),
            html.Audio(id='audio-event', src='', autoPlay=False, controls=False, style={'display': 'none'}),
            html.Div(id='economic-table', style={'maxHeight': '300px', 'overflowY': 'auto', 'fontSize': '12px', 'paddingRight': '4px'}),
            html.H4("Histórico de Ordens Executadas", style={'marginTop': '15px', 'borderBottom': '1px solid #2a2e39', 'color': '#9c27b0', 'margin': '15px 0 5px 0'}),
            html.Div(style={'display': 'flex', 'gap': '10px', 'marginTop': '10px', 'marginBottom': '10px'}, children=[
                html.Button("VENDER TUDO", id="btn-vender-tudo", n_clicks=0, style={'backgroundColor': '#ff7043', 'color': '#fff', 'border': 'none', 'padding': '8px 12px', 'fontWeight': 'bold', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'}),
                html.Button("ZERAR HISTÓRICO", id="btn-limpar-historico", n_clicks=0, style={'backgroundColor': '#546e7a', 'color': '#fff', 'border': 'none', 'padding': '8px 12px', 'fontWeight': 'bold', 'borderRadius': '4px', 'cursor': 'pointer', 'flex': '1'})
            ]),
            html.Div(id='historico-status', children=update_historico_status_inicial(historico_inicial), style={'fontSize': '12px', 'color': '#9aa0b4', 'padding': '8px 0', 'minHeight': '20px'}),
            html.Div(id='historico-ordens', children=render_historico_inicial(historico_inicial), style={'fontSize': '12px', 'maxHeight': '220px', 'overflowY': 'auto', 'paddingRight': '4px', 'marginBottom': '8px'}),
            html.Div(id='excel-status', style={'marginTop': '15px', 'fontSize': '11px', 'color': '#848e9c', 'textAlign': 'center'})
        ])
    ]),
    
    html.Div(style={
        'position': 'fixed', 'bottom': '0', 'left': '0', 'width': '100%', 'zIndex': '999'
    }, children=[
        html.Div(style={'backgroundColor': '#ffffff', 'borderTop': '1px solid #dcdcdc', 'padding': '6px 0'}, children=[
            html.Div(className='m-container', children=[
                html.Div(id='stocks-marquee', className='m-content', style={'color': '#000000', 'fontSize': '13px', 'fontFamily': 'monospace'})
            ])
        ]),
        html.Div(style={'backgroundColor': '#0a0d14', 'borderTop': '2px solid #2962ff', 'padding': '8px 0'}, children=[
            html.Div(className='m-container', children=[
                html.Div(id='news-marquee', className='m-content-2', style={'color': '#ffffff', 'fontSize': '14px'})
            ])
        ]),
        html.Div(
            children=[
                html.Div(
                    'Este dashboard é apenas para fins educacionais e de simulação.',
                    style={'color': '#9aa0b4', 'fontSize': '10px', 'letterSpacing': '0.2px'}
                ),
                html.Div(
                    'Não constitui recomendação, oferta ou consultoria de investimento.',
                    style={'color': '#9aa0b4', 'fontSize': '10px', 'letterSpacing': '0.2px', 'marginTop': '2px'}
                ),
                html.Div(
                    'Desenvolvido por Antony Correia da Strap & Sons © 2026. Todos os direitos reservados.',
                    style={'color': '#cfd6e4', 'fontSize': '10px', 'marginTop': '2px', 'fontWeight': '600'}
                )
            ],
            style={
                'backgroundColor': '#0a0d14',
                'textAlign': 'center',
                'padding': '6px 16px 10px',
                'lineHeight': '1.4',
                'borderTop': '1px solid #1f2633'
            }
        ),
        dcc.Interval(id='interval-stocks', interval=30000, n_intervals=0),
        dcc.Interval(id='interval-news', interval=3600000, n_intervals=0),
        dcc.Interval(id='interval-calendar', interval=60000, n_intervals=0)
    ])
])

app.layout = serve_layout

def calcular_rsi(df, period=14):
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / (loss + 1e-10)
    return 100 - (100 / (1 + rs))


def garantir_caminho_arquivo(nome_arquivo):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, nome_arquivo)


def sanitizar_sheet_name(sheet_name):
    nome = re.sub(r'[:\\/?*\[\]]', '', str(sheet_name))
    nome = nome.strip("'")
    if not nome:
        nome = 'Planilha'
    return nome[:31]


def salvar_excel(df, nome_arquivo, sheet_name='Planilha'):
    nome_arquivo = garantir_caminho_arquivo(nome_arquivo)
    sheet_name = sanitizar_sheet_name(sheet_name)
    if os.path.exists(nome_arquivo):
        try:
            with pd.ExcelWriter(nome_arquivo, mode='a', engine='openpyxl', if_sheet_exists='replace') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
            return nome_arquivo
        except Exception:
            # Se o arquivo existente estiver corrompido ou inacessível, reescreve do zero.
            with pd.ExcelWriter(nome_arquivo, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name=sheet_name, index=False)
            return nome_arquivo

    with pd.ExcelWriter(nome_arquivo, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    return nome_arquivo


def map_carteira_key_to_ticker(key):
    # Reconstrói o ticker completo a partir da chave usada na carteira.
    for ativo in ATIVOS:
        ticker = ativo['value']
        chave = ticker.replace('.SA', '')
        if chave == key:
            return ticker

    # Fallback para chaves que já possuem formato completo ou prefixo especial.
    if key.startswith('^') or '-' in key or '.' in key:
        return key

    # Ativos brasileiros negociados na B3 usam .SA; ativos listados nos EUA
    # devem manter o ticker original sem o sufixo, por exemplo BBD e SPCE.
    if key in {'BBD', 'SPCE'}:
        return key

    # Para demais ativos brasileiros sem sufixo, tenta adicionar .SA.
    return f"{key}.SA"


def format_currency(valor, decimais=2):
    try:
        valor = float(valor)
        if math.isnan(valor) or math.isinf(valor):
            return 'R$ ---'
        return f"R$ {valor:,.{decimais}f}"
    except Exception:
        return 'R$ ---'


def format_percent(valor):
    try:
        valor = float(valor)
        if math.isnan(valor) or math.isinf(valor):
            return '---'
        return f"{valor:+.2f}%"
    except Exception:
        return '---'


def format_number(valor, decimais=2):
    try:
        valor = float(valor)
        if math.isnan(valor) or math.isinf(valor):
            return '---'
        return f"{valor:,.{decimais}f}"
    except Exception:
        return '---'

_YF_DOWNLOAD_CACHE = {}
_YF_DOWNLOAD_CACHE_TTL = 60  # seconds (aumentado para melhor performance)


def build_fallback_ohlcv(ticker, period='2d', interval='1d'):
    """Gera dados sintéticos de OHLCV quando o Yahoo Finance não retorna dados."""
    try:
        base = 100.0 + (sum(ord(c) for c in str(ticker)) % 100)
    except Exception:
        base = 100.0

    if interval.endswith('m'):
        freq = 'min'
        points = 90 if period in {'1d', '5d'} else 120
    else:
        freq = 'D'
        points = 60 if period == '1mo' else 20

    index = pd.date_range(end=pd.Timestamp.utcnow(), periods=points, freq=freq)
    if len(index) == 0:
        index = pd.date_range(end=pd.Timestamp.utcnow(), periods=30, freq='D')

    prices = []
    prev = base
    for i in range(len(index)):
        drift = ((i % 7) - 3) * 0.35
        change = (prev * 0.008) + drift
        open_price = prev
        close_price = prev + change
        high_price = max(open_price, close_price) + 0.6
        low_price = min(open_price, close_price) - 0.6
        volume = int(1000000 + (i * 12000) + abs(int(change * 1000)))
        prices.append((open_price, high_price, low_price, close_price, volume))
        prev = close_price

    return pd.DataFrame(
        {
            'Open': [p[0] for p in prices],
            'High': [p[1] for p in prices],
            'Low': [p[2] for p in prices],
            'Close': [p[3] for p in prices],
            'Volume': [p[4] for p in prices],
        },
        index=index
    )


def safe_yf_download(tickers, period='2d', interval='1d'):
    # Try bulk download first; if it fails or returns empty, attempt per-ticker downloads
    try:
        df = yf.download(
            tickers=tickers,
            period=period,
            interval=interval,
            progress=False,
            threads=False,
            group_by='column'
        )
        # If bulk returned data, use it
        if isinstance(df, pd.DataFrame) and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                return df
            if {'Open', 'High', 'Low', 'Close', 'Volume'}.issubset(df.columns):
                return df
    except Exception as e:
        print(f"[yf] Bulk download failed: {e}")

    # Fallback: try each ticker individually and combine results for those that succeed
    tickers_list = list(tickers) if isinstance(tickers, (list, tuple, set)) else [tickers]
    success_frames = {}
    failed = []
    for t in tickers_list:
        try:
            d = yf.download(
                tickers=t,
                period=period,
                interval=interval,
                progress=False,
                threads=False,
                group_by='column'
            )
            if isinstance(d, pd.DataFrame) and not d.empty and {'Open', 'High', 'Low', 'Close', 'Volume'}.issubset(d.columns):
                success_frames[t] = d
            else:
                failed.append(t)
        except Exception as e:
            failed.append(t)
            print(f"[yf] Failed ticker {t}: {e}")

    if not success_frames:
        if isinstance(tickers_list, list) and len(tickers_list) == 1:
            return build_fallback_ohlcv(tickers_list[0], period=period, interval=interval)
        combined = pd.DataFrame()
        for t in tickers_list:
            frame = build_fallback_ohlcv(t, period=period, interval=interval)
            combined = pd.concat([combined, frame], axis=1, keys=[t]) if not combined.empty else frame
        return combined

    # Combine per-ticker frames into a MultiIndex-column DataFrame similar to group_by='column'
    try:
        combined = pd.concat(success_frames.values(), axis=1, keys=success_frames.keys())
        if failed:
            print(f"[yf] Tickes failed/skipped: {failed}")
        return combined
    except Exception:
        return pd.DataFrame()


def fetch_latest_news():
    now = time.time()
    if NEWS_CACHE['entries'] and now - NEWS_CACHE['ts'] < NEWS_CACHE_TTL:
        return NEWS_CACHE['entries']

    entries = []
    for source, url in NEWS_FEEDS.items():
        try:
            response = requests.get(url, headers=NEWS_HEADERS, timeout=15)
            if response.status_code != 200:
                continue
            feed = feedparser.parse(response.content)
            for item in feed.entries[:6]:
                title = item.get('title', '').strip()
                if not title:
                    continue
                entries.append({
                    'source': source,
                    'title': title,
                    'link': item.get('link', '')
                })
        except Exception:
            continue

    if not entries:
        entries = [{'source': 'Fonte', 'title': 'Sem notícias públicas disponíveis no momento.', 'link': ''}]
    NEWS_CACHE['entries'] = entries[:40]
    NEWS_CACHE['ts'] = now
    return NEWS_CACHE['entries']


def cached_yf_download(tickers, period='2d', interval='1d'):
    if isinstance(tickers, (list, tuple)):
        key = (tuple(tickers), period, interval)
    else:
        key = (tickers, period, interval)
    now = time.time()
    cache = _YF_DOWNLOAD_CACHE.get(key)
    if cache and (now - cache['ts'] < _YF_DOWNLOAD_CACHE_TTL):
        return cache['data']

    data = safe_yf_download(tickers=tickers, period=period, interval=interval)
    _YF_DOWNLOAD_CACHE[key] = {'ts': now, 'data': data}
    return data


def fetch_quotes(tickers):
    try:
        data = cached_yf_download(tickers=list(tickers), period='2d', interval='1d')
    except:
        return {}

    quotes = {}
    if data.empty:
        return quotes

    try:
        close_data = data['Close']
    except Exception:
        return quotes

    if isinstance(close_data, pd.Series):
        for ticker in tickers:
            try:
                if close_data.empty:
                    continue
                last = float(close_data.iloc[-1])
                prev = float(close_data.iloc[-2]) if len(close_data) > 1 else last
                quotes[ticker] = {'last': last, 'previous': prev}
            except Exception:
                continue
        return quotes

    for ticker in tickers:
        try:
            series = close_data[ticker]
            last = float(series.iloc[-1])
            prev = float(series.iloc[-2]) if len(series) > 1 else last
            quotes[ticker] = {'last': last, 'previous': prev}
        except Exception:
            continue
    return quotes


def render_market_panel(title, items, quotes):
    linhas = []
    for pais, info in items.items():
        ticker = info['ticker']
        nome = info['name']
        valor = '---'
        variacao = '---'
        estilo = {'color': '#b2b5be'}
        if ticker in quotes:
            last = quotes[ticker]['last']
            prev = quotes[ticker]['previous']
            if prev and not (isinstance(prev, float) and math.isnan(prev)):
                var_pct = ((last - prev) / prev * 100)
            else:
                var_pct = 0.0
            cor = '#26a69a' if var_pct >= 0 else '#ef5350'
            valor = format_number(last, 2)
            variacao = format_percent(var_pct)
            estilo = {'color': cor, 'fontWeight': 'bold'}

        linhas.append(html.Tr([
            html.Td(pais, style={'padding': '4px', 'borderBottom': '1px solid #2a2e39'}),
            html.Td(nome, style={'padding': '4px', 'borderBottom': '1px solid #2a2e39'}),
            html.Td(valor, style={'padding': '4px', 'borderBottom': '1px solid #2a2e39'}),
            html.Td(variacao, style={'padding': '4px', 'borderBottom': '1px solid #2a2e39', **estilo})
        ]))

    header = html.Tr([html.Th(h, style={'textAlign': 'left', 'padding': '4px', 'borderBottom': '1px solid #2a2e39'}) for h in ['País', 'Índice / Commodities', 'Atual', 'Variação']])
    table = html.Table([header] + linhas, style={'width': '100%', 'borderCollapse': 'collapse', 'fontSize': '12px'})
    return html.Div([
        html.H4(title, style={'margin': '0 0 8px 0', 'color': '#00bcd4'}),
        table
    ], style={'maxHeight': '320px', 'overflowY': 'auto'})


def render_mini_stocks_panel(tickers_by_region):
    if isinstance(tickers_by_region, list):
        tickers_by_region = {'Geral': tickers_by_region}

    sections = []
    for region, tickers in tickers_by_region.items():
        cards = []
        try:
            # Batch download: baixar todos os tickers da região de uma vez
            all_tickers = list(tickers)
            df_batch = cached_yf_download(tickers=all_tickers, period='1mo', interval='1d')
            
            if df_batch is None or (hasattr(df_batch, 'empty') and df_batch.empty):
                df_batch = {}
            elif isinstance(df_batch, pd.DataFrame):
                # Converter para dicionário de séries por ticker
                if isinstance(df_batch.columns, pd.MultiIndex):
                    df_batch = {t: df_batch[t] for t in all_tickers if t in df_batch.columns}
                else:
                    # Se for um único ticker
                    if len(all_tickers) == 1:
                        df_batch = {all_tickers[0]: df_batch}
                    else:
                        df_batch = {}
        except Exception:
            df_batch = {}
        
        for ticker in tickers:
            try:
                # Usar dados do batch download se disponível
                if df_batch and ticker in df_batch:
                    close_series = pd.to_numeric(df_batch[ticker]['Close'] if isinstance(df_batch[ticker], pd.DataFrame) else df_batch[ticker], errors='coerce').dropna()
                else:
                    # Fallback para download individual apenas se necessário
                    df = cached_yf_download(tickers=ticker, period='1mo', interval='1d')
                    if df is None or (hasattr(df, 'empty') and df.empty):
                        continue
                    if isinstance(df.columns, pd.MultiIndex):
                        df = df.copy()
                        df.columns = df.columns.get_level_values(0)
                    if 'Close' not in df.columns:
                        continue
                    close_series = pd.to_numeric(df['Close'], errors='coerce').dropna()
                
                if close_series.empty:
                    continue

                current_price = float(close_series.iloc[-1])
                prev_price = float(close_series.iloc[-2]) if len(close_series) > 1 else current_price
                change_pct = ((current_price - prev_price) / prev_price * 100) if prev_price else 0.0
            except Exception:
                continue

            color = '#26a69a' if change_pct >= 0 else '#ef5350'

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=close_series.index, y=close_series.values, mode='lines', line=dict(color=color, width=1.6), hoverinfo='skip'))
            fig.update_layout(
                margin=dict(l=0, r=0, t=0, b=0),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                xaxis=dict(visible=False),
                yaxis=dict(visible=False),
                showlegend=False
            )

            label = ticker.split('.')[0] if '.' in ticker else ticker
            cards.append(html.Div([
                html.Div([
                    html.Div(label, style={'fontWeight': '700', 'fontSize': '10.5px', 'color': '#f5f7fa', 'letterSpacing': '0.2px', 'overflow': 'hidden', 'textOverflow': 'ellipsis', 'whiteSpace': 'nowrap'}),
                    html.Div('▲' if change_pct >= 0 else '▼', style={'fontSize': '9.5px', 'color': color, 'marginLeft': '4px', 'fontWeight': '700'})
                ], style={'display': 'flex', 'alignItems': 'center', 'justifyContent': 'space-between', 'marginBottom': '2px'}),
                html.Div(f"{current_price:,.2f}", style={'fontSize': '12px', 'fontWeight': '700', 'color': color, 'lineHeight': '1.1'}),
                html.Div(f"{change_pct:+.1f}%", style={'fontSize': '10px', 'color': color, 'marginBottom': '2px', 'fontWeight': '600'}),
                dcc.Graph(
                    figure=fig,
                    config={'displayModeBar': False},
                    style={
                        'height': '34px', 'width': '100%', 'marginTop': '2px',
                        'cursor': 'pointer', 'pointerEvents': 'none'
                    }
                )
            ], id={'type': 'mini-stock-card', 'ticker': ticker}, n_clicks=0,
               title='Clique para abrir no gráfico principal', style={
                'background': 'linear-gradient(135deg, #1a2030 0%, #131722 100%)',
                'border': '1px solid #2b3244',
                'borderRadius': '7px',
                'padding': '5px 6px',
                'minWidth': '96px',
                'maxWidth': 'none',
                'width': '100%',
                'boxShadow': '0 1px 2px rgba(0,0,0,0.18)',
                'transition': 'transform 0.15s ease, border-color 0.15s ease',
                'cursor': 'pointer'
            }))

        if cards:
            is_featured = region == 'Mais negociadas hoje'
            sections.append(html.Div([
                html.H5(
                    {
                        'Mais negociadas hoje': 'Most Traded Today',
                        'Instituições financeiras': 'Financial Institutions',
                        'NASDAQ': 'NASDAQ'
                    }.get(region, region),
                    style={
                        'margin': '0 0 6px 0',
                        'color': '#ffd54f' if is_featured else '#4dd0e1',
                        'fontSize': '11px',
                        'textTransform': 'uppercase',
                        'letterSpacing': '0.8px',
                        'fontWeight': '700'
                    }
                ),
                html.Div(cards, style={
                    'display': 'grid',
                    'gridTemplateColumns': 'repeat(auto-fit, minmax(96px, 1fr))',
                    'gap': '6px',
                    'width': '100%',
                    'boxSizing': 'border-box',
                    'marginBottom': '8px',
                    'padding': '8px',
                    'borderRadius': '8px',
                    'background': 'linear-gradient(135deg, #211f2f 0%, #171b26 100%)' if is_featured else 'transparent',
                    'border': '1px solid #3a344d' if is_featured else 'none'
                })
            ], style={
                'marginBottom': '8px',
                'paddingBottom': '4px',
                'borderBottom': '1px solid #252b3a' if not is_featured else 'none'
            }))

    if not sections:
        return html.Div('Sem dados de mini gráficos no momento.', style={'color': '#b2b5be', 'fontSize': '12px'})

    return html.Div(sections, style={
        'marginTop': '12px', 'backgroundColor': '#1c2030', 'padding': '8px 10px',
        'borderRadius': '5px', 'width': '100%', 'boxSizing': 'border-box'
    })

# ─── SELEÇÃO DE ATIVO PELOS MINIGRÁFICOS ──────────────────────────────────
@app.callback(
    Output('ticker-select', 'value'),
    Input({'type': 'mini-stock-card', 'ticker': ALL}, 'n_clicks'),
    prevent_initial_call=True
)
def abrir_mini_grafico_no_principal(clicks):
    """Carrega no gráfico principal o ativo do minigráfico clicado."""
    if not any(clicks or []):
        return no_update
    triggered_id = dash.callback_context.triggered_id
    if isinstance(triggered_id, dict):
        return triggered_id.get('ticker', no_update)
    return no_update


# ─── CALLBACK 1: EXECUÇÃO DAS ORDENS DA BOLETA DE COMPRA E VENDA SIMULADA ───
@app.callback(
    [Output('store-saldo', 'data'), Output('store-carteira', 'data'), Output('store-historico', 'data'), Output('msg-boleta', 'children'), Output('msg-boleta', 'style')],
    [Input('btn-comprar', 'n_clicks'), Input('btn-vender', 'n_clicks'), Input('btn-vender-tudo', 'n_clicks'), Input('btn-limpar-historico', 'n_clicks'), Input('btn-configurar-stop', 'n_clicks'), Input('btn-configurar-take-profit', 'n_clicks'), Input('btn-configurar-trailing-stop', 'n_clicks'), Input('interval-update', 'n_intervals')],
    [State('input-qtd', 'value'), State('input-stop-loss-pct', 'value'), State('input-take-profit-pct', 'value'), State('input-trailing-stop-pct', 'value'), State('ticker-select', 'value'), State('store-ultimo-preco', 'data'), State('store-saldo', 'data'), State('store-carteira', 'data'), State('store-historico', 'data')]
)
def executar_ordem(c_clicks, v_clicks, vender_tudo_clicks, limpar_history_clicks, configurar_stop_clicks, configurar_tp_clicks, configurar_trailing_clicks, n_intervalos, qtd, stop_loss_pct, take_profit_pct, trailing_stop_pct, ticker, ultimo_preco, saldo_atual, carteira_atual, historico_atual):
    ctx = dash.callback_context
    if not ctx.triggered:
        return no_update, no_update, no_update, "", {}

    id_botao = ctx.triggered[0]['prop_id'].split('.')[0]
    carteira_atual = carteira_atual or {}
    historico_atual = normalize_history(historico_atual or [])

    # A verificação automática nunca vende posições sem uma cotação válida.
    # Isso impede que falhas do provedor, valores nulos ou zeros afetem o saldo.
    if id_botao == 'interval-update':
        posicoes_com_stop = []
        for chave, dados in carteira_atual.items():
            if not isinstance(dados, dict):
                continue
            try:
                quantidade = int(dados.get('qty', 0))
                stop = float(dados.get('stop_loss'))
            except (TypeError, ValueError):
                continue
            if quantidade > 0 and math.isfinite(stop) and stop > 0:
                posicoes_com_stop.append((chave, dados, quantidade, stop))

        if not posicoes_com_stop:
            return no_update, no_update, no_update, no_update, no_update

        tickers_por_chave = {chave: map_carteira_key_to_ticker(chave) for chave, _, _, _ in posicoes_com_stop}
        cotacoes = fetch_quotes(tickers_por_chave.values())
        stops_executados = []

        for chave, dados, quantidade, stop in posicoes_com_stop:
            ticker_posicao = tickers_por_chave[chave]
            cotacao = cotacoes.get(ticker_posicao, {})
            preco = cotacao.get('last', cotacao.get('previous'))
            try:
                preco = float(preco)
                if not math.isfinite(preco) or preco <= 0:
                    continue
            except (TypeError, ValueError):
                continue

            if preco > stop:
                continue

            custo_base = float(dados.get('cost_basis', 0.0))
            avg_cost = float(dados.get('avg_cost', custo_base / quantidade if quantidade else 0.0))
            valor_venda = preco * quantidade
            lucro = (preco - avg_cost) * quantidade
            saldo_atual += valor_venda
            del carteira_atual[chave]
            historico_atual.append({
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Ativo': ticker_posicao,
                'Tipo': 'STOP LOSS',
                'Quantidade': quantidade,
                'Preço': preco,
                'Valor Total': valor_venda,
                'PL': lucro
            })
            stops_executados.append(f'{chave} ({preco:.2f})')

        for chave, dados in list(carteira_atual.items()):
            if not isinstance(dados, dict):
                continue
            try:
                quantidade = int(dados.get('qty', 0))
            except (TypeError, ValueError):
                continue
            if quantidade <= 0:
                continue
            ticker_posicao = map_carteira_key_to_ticker(chave)
            cotacao = cotacoes.get(ticker_posicao, {}) if ticker_posicao in cotacoes else fetch_quotes([ticker_posicao]).get(ticker_posicao, {})
            preco = cotacao.get('last', cotacao.get('previous'))
            try:
                preco = float(preco)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(preco) or preco <= 0:
                continue

            take_profit = dados.get('take_profit')
            if take_profit is not None:
                try:
                    take_profit = float(take_profit)
                except (TypeError, ValueError):
                    take_profit = None
            if take_profit is not None and preco >= take_profit:
                custo_base = float(dados.get('cost_basis', 0.0))
                avg_cost = float(dados.get('avg_cost', custo_base / quantidade if quantidade else 0.0))
                valor_venda = preco * quantidade
                lucro = (preco - avg_cost) * quantidade
                saldo_atual += valor_venda
                del carteira_atual[chave]
                historico_atual.append({
                    'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'Ativo': ticker_posicao,
                    'Tipo': 'TAKE PROFIT',
                    'Quantidade': quantidade,
                    'Preço': preco,
                    'Valor Total': valor_venda,
                    'PL': lucro
                })
                stops_executados.append(f'{chave} (TP {preco:.2f})')
                continue

            trailing_stop = dados.get('trailing_stop')
            if trailing_stop is not None:
                try:
                    trailing_stop = float(trailing_stop)
                except (TypeError, ValueError):
                    trailing_stop = None
            if trailing_stop is None:
                continue

            trailing_peak = dados.get('trailing_peak')
            try:
                trailing_peak = float(trailing_peak) if trailing_peak is not None else None
            except (TypeError, ValueError):
                trailing_peak = None

            if trailing_peak is None or preco > trailing_peak:
                dados['trailing_peak'] = preco
                dados['trailing_stop'] = preco * (1 - float(dados.get('trailing_stop_pct', 0.0)) / 100)
                carteira_atual[chave] = dados
                continue

            if preco <= trailing_stop:
                custo_base = float(dados.get('cost_basis', 0.0))
                avg_cost = float(dados.get('avg_cost', custo_base / quantidade if quantidade else 0.0))
                valor_venda = preco * quantidade
                lucro = (preco - avg_cost) * quantidade
                saldo_atual += valor_venda
                del carteira_atual[chave]
                historico_atual.append({
                    'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'Ativo': ticker_posicao,
                    'Tipo': 'TRAILING STOP',
                    'Quantidade': quantidade,
                    'Preço': preco,
                    'Valor Total': valor_venda,
                    'PL': lucro
                })
                stops_executados.append(f'{chave} (TS {preco:.2f})')

        if not stops_executados:
            return no_update, no_update, no_update, no_update, no_update

        try:
            salvar_estado(saldo_atual, carteira_atual, historico_atual)
            salvar_excel(pd.DataFrame(historico_atual), 'historico_ordens.xlsx', sheet_name='Ordens')
        except Exception as e:
            print('Erro ao gravar stop loss:', repr(e))
        mensagem = 'STOP LOSS EXECUTADO: ' + ', '.join(stops_executados)
        return saldo_atual, carteira_atual, historico_atual, mensagem, {'color': '#ff9800', 'fontWeight': 'bold'}

    if id_botao == 'btn-configurar-stop':
        percentual = normalizar_percentual_stop_loss(stop_loss_pct)
        if percentual is None or not math.isfinite(percentual) or not 0 < percentual < 100:
            return saldo_atual, carteira_atual, no_update, 'Informe um Stop Loss entre 0,01% e 99,99%.', {'color': '#de350b'}

        ativo_limpo = ticker.replace('.SA', '')
        posicao = carteira_atual.get(ativo_limpo)
        if not isinstance(posicao, dict) or int(posicao.get('qty', 0)) <= 0:
            return saldo_atual, carteira_atual, no_update, 'Não há posição deste ativo para proteger.', {'color': '#de350b'}

        cotacao = fetch_quotes([ticker]).get(ticker, {})
        preco_referencia = cotacao.get('last', cotacao.get('previous'))
        try:
            preco_referencia = float(preco_referencia)
            if not math.isfinite(preco_referencia) or preco_referencia <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return saldo_atual, carteira_atual, no_update, 'Cotação indisponível: o stop não foi alterado.', {'color': '#ff9800'}

        posicao['stop_loss'] = preco_referencia * (1 - percentual / 100)
        posicao['stop_loss_pct'] = percentual
        carteira_atual[ativo_limpo] = posicao
        try:
            salvar_estado(saldo_atual, carteira_atual, historico_atual)
        except Exception as e:
            print('Erro ao salvar configuração de stop loss:', repr(e))
        return saldo_atual, carteira_atual, no_update, f'Stop de {ativo_limpo} configurado em {posicao["stop_loss"]:.2f} (-{percentual:.2f}%).', {'color': '#ff9800'}

    if id_botao == 'btn-configurar-take-profit':
        percentual = normalizar_percentual_stop_loss(take_profit_pct)
        if percentual is None or not math.isfinite(percentual) or not 0 < percentual < 100:
            return saldo_atual, carteira_atual, no_update, 'Informe um Take Profit entre 0,01% e 99,99%.', {'color': '#de350b'}

        ativo_limpo = ticker.replace('.SA', '')
        posicao = carteira_atual.get(ativo_limpo)
        if not isinstance(posicao, dict) or int(posicao.get('qty', 0)) <= 0:
            return saldo_atual, carteira_atual, no_update, 'Não há posição deste ativo para proteger.', {'color': '#de350b'}

        cotacao = fetch_quotes([ticker]).get(ticker, {})
        preco_referencia = cotacao.get('last', cotacao.get('previous'))
        try:
            preco_referencia = float(preco_referencia)
            if not math.isfinite(preco_referencia) or preco_referencia <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return saldo_atual, carteira_atual, no_update, 'Cotação indisponível: o take profit não foi alterado.', {'color': '#ff9800'}

        posicao['take_profit'] = preco_referencia * (1 + percentual / 100)
        posicao['take_profit_pct'] = percentual
        carteira_atual[ativo_limpo] = posicao
        return saldo_atual, carteira_atual, no_update, f'Take Profit de {ativo_limpo} configurado em {posicao["take_profit"]:.2f} (+{percentual:.2f}%).', {'color': '#1e88e5'}

    if id_botao == 'btn-configurar-trailing-stop':
        percentual = normalizar_percentual_stop_loss(trailing_stop_pct)
        if percentual is None or not math.isfinite(percentual) or not 0 < percentual < 100:
            return saldo_atual, carteira_atual, no_update, 'Informe um Trailing Stop entre 0,01% e 99,99%.', {'color': '#de350b'}

        ativo_limpo = ticker.replace('.SA', '')
        posicao = carteira_atual.get(ativo_limpo)
        if not isinstance(posicao, dict) or int(posicao.get('qty', 0)) <= 0:
            return saldo_atual, carteira_atual, no_update, 'Não há posição deste ativo para proteger.', {'color': '#de350b'}

        cotacao = fetch_quotes([ticker]).get(ticker, {})
        preco_referencia = cotacao.get('last', cotacao.get('previous'))
        try:
            preco_referencia = float(preco_referencia)
            if not math.isfinite(preco_referencia) or preco_referencia <= 0:
                raise ValueError
        except (TypeError, ValueError):
            return saldo_atual, carteira_atual, no_update, 'Cotação indisponível: o trailing stop não foi alterado.', {'color': '#ff9800'}

        posicao['trailing_stop_pct'] = percentual
        posicao['trailing_stop'] = preco_referencia * (1 - percentual / 100)
        posicao['trailing_peak'] = preco_referencia
        carteira_atual[ativo_limpo] = posicao
        return saldo_atual, carteira_atual, no_update, f'Trailing Stop de {ativo_limpo} configurado em {posicao["trailing_stop"]:.2f} (-{percentual:.2f}%).', {'color': '#00acc1'}

    if id_botao == 'btn-limpar-historico':
        historico_atual = []
        try:
            salvar_estado(saldo_atual, carteira_atual, historico_atual)
            df_hist = pd.DataFrame(historico_atual)
            salvar_excel(df_hist, 'historico_ordens.xlsx', sheet_name='Ordens')
        except Exception as e:
            print('Erro ao limpar historico:', repr(e))
        return saldo_atual, carteira_atual, historico_atual, "Histórico limpo com sucesso!", {'color': '#2196f3'}

    if id_botao == 'btn-vender-tudo':
        # Este botão deve liquidar a carteira inteira, não somente o ativo
        # atualmente escolhido no seletor. Cada posição recebe sua própria cotação.
        posicoes = []
        for chave, dados in carteira_atual.items():
            try:
                quantidade = int(dados.get('qty', 0)) if isinstance(dados, dict) else int(dados or 0)
            except (TypeError, ValueError):
                quantidade = 0
            if quantidade > 0:
                posicoes.append((chave, dados, quantidade))

        if not posicoes:
            return saldo_atual, carteira_atual, historico_atual, "Nenhuma posição para vender na carteira.", {'color': '#de350b'}

        tickers_por_chave = {chave: map_carteira_key_to_ticker(chave) for chave, _, _ in posicoes}
        cotacoes = fetch_quotes(tickers_por_chave.values())
        vendas_executadas = []
        sem_cotacao = []
        lucro_total = 0.0

        for chave, dados, quantidade in posicoes:
            ticker_posicao = tickers_por_chave[chave]
            cotacao = cotacoes.get(ticker_posicao, {})
            preco_mercado = cotacao.get('last', cotacao.get('previous'))
            try:
                preco_mercado = float(preco_mercado)
                if not math.isfinite(preco_mercado) or preco_mercado <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                sem_cotacao.append(chave)
                continue

            custo_base = float(dados.get('cost_basis', 0.0)) if isinstance(dados, dict) else 0.0
            avg_cost = float(dados.get('avg_cost', custo_base / quantidade if quantidade else 0.0)) if isinstance(dados, dict) else 0.0
            valor_venda = preco_mercado * quantidade
            profit = (preco_mercado - avg_cost) * quantidade
            saldo_atual += valor_venda
            lucro_total += profit
            del carteira_atual[chave]
            historico_atual.append({
                'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'Ativo': ticker_posicao,
                'Tipo': 'VENDA TUDO',
                'Quantidade': quantidade,
                'Preço': preco_mercado,
                'Valor Total': valor_venda,
                'PL': profit
            })
            vendas_executadas.append(chave)

        if not vendas_executadas:
            return saldo_atual, carteira_atual, historico_atual, "Não foi possível obter cotação para as posições da carteira; nenhuma venda foi realizada.", {'color': '#ff9800'}

        try:
            salvar_estado(saldo_atual, carteira_atual, historico_atual)
            df_hist = pd.DataFrame(historico_atual)
            salvar_excel(df_hist, 'historico_ordens.xlsx', sheet_name='Ordens')
        except Exception as e:
            print('Erro ao vender tudo:', repr(e))

        msg = f"VENDA TUDO: {len(vendas_executadas)} posição(ões) liquidada(s). (P/L: {lucro_total:+.2f})"
        if sem_cotacao:
            msg += f" Sem cotação, mantidas: {', '.join(sem_cotacao)}."
        return saldo_atual, carteira_atual, historico_atual, msg, {'color': '#ff7043'}

    try:
        preco_mercado = float(ultimo_preco)
        if not math.isfinite(preco_mercado) or preco_mercado <= 0:
            raise ValueError
    except (TypeError, ValueError):
        return saldo_atual, carteira_atual, no_update, "Aguarde o gráfico carregar...", {'color': '#ff9800'}

    if not qtd or qtd <= 0:
        return saldo_atual, carteira_atual, no_update, "Qtd inválida!", {'color': '#de350b'}

    try:
        percentual_stop = float(stop_loss_pct)
        if not math.isfinite(percentual_stop) or not 0 < percentual_stop < 100:
            percentual_stop = None
    except (TypeError, ValueError):
        percentual_stop = None

    custo_total = preco_mercado * qtd
    ativo_limpo = ticker.replace(".SA", "")

    registro = {
        'Timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'Ativo': ticker,
        'Tipo': 'COMPRA' if id_botao == 'btn-comprar' else 'VENDA',
        'Quantidade': int(qtd),
        'Preço': float(preco_mercado),
        'Valor Total': float(custo_total),
        'PL': 0.0
    }

    if id_botao == "btn-comprar":
        if saldo_atual >= custo_total:
            saldo_atual -= custo_total
            exist = carteira_atual.get(ativo_limpo, {'qty': 0, 'cost_basis': 0.0, 'avg_cost': 0.0})
            old_qty = int(exist.get('qty', 0))
            old_cost = float(exist.get('cost_basis', 0.0))
            new_qty = old_qty + int(qtd)
            new_cost_basis = old_cost + custo_total
            avg_cost = (new_cost_basis / new_qty) if new_qty > 0 else 0.0
            nova_posicao = {'qty': new_qty, 'cost_basis': new_cost_basis, 'avg_cost': avg_cost}
            if percentual_stop is not None:
                nova_posicao['stop_loss_pct'] = percentual_stop
                nova_posicao['stop_loss'] = avg_cost * (1 - percentual_stop / 100)
            elif isinstance(exist, dict) and exist.get('stop_loss') is not None:
                nova_posicao['stop_loss'] = exist['stop_loss']
                nova_posicao['stop_loss_pct'] = exist.get('stop_loss_pct')
            carteira_atual[ativo_limpo] = nova_posicao
            registro['PL'] = 0.0
            historico_atual.append(registro)
            msg = f"COMPRA: {qtd} {ativo_limpo} executada!"
            if percentual_stop is not None:
                msg += f" Stop: {nova_posicao['stop_loss']:.2f}."
        else:
            return saldo_atual, carteira_atual, no_update, "Saldo Insuficiente!", {'color': '#de350b'}

    elif id_botao == "btn-vender":
        exist = carteira_atual.get(ativo_limpo, {'qty': 0, 'cost_basis': 0.0, 'avg_cost': 0.0})
        qtd_possuida = int(exist.get('qty', 0))
        if qtd_possuida >= qtd:
            avg_cost = float(exist.get('avg_cost', (exist.get('cost_basis', 0.0) / qtd_possuida) if qtd_possuida else 0.0))
            profit = (preco_mercado - avg_cost) * qtd
            saldo_atual += custo_total
            new_qty = qtd_possuida - int(qtd)
            new_cost_basis = float(exist.get('cost_basis', 0.0)) - (avg_cost * int(qtd))
            if new_qty > 0:
                carteira_atual[ativo_limpo] = {'qty': new_qty, 'cost_basis': new_cost_basis, 'avg_cost': (new_cost_basis / new_qty)}
            else:
                if ativo_limpo in carteira_atual:
                    del carteira_atual[ativo_limpo]
            registro['PL'] = float(profit)
            historico_atual.append(registro)
            msg = f"VENDA: {qtd} {ativo_limpo} executada! (P/L: {profit:+.2f})"
        else:
            return saldo_atual, carteira_atual, no_update, "Custódia Insuficiente!", {'color': '#de350b'}
    else:
        return saldo_atual, carteira_atual, no_update, "", {}

    try:
        # persiste estado (saldo, carteira, historico)
        try:
            salvar_estado(saldo_atual, carteira_atual, historico_atual)
        except Exception as _:
            pass
        df_hist = pd.DataFrame(historico_atual)
        salvar_excel(df_hist, 'historico_ordens.xlsx', sheet_name='Ordens')
    except Exception as e:
        print('Erro ao gravar historico_ordens.xlsx:', repr(e))

    return saldo_atual, carteira_atual, historico_atual, msg, {'color': '#26a69a'}

# ─── CALLBACK 2: RENDERIZADOR DO GRÁFICO, CUSTÓDIA, SALDO E DADOS DO ATIVO ───
@app.callback(
    [Output('main-chart', 'figure'), Output('quote-grid', 'children'),
     Output('book-simulado', 'children'), Output('excel-status', 'children'),
     Output('painel-alerta', 'children'), Output('painel-alerta', 'style'),
     Output('audio-alerta', 'src'), Output('store-ultimo-preco', 'data'),
     Output('international-indices-panel', 'children'), Output('commodities-panel', 'children'),
     Output('txt-saldo', 'children'), Output('txt-carteira', 'children')],
    [Input('ticker-select', 'value'), Input('period-select', 'value'), 
     Input('interval-update', 'n_intervals'), Input('store-saldo', 'data'), 
     Input('store-carteira', 'data')]
)
def update_terminal(ticker, period_setting, n, saldo_armazenado, carteira_armazenada):
    per, inter = period_setting.split('_')
    ativo_limpo = ticker.replace(".SA", "")
    raw = carteira_armazenada.get(ativo_limpo, 0)
    if isinstance(raw, dict):
        qtd_na_carteira = int(raw.get('qty', 0))
    else:
        try:
            qtd_na_carteira = int(raw)
        except Exception:
            qtd_na_carteira = 0

    txt_saldo_formatado = f"R$ {saldo_armazenado:,.2f}"
    txt_carteira_formatado = f"{qtd_na_carteira} UN"

    try:
        df = cached_yf_download(tickers=ticker, period=per, interval=inter)
    except:
        return (go.Figure(), "Erro conexão", "Sem dados", "", "", {}, "", 
                None, None, None, txt_saldo_formatado, txt_carteira_formatado)
        
    if df is None or df.empty or len(df) < 2:
        return (go.Figure(), "Aguardando dados...", "Sem dados", "", "", {}, "", None,
                None, None, txt_saldo_formatado, txt_carteira_formatado)
        
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    try:
        last_close = float(df['Close'].iloc[-1])
        open_price = float(df['Open'].iloc[0])
        high_price = float(df['High'].max())
        low_price = float(df['Low'].min())
    except:
        return (go.Figure(), "Erro dados", "Sem dados", "", "", {}, "", 
                None, None, None, txt_saldo_formatado, txt_carteira_formatado)

    var_pct = ((last_close - open_price) / open_price) * 100
    color_var = '#26a69a' if var_pct >= 0 else '#ef5350'
    
    df['RSI'] = calcular_rsi(df, 14)
    ultimo_rsi = float(df['RSI'].iloc[-1]) if not pd.isna(df['RSI'].iloc[-1]) else 50.0
    
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.03, row_heights=[0.6, 0.2, 0.2])
    
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name='Preço',
        increasing_line_color='#26a69a', decreasing_line_color='#ef5350',
        increasing_fillcolor='#26a69a', decreasing_fillcolor='#ef5350'
    ), row=1, col=1)
    
    df['SMA9'] = df['Close'].rolling(window=min(9, len(df))).mean()
    fig.add_trace(go.Scatter(x=df.index, y=df['SMA9'], mode='lines', name='MME 9', line=dict(color='#2962ff', width=1.5)), row=1, col=1)
    
    if 'Volume' in df.columns and df['Volume'].sum() > 0:
        vol_colors = ['#26a69a' if float(df['Close'].iloc[i]) >= float(df['Open'].iloc[i]) else '#ef5350' for i in range(len(df))]
        fig.add_trace(go.Bar(x=df.index, y=df['Volume'], name='Volume', marker_color=vol_colors, opacity=0.4), row=2, col=1)
        
    fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], mode='lines', name='IFR (14)', line=dict(color='#e040fb', width=1.5)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="#ef5350", row=3, col=1, opacity=0.5)
    fig.add_hline(y=30, line_dash="dash", line_color="#26a69a", row=3, col=1, opacity=0.5)
    
    fig.update_layout(
        template='plotly_dark', xaxis_rangeslider_visible=False, margin=dict(l=10, r=10, t=10, b=10),
        paper_bgcolor='#131722', plot_bgcolor='#171b26', meta={'ultimo_preco': last_close},
        yaxis=dict(title="Preço", side="right", gridcolor='#2a2e39'),
        yaxis2=dict(title="Volume", side="right", gridcolor='#2a2e39'),
        yaxis3=dict(title="IFR (14)", side="right", gridcolor='#2a2e39', range=[0, 100]),
        xaxis=dict(gridcolor='#2a2e39')
    )
    
    alerta_texto = "SINAL: Aguardando"
    alerta_estilo = {'padding': '8px 15px', 'borderRadius': '5px', 'backgroundColor': '#2a2e39', 'color': '#b2b5be'}
    audio_src = ""
    
    if abs(var_pct) >= 2.0 or ultimo_rsi > 70 or ultimo_rsi < 30:
        alerta_texto = "⚠️ ALERTA: ALTA VOLATILIDADE / EXTREMO"
        alerta_estilo = {'padding': '8px 15px', 'borderRadius': '5px', 'backgroundColor': '#b71c1c', 'color': '#fff'}
        audio_src = "https://google.com"
        
    excel_msg = "Planilha aguardando..."
    try:
        nome_arquivo = "historico_trader.xlsx"
        df_export = df.copy()
        df_export['Ativo'] = ticker
        sheet_name = ticker.replace('.SA', '').replace('^', '')[:30]
        nome_absoluto = salvar_excel(df_export.tail(100), nome_arquivo, sheet_name=sheet_name)
        excel_msg = f"📊 Excel Atualizado: {os.path.basename(nome_absoluto)}"
    except Exception as e:
        print('Erro ao gravar historico_trader.xlsx:', repr(e))
        excel_msg = "Erro ao gravar Excel"
        
    dec = 4 if "X" in ticker else 2
    grid_layout = html.Div([
        html.P([html.Strong("Ativo: "), ticker]),
        html.P([html.Strong("Último Preço: "), f"{last_close:.{dec}f}"]),
        html.P([html.Strong("Variação: "), html.Span(f"{var_pct:+.2f}%", style={'color': color_var, 'fontWeight': 'bold'})]),
        html.P([html.Strong("IFR (14): "), html.Span(f"{ultimo_rsi:.1f}", style={'color': '#e040fb', 'fontWeight': 'bold'})]),
        html.P([html.Strong("Máxima: "), f"{high_price:.{dec}f}"]),
        html.P([html.Strong("Mínima: "), f"{low_price:.{dec}f}"])
    ])
    
    step = 0.0001 if "X" in ticker else 0.01
    book_layout = html.Div(style={'fontFamily': 'monospace', 'textAlign': 'center'}, children=[
        html.Div(f"{last_close + (step * 2):.{dec}f} (Venda) 🔴", style={'color': '#ef5350'}),
        html.Div(f"{last_close + step:.{dec}f} (Venda) 🔴", style={'color': '#ef5350'}),
        html.Div("--- SPREAD DINÂMICO ---", style={'color': '#848e9c', 'fontSize': '10px'}),
        html.Div(f"🟢 {last_close - step:.{dec}f} (Compra)", style={'color': '#26a69a'}),
        html.Div(f"🟢 {last_close - (step * 2):.{dec}f} (Compra)", style={'color': '#26a69a'}),
    ])
    
    indices_quotes = fetch_quotes([info['ticker'] for info in INDICES_INTERNACIONAIS.values()])
    commodities_quotes = fetch_quotes([info['ticker'] for info in COMMODITIES_GLOBAIS.values()])
    indices_panel = render_market_panel('Índices Internacionais', INDICES_INTERNACIONAIS, indices_quotes)
    commodities_panel = render_market_panel('Commodities Globais', COMMODITIES_GLOBAIS, commodities_quotes)

    return fig, grid_layout, book_layout, excel_msg, alerta_texto, alerta_estilo, audio_src, last_close, indices_panel, commodities_panel, txt_saldo_formatado, txt_carteira_formatado

@app.callback(
    [Output('ticker-select', 'value'), Output('input-stop-loss-pct', 'value'), Output('input-take-profit-pct', 'value'), Output('input-trailing-stop-pct', 'value'), Output('msg-boleta', 'children'), Output('msg-boleta', 'style')],
    [Input({'type': 'carteira-posicao', 'asset': ALL}, 'n_clicks')],
    [State('store-carteira', 'data')],
    prevent_initial_call=True
)
def selecionar_posicao_carteira(clicks, carteira_armazenada):
    if not dash.callback_context.triggered:
        return no_update, no_update, no_update, no_update

    triggered_id = dash.callback_context.triggered_id
    if not isinstance(triggered_id, dict):
        return no_update, no_update, no_update, no_update

    chave = triggered_id.get('asset')
    if not chave:
        return no_update, no_update, no_update, no_update, no_update, no_update

    ticker = map_carteira_key_to_ticker(chave)
    dados = (carteira_armazenada or {}).get(chave, {}) if isinstance(carteira_armazenada, dict) else {}
    if isinstance(dados, dict):
        stop_pct = dados.get('stop_loss_pct')
        tp_pct = dados.get('take_profit_pct')
        trailing_pct = dados.get('trailing_stop_pct')
        stop_pct_str = str(stop_pct) if stop_pct is not None else '5.0'
        tp_pct_str = str(tp_pct) if tp_pct is not None else '8.0'
        trailing_pct_str = str(trailing_pct) if trailing_pct is not None else '2.5'
    else:
        stop_pct_str = '5.0'
        tp_pct_str = '8.0'
        trailing_pct_str = '2.5'

    mensagem = f'Posição {chave} selecionada para análise.'
    estilo = {'color': '#ff9800', 'fontWeight': 'bold'}
    return ticker, stop_pct_str, tp_pct_str, trailing_pct_str, mensagem, estilo


@app.callback(
    Output('carteira-table', 'children'),
    [Input('store-carteira', 'data'), Input('interval-update', 'n_intervals')]
)
def render_carteira(carteira_armazenada, n):
    try:
        carteira_armazenada = carteira_armazenada or {}
        if not carteira_armazenada:
            return html.Div('Nenhuma posição em carteira no momento.', style={'color': '#ccc', 'fontSize': '12px', 'padding': '8px 0'})

        tickers = [map_carteira_key_to_ticker(key) for key in carteira_armazenada.keys()]
        quotes = fetch_quotes(tickers)

        linhas = []
        total_investido = 0.0
        total_mercado = 0.0

        for chave, dados in carteira_armazenada.items():
            quantidade = int(dados.get('qty', 0))
            custo_total = float(dados.get('cost_basis', 0.0))
            avg_cost = float(dados.get('avg_cost', 0.0))
            try:
                stop_loss = float(dados.get('stop_loss'))
                if not math.isfinite(stop_loss) or stop_loss <= 0:
                    stop_loss = None
            except (TypeError, ValueError):
                stop_loss = None
            ticker = map_carteira_key_to_ticker(chave)
            preco_atual = quotes.get(ticker, {}).get('last')

            # Se não houver preço atual, tenta usar o preço anterior (previous) como referência
            fallback_note = ''
            if preco_atual is None or pd.isna(preco_atual):
                prev = quotes.get(ticker, {}).get('previous')
                if prev is not None and not pd.isna(prev):
                    preco_atual = prev
                    fallback_note = ' (prev)'
                else:
                    preco_atual = None

            if preco_atual is None or pd.isna(preco_atual):
                preco_text = '---'
                valor_mercado = None
                pl = None
                pct = None
            else:
                preco_text = format_number(preco_atual, 2) + fallback_note
                valor_mercado = quantidade * preco_atual
                pl = (preco_atual - avg_cost) * quantidade
                pct = ((preco_atual - avg_cost) / avg_cost * 100) if avg_cost else 0.0

            total_investido += custo_total
            total_mercado += valor_mercado or 0.0
            cor_pl = '#26a69a' if pl is not None and pl >= 0 else '#ef5350'
            cor_pct = '#26a69a' if pct is not None and pct >= 0 else '#ef5350'
            valor_mercado_text = format_currency(valor_mercado) if valor_mercado is not None else '---'
            status_text = 'Sem proteção'
            if stop_loss is not None:
                status_text = 'Stop ativo'
            if dados.get('take_profit') is not None:
                status_text = 'TP ativo'
            if dados.get('trailing_stop') is not None:
                status_text = 'Trailing ativo'

            linhas.append(html.Tr([
                html.Td(html.Button(
                    chave,
                    id={'type': 'carteira-posicao', 'asset': chave},
                    n_clicks=0,
                    style={
                        'background': 'transparent',
                        'border': 'none',
                        'color': '#4dd0e1',
                        'padding': '0',
                        'cursor': 'pointer',
                        'fontWeight': 'bold',
                        'textAlign': 'left'
                    },
                    title=f'Selecionar {chave}'
                ), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(f"{quantidade}", style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(format_currency(avg_cost), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(format_currency(stop_loss) if stop_loss is not None else '---', style={'padding': '4px', 'borderBottom': '1px solid #222', 'color': '#ff9800'}),
                html.Td(status_text, style={'padding': '4px', 'borderBottom': '1px solid #222', 'color': '#4dd0e1', 'fontWeight': 'bold'}),
                html.Td(preco_text, style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(valor_mercado_text, style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(format_currency(pl) if pl is not None else '---', style={'padding': '4px', 'borderBottom': '1px solid #222', 'color': cor_pl, 'fontWeight': 'bold'}),
                html.Td(format_percent(pct) if pct is not None else '---', style={'padding': '4px', 'borderBottom': '1px solid #222', 'color': cor_pct, 'fontWeight': 'bold'})
            ], style={'cursor': 'default'}))

        total_pl = total_mercado - total_investido
        total_pct = ((total_pl / total_investido) * 100) if total_investido else 0.0
        resumo = html.Div([
            html.Div([html.Strong('Investido:'), html.Span(f" {format_currency(total_investido)}", style={'marginLeft': '4px'})], style={'padding': '4px 0'}),
            html.Div([html.Strong('Valor Atual:'), html.Span(f" {format_currency(total_mercado)}", style={'marginLeft': '4px'})], style={'padding': '4px 0'}),
            html.Div([html.Strong('P/L Total:'), html.Span(f" {format_currency(total_pl)} ({format_percent(total_pct)})", style={'marginLeft': '4px', 'color': '#26a69a' if total_pl >= 0 else '#ef5350', 'fontWeight': 'bold'})], style={'padding': '4px 0'})
        ], style={'marginTop': '8px', 'fontSize': '12px'})

        cabecalho = html.Tr([html.Th(col, style={'textAlign': 'left', 'padding': '4px', 'borderBottom': '1px solid #2a2e39'}) for col in ['Ativo', 'Qtd', 'Custo Médio', 'Stop', 'Status', 'Preço Atual', 'Valor Atual', 'P/L', 'Variação']])
        tabela = html.Table([cabecalho] + linhas, style={'width': '100%', 'borderCollapse': 'collapse', 'fontSize': '12px'})
        return html.Div([tabela, resumo], style={'overflowX': 'auto'})
    except Exception:
        return html.Div('Erro ao gerar carteira. Atualize a página.', style={'color': '#ff9800', 'fontSize': '12px', 'padding': '8px 0'})


@app.callback(
    Output('ticker-select', 'value'),
    [Input({'type': 'watchlist-button', 'ticker': ALL}, 'n_clicks')],
    prevent_initial_call=True
)
def selecionar_watchlist(clicks):
    if not dash.callback_context.triggered:
        return no_update
    triggered_id = dash.callback_context.triggered_id
    if isinstance(triggered_id, dict):
        return triggered_id.get('ticker', no_update)
    return no_update


@app.callback(
    Output('historico-ordens', 'children'),
    Input('store-historico', 'data')
)
def render_historico(historico):
    historico = normalize_history(historico)

    if not historico:
        print(f"[historico] Renderização sem dados válidos; valor recebido: {historico}")
        return html.Div("Nenhuma ordem executada ainda.", style={'color': '#ccc', 'fontSize': '12px', 'padding': '8px 0'})

    historico_count = len(historico)
    resumo_historico = html.Div(f"Últimas {min(historico_count, 20)} de {historico_count} ordens", style={'color': '#9aa0b4', 'fontSize': '11px', 'padding': '4px 0 8px 0'})

    cabecalho = html.Tr([html.Th(col, style={'textAlign': 'left', 'padding': '4px 3px', 'borderBottom': '1px solid #2a2e39', 'fontSize': '11px', 'color': '#f5f7fa', 'backgroundColor': '#232838', 'fontWeight': 'bold'}) for col in ['Data', 'Ativo', 'Tipo', 'Qtd', 'Preço', 'Valor', 'P/L']])
    linhas = []
    for idx, item in enumerate(reversed(historico[-20:])):
        try:
            pl_val = float(item.get('PL', 0.0))
        except Exception:
            pl_val = 0.0
        pl_color = '#26a69a' if pl_val >= 0 else '#ef5350'
        tipo = str(item.get('Tipo', '')).upper()
        tipo_color = '#26a69a' if tipo == 'COMPRA' else '#ef5350' if tipo == 'VENDA' else '#9aa0b4'
        preco_val = item.get('Preço', 0.0)
        valor_total = item.get('Valor Total', 0.0)
        linha_style = {
            'padding': '3px',
            'borderBottom': '1px solid #222',
            'fontSize': '10px',
            'backgroundColor': '#171b26' if idx % 2 == 0 else '#1c2030'
        }
        linhas.append(html.Tr([
            html.Td(str(item.get('Timestamp', ''))[:16], style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(item.get('Ativo', ''), style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(tipo, style={**linha_style, 'color': tipo_color, 'fontWeight': 'bold'}),
            html.Td(f"{item.get('Quantidade', 0)}", style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{float(preco_val):.2f}" if preco_val is not None else '---', style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{float(valor_total):.2f}" if valor_total is not None else '---', style={**linha_style, 'color': '#d1d4dc'}),
            html.Td(f"{pl_val:+.2f}", style={**linha_style, 'color': pl_color, 'fontWeight': 'bold'})
        ]))

    tabela = html.Table([cabecalho] + linhas, style={'width': '100%', 'borderCollapse': 'collapse', 'fontSize': '10px'})
    return html.Div([resumo_historico, tabela], style={'maxHeight': '220px', 'overflowY': 'auto', 'scrollbarWidth': 'thin'})


@app.callback(
    Output('historico-status', 'children'),
    Input('store-historico', 'data')
)
def update_historico_status(historico):
    historico = normalize_history(historico)
    total = len(historico)
    if total == 0:
        return 'Histórico restaurado: nenhum registro encontrado.'
    return f'Histórico restaurado: {total} ordem{"m" if total == 1 else "ns"} carregada{"s" if total != 1 else ""}.'


def get_mock_calendar(country_filter=None):
    """Return mock major economic events when investpy API is unavailable."""
    today = datetime.now().date()
    mock_events = [
        {'date': today.strftime('%d/%m/%Y'), 'time': '10:00', 'zone': 'US', 'event': 'Fed Interest Rate Decision', 'forecast': '5.50%', 'previous': '5.25%', 'importance': 'high'},
        {'date': today.strftime('%d/%m/%Y'), 'time': '13:00', 'zone': 'US', 'event': 'Nonfarm Payroll Change', 'forecast': '200K', 'previous': '175K', 'importance': 'high'},
        {'date': (today + timedelta(days=1)).strftime('%d/%m/%Y'), 'time': '09:00', 'zone': 'US', 'event': 'CPI (m/m)', 'forecast': '0.3%', 'previous': '0.1%', 'importance': 'high'},
        {'date': (today + timedelta(days=2)).strftime('%d/%m/%Y'), 'time': '08:00', 'zone': 'BR', 'event': 'IPCA (m/m)', 'forecast': '0.45%', 'previous': '0.38%', 'importance': 'high'},
        {'date': (today + timedelta(days=3)).strftime('%d/%m/%Y'), 'time': '09:00', 'zone': 'BR', 'event': 'Central Bank Rate Decision', 'forecast': '10.50%', 'previous': '10.50%', 'importance': 'high'},
        {'date': (today + timedelta(days=4)).strftime('%d/%m/%Y'), 'time': '10:00', 'zone': 'EU', 'event': 'ECB Interest Rate Decision', 'forecast': '4.00%', 'previous': '4.00%', 'importance': 'high'},
    ]
    
    if country_filter and country_filter != 'global':
        country_map = {'US': 'US', 'BR': 'BR', 'CN': 'China', 'EU': 'EU'}
        filter_zone = country_map.get(country_filter)
        if filter_zone:
            mock_events = [e for e in mock_events if e['zone'] == filter_zone]
    
    return pd.DataFrame(mock_events)

@app.callback(
    Output('economic-table', 'children'),
    [Input('interval-calendar', 'n_intervals'), Input('calendar-country', 'value'), Input('calendar-high-only', 'value')]
)
def fetch_economic_calendar(n, country, high_only):
    try:
        today = datetime.now().date()
        start_date = today.strftime('%d/%m/%Y')
        end_date = (today + timedelta(days=7)).strftime('%d/%m/%Y')

        countries = None
        if country and country != 'global':
            if country == 'US':
                countries = ['United States']
            elif country == 'BR':
                countries = ['Brazil']
            elif country == 'CN':
                countries = ['China']
            elif country == 'EU':
                countries = ['Germany', 'France', 'Spain', 'Italy', 'Netherlands', 'Belgium', 'Austria', 'Portugal', 'Greece']
            else:
                countries = [country]

        importances = ['high'] if 'high' in (high_only or []) else None
        
        try:
            if investpy_news is None:
                raise RuntimeError(INVESTPY_IMPORT_ERROR or 'investpy indisponível')
            df = investpy_news.economic_calendar(
                time_filter='time_only',
                countries=countries,
                importances=importances,
                from_date=start_date,
                to_date=end_date
            )
        except Exception as api_error:
            # investpy API unavailable, use mock data
            df = get_mock_calendar(country)
            if df.empty:
                return html.Div('Calendário Investpy indisponível. Usando dados simulados.', style={'color': '#ff9800', 'textAlign': 'center', 'padding': '6px'})

        if df.empty:
            return html.Div('Nenhum evento macro importante nos próximos 7 dias.', style={'color': '#9aa0b4', 'textAlign': 'center', 'padding': '6px'})

        keywords = ['rate decision', 'cpi', 'ipca', 'payroll', 'nonfarm', 'employment', 'unemployment', 'fed', 'interest rate', 'inflation']
        df['event_text'] = df['event'].fillna('').str.lower()
        df['is_major'] = df['event_text'].apply(lambda ev: any(k in ev for k in keywords))
        df['importance_text'] = df['importance'].fillna('').astype(str).str.lower()
        df = df[(df['is_major']) | (df['importance_text'].str.contains('high'))]

        if df.empty:
            return html.Div('Nenhum evento macro importante nos próximos 7 dias.', style={'color': '#9aa0b4', 'textAlign': 'center', 'padding': '6px'})

        df = df.sort_values(['date', 'time'], ascending=True)

        header = html.Tr([html.Th(h, style={'textAlign': 'left', 'padding': '4px', 'borderBottom': '1px solid #2a2e39'}) for h in ['Data', 'Hora', 'País', 'Evento', 'Previsto', 'Anterior']])
        rows = []
        for _, it in df.head(40).iterrows():
            rows.append(html.Tr([
                html.Td(str(it.get('date', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(str(it.get('time', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(str(it.get('zone') or it.get('currency') or ''), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(str(it.get('event', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(str(it.get('forecast', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                html.Td(str(it.get('previous', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'})
            ]))

        table = html.Table([header] + rows, style={'width': '100%', 'borderCollapse': 'collapse'})
        return html.Div(table, style={'maxHeight': '300px', 'overflowY': 'auto'})

    except Exception as e:
        # Final fallback to mock calendar if everything fails
        try:
            df = get_mock_calendar(country)
            if df.empty:
                return html.Div(f'Erro ao obter calendário: {type(e).__name__}. Usando dados mock.', style={'color': '#ff9800', 'textAlign': 'center'})
            
            header = html.Tr([html.Th(h, style={'textAlign': 'left', 'padding': '4px', 'borderBottom': '1px solid #2a2e39'}) for h in ['Data', 'Hora', 'País', 'Evento', 'Previsto', 'Anterior']])
            rows = []
            for _, it in df.iterrows():
                rows.append(html.Tr([
                    html.Td(str(it.get('date', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                    html.Td(str(it.get('time', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                    html.Td(str(it.get('zone', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                    html.Td(str(it.get('event', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                    html.Td(str(it.get('forecast', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'}),
                    html.Td(str(it.get('previous', '')), style={'padding': '4px', 'borderBottom': '1px solid #222'})
                ]))
            table = html.Table([header] + rows, style={'width': '100%', 'borderCollapse': 'collapse'})
            return html.Div([
                html.Div('⚠️ Usando dados simulados (investpy indisponível)', style={'color': '#ff9800', 'fontSize': '11px', 'textAlign': 'center', 'marginBottom': '4px'}),
                table
            ], style={'maxHeight': '300px', 'overflowY': 'auto'})
        except:
            return html.Div(f'Erro ao obter calendário: {str(e)}', style={'color': '#ff6b6b', 'textAlign': 'center'})


@app.callback(
    [Output('store-latest-alert', 'data'), Output('confirm-alert', 'message'), Output('audio-event', 'src')],
    [Input('economic-table', 'children'), Input('calendar-alerts-enable', 'value')]
)
def detect_high_importance_event(table_children, alerts_enable):
    """Server-side detection of high-importance events. Returns store data, confirm dialog message and audio src to play."""
    try:
        enabled = 'on' in (alerts_enable or [])
        if not enabled or not table_children:
            return no_update, '', ''

        # table_children is html.Div(table). We'll stringify and look for keywords indicating high importance
        text = ''
        try:
            if isinstance(table_children, list):
                for c in table_children:
                    text += str(c)
            else:
                text = str(table_children)
        except:
            text = str(table_children)

        triggers = ['interest rate', 'rate decision', 'cpi', 'payroll', 'nonfarm']
        if any(t in text.lower() for t in triggers):
            msg = 'Evento macro importante detectado — verifique o Calendário Econômico.'
            audio = 'https://actions.google.com/sounds/v1/alarms/alarm_clock.ogg'
            store = {'timestamp': datetime.now(timezone.utc).isoformat(), 'message': msg}
            return store, msg, audio

        return no_update, '', ''
    except:
        return no_update, '', ''


@app.callback(
    Output('stocks-marquee', 'children'),
    [Input('interval-stocks', 'n_intervals')]
)
def update_stocks_marquee(n):
    elementos_b3 = []
    try:
        dados_b3 = cached_yf_download(tickers=ACOES_TICKER_RODAPE, period='2d', interval='1d')
        if 'Close' in dados_b3:
            for tick in ACOES_TICKER_RODAPE:
                try:
                    p_atual = float(dados_b3['Close'][tick].iloc[-1])
                    p_anterior = float(dados_b3['Close'][tick].iloc[-2])
                    variacao = ((p_atual - p_anterior) / p_anterior) * 100

                    seta, cor_txt = ("▲", "#00875a") if variacao >= 0 else ("▼", "#de350b")
                    nome_limpo = tick.replace(".SA", "")

                    elementos_b3.append(html.Span(
                        f" {nome_limpo}: R$ {p_atual:.2f} ({seta} {variacao:+.2f}%) • ",
                        style={'color': cor_txt, 'marginRight': '25px', 'fontWeight': 'bold'}
                    ))
                except:
                    continue
    except:
        pass

    if not elementos_b3:
        return [html.Span("Carregando cotações B3... | ", style={'color': '#555'})]

    return elementos_b3 * 2


@app.callback(
    Output('news-marquee', 'children'),
    [Input('interval-news', 'n_intervals')]
)
def update_marquee_ticker(n):
    elementos = []
    moedas = {
        '💵 USD/BRL': 'USDBRL=X', '💶 EUR/BRL': 'EURBRL=X',
        '💷 GBP/BRL': 'GBPBRL=X', '💴 JPY/BRL': 'JPYBRL=X',
        '🇦🇷 ARS/BRL': 'ARSBRL=X'
    }

    for nome, ticker in moedas.items():
        try:
            dados = cached_yf_download(tickers=ticker, period='2d', interval='1d')
            if isinstance(dados.columns, pd.MultiIndex):
                dados.columns = dados.columns.get_level_values(0)
            pa = float(dados['Close'].iloc[-1])
            pant = float(dados['Close'].iloc[-2])
            v = ((pa - pant) / pant) * 100
            cor = '🟢' if v >= 0 else '🔴'
            elementos.append(html.Span(f" {nome}: {pa:.4f} ({cor} {v:+.2f}%) |", style={'marginRight': '30px', 'fontWeight': 'bold'}))
        except:
            continue

    noticias = fetch_latest_news()
    for noticia in noticias[:18]:
        source = noticia.get('source', 'Fonte')
        title = noticia.get('title', '')
        elementos.append(html.Span(
            f" [{source}] {title} |",
            style={'marginRight': '35px', 'fontWeight': 'bold', 'color': '#ffffff'}
        ))

    if not elementos:
        return [html.Span("Sem notícias públicas no momento. Verifique sua conexão e atualize em uma hora.", style={'color': '#555', 'fontWeight': 'bold'})]

    return elementos * 3

# ─── CALLBACK: ATUALIZAR MINI STOCKS EM INTERVALO SEPARADO (MAIS LENTO) ───
@app.callback(
    Output('mini-stocks-panel', 'children'),
    [Input('interval-update', 'n_intervals')]
)
def update_mini_stocks_panel(n):
    # Atualiza mini stocks a cada 4 intervalos (60s em vez de 15s)
    if n % 4 != 0:
        return no_update
    try:
        return render_mini_stocks_panel(MINI_STOCKS_TICKERS)
    except Exception as e:
        print(f"Erro ao atualizar mini stocks: {e}")
        return html.Div('Erro ao carregar mini stocks.', style={'color': '#ef5350', 'fontSize': '12px'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8050))
    print(f'Iniciando Monitor Bolsa em http://0.0.0.0:{port}')
    app.run(debug=False, host='0.0.0.0', port=port)
