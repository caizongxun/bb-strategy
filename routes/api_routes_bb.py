"""
BB Bounce + Grid API Blueprint v2
"""
import pandas as pd
from flask import Blueprint, request, jsonify

try:
    import ccxt
    HAS_CCXT = True
except ImportError:
    HAS_CCXT = False

from strategies.bb_bounce import backtest, generate_signals

bb_bp = Blueprint('bb', __name__)


def get_exchange(api_key='', api_secret='', demo=True):
    if not HAS_CCXT:
        raise RuntimeError('ccxt not installed. Run: pip install ccxt')
    ex = ccxt.bybit({
        'apiKey': api_key,
        'secret': api_secret,
        'options': {'defaultType': 'linear'},
    })
    if demo:
        ex.set_sandbox_mode(True)
    return ex


def fetch_ohlcv(symbol, timeframe, limit=500, api_key='', api_secret='', demo=True):
    ex  = get_exchange(api_key, api_secret, demo)
    raw = ex.fetch_ohlcv(symbol, timeframe, limit=limit)
    df  = pd.DataFrame(raw, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
    return df


@bb_bp.route('/api/bb/backtest', methods=['POST'])
def bb_backtest():
    d      = request.json or {}
    symbol = d.get('symbol',    'BTCUSDT')
    tf     = d.get('timeframe', '15m')
    period = int(d.get('period',   20))
    mult   = float(d.get('std_mult', 2.0))
    tp     = float(d.get('tp_pct',   1.5)) / 100
    sl     = float(d.get('sl_pct',   0.8)) / 100
    limit  = int(d.get('limit',    500))
    mid_tol      = float(d.get('mid_tol',      0.3)) / 100
    min_bb_width = float(d.get('min_bb_width', 0.8)) / 100
    api_key = d.get('api_key', '')
    api_sec = d.get('api_secret', '')
    demo    = bool(d.get('demo', True))
    try:
        df     = fetch_ohlcv(symbol, tf, limit, api_key, api_sec, demo)
        result = backtest(df, period, mult, tp, sl, mid_tol=mid_tol, min_bb_width=min_bb_width)
        return jsonify({'ok': True, 'result': result})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


@bb_bp.route('/api/bb/live_signal', methods=['POST'])
def bb_live_signal():
    d      = request.json or {}
    symbol = d.get('symbol',    'BTCUSDT')
    tf     = d.get('timeframe', '15m')
    period = int(d.get('period',   20))
    mult   = float(d.get('std_mult', 2.0))
    mid_tol      = float(d.get('mid_tol',      0.3)) / 100
    min_bb_width = float(d.get('min_bb_width', 0.8)) / 100
    api_key = d.get('api_key', '')
    api_sec = d.get('api_secret', '')
    demo    = bool(d.get('demo', True))
    try:
        df   = fetch_ohlcv(symbol, tf, 100, api_key, api_sec, demo)
        sdf  = generate_signals(df, period, mult, mid_tol, min_bb_width)
        last = sdf.iloc[-1]
        sig  = int(last['signal'])
        return jsonify({
            'ok':       True,
            'symbol':   symbol,
            'tf':       tf,
            'signal':   sig,
            'label':    'LONG' if sig == 1 else ('SHORT' if sig == -1 else 'WAIT'),
            'close':    round(float(last['close']), 4),
            'mid':      round(float(last['mid']),   4),
            'upper':    round(float(last['upper']), 4),
            'lower':    round(float(last['lower']), 4),
            'bb_width': round(float(last['bb_width']) * 100, 3),
        })
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


@bb_bp.route('/api/bb/place_order', methods=['POST'])
def bb_place_order():
    d        = request.json or {}
    symbol   = d.get('symbol',   'BTCUSDT')
    side     = d.get('side',     'Buy')
    qty      = float(d.get('qty', 0.001))
    tp_price = d.get('tp_price', None)
    sl_price = d.get('sl_price', None)
    api_key  = d.get('api_key',  '')
    api_sec  = d.get('api_secret', '')
    demo     = bool(d.get('demo', True))
    try:
        ex     = get_exchange(api_key, api_sec, demo)
        params = {}
        if tp_price: params['takeProfit'] = str(tp_price)
        if sl_price: params['stopLoss']   = str(sl_price)
        order  = ex.create_market_order(symbol, side.lower(), qty, params=params)
        return jsonify({'ok': True, 'order_id': order['id'], 'status': order['status']})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)}), 500


GRID_PRESETS = {
    'USDT/USDC': {'range_low': 0.9990, 'range_high': 1.0010, 'grids': 10,
                  'note': '穩定幣對，區間極小、風險極低，年化約 5~15%'},
    'BTCUSDT':   {'range_low': None,   'range_high': None,   'grids': 20,
                  'note': '依目前價格 +-3% 設定區間，震筊行情使用'},
    'ETHUSDT':   {'range_low': None,   'range_high': None,   'grids': 20,
                  'note': '依目前價格 +-4% 設定區間，波動較大格距要寬'},
}


@bb_bp.route('/api/grid/presets', methods=['GET'])
def grid_presets():
    return jsonify({'ok': True, 'presets': GRID_PRESETS})
