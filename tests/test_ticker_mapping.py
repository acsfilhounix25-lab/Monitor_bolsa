import importlib.util
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / 'monitor_bolsa.py'

spec = importlib.util.spec_from_file_location('monitor_bolsa', MODULE_PATH)
monitor_bolsa = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor_bolsa)


def test_update_mini_stocks_panel_renders_on_initial_call(monkeypatch):
    rendered = {}

    def fake_render(tickers_by_region):
        rendered['tickers'] = tickers_by_region
        return 'mini-panel'

    monkeypatch.setattr(monitor_bolsa, 'render_mini_stocks_panel', fake_render)

    assert monitor_bolsa.update_mini_stocks_panel(0) == 'mini-panel'
    assert rendered['tickers'] == monitor_bolsa.MINI_STOCKS_TICKERS


def test_map_carteira_key_to_ticker_uses_correct_symbols():
    assert monitor_bolsa.map_carteira_key_to_ticker('BBD') == 'BBD'
    assert monitor_bolsa.map_carteira_key_to_ticker('SPCE') == 'SPCE'
    assert monitor_bolsa.map_carteira_key_to_ticker('BBDC4') == 'BBDC4.SA'
    assert monitor_bolsa.map_carteira_key_to_ticker('PETR4') == 'PETR4.SA'


def test_global_assets_include_major_international_stocks():
    values = {item['value'] for item in monitor_bolsa.ATIVOS}

    assert 'AAPL' in values
    assert 'MSFT' in values
    assert 'NVDA' in values
    assert 'TSLA' in values
    assert 'BABA' in values


def test_global_assets_keep_legacy_tickers_available_for_trading():
    values = {item['value'] for item in monitor_bolsa.ATIVOS}

    assert 'SPCE' in values
    assert 'BBD' in values
