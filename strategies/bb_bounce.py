"""
BB Middle-Band Bounce Strategy
進場條件：
  LONG : 前一根穿上軌，此根回落在中軌上方
  SHORT: 前一根穿下軌，此根回升在中軌下方
出場： TP / SL
"""
import pandas as pd
import numpy as np


def calc_bb(df: pd.DataFrame, period: int = 20, std_mult: float = 2.0) -> pd.DataFrame:
    df = df.copy()
    df['mid']   = df['close'].rolling(period).mean()
    df['std']   = df['close'].rolling(period).std()
    df['upper'] = df['mid'] + std_mult * df['std']
    df['lower'] = df['mid'] - std_mult * df['std']
    return df


def generate_signals(df: pd.DataFrame, period: int = 20, std_mult: float = 2.0) -> pd.DataFrame:
    df = calc_bb(df, period, std_mult)
    signals = []
    for i in range(1, len(df)):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        sig  = 0
        if prev['close'] >= prev['upper'] and curr['close'] > curr['mid'] and curr['close'] < curr['upper']:
            sig = 1
        elif prev['close'] <= prev['lower'] and curr['close'] < curr['mid'] and curr['close'] > curr['lower']:
            sig = -1
        signals.append(sig)
    df = df.iloc[1:].copy()
    df['signal'] = signals
    return df


def backtest(
    df: pd.DataFrame,
    period: int     = 20,
    std_mult: float = 2.0,
    tp_pct: float   = 0.015,
    sl_pct: float   = 0.008,
    fee_pct: float  = 0.0006,
) -> dict:
    df = generate_signals(df, period, std_mult)
    trades   = []
    position = None

    for _, row in df.iterrows():
        if position is None:
            if row['signal'] != 0:
                position = {
                    'entry_price': row['close'],
                    'side':        row['signal'],
                    'entry_time':  str(row['timestamp']),
                    'tp': row['close'] * (1 + row['signal'] * tp_pct),
                    'sl': row['close'] * (1 - row['signal'] * sl_pct),
                }
        else:
            s  = position['side']
            ep = position['entry_price']
            hit_tp = (s ==  1 and row['high'] >= position['tp']) or \
                     (s == -1 and row['low']  <= position['tp'])
            hit_sl = (s ==  1 and row['low']  <= position['sl']) or \
                     (s == -1 and row['high'] >= position['sl'])
            if hit_tp or hit_sl:
                exit_price = position['tp'] if hit_tp else position['sl']
                pnl = s * (exit_price - ep) / ep - fee_pct * 2
                trades.append({
                    'entry_time':  position['entry_time'],
                    'exit_time':   str(row['timestamp']),
                    'side':        'LONG' if s == 1 else 'SHORT',
                    'entry_price': round(ep, 4),
                    'exit_price':  round(exit_price, 4),
                    'pnl_pct':     round(pnl * 100, 4),
                    'result':      'WIN' if pnl > 0 else 'LOSS',
                })
                position = None

    if not trades:
        return {'total': 0, 'win_rate': 0, 'total_pnl': 0, 'avg_pnl': 0,
                'max_win': 0, 'max_loss': 0, 'trades': []}

    total     = len(trades)
    wins      = sum(1 for t in trades if t['result'] == 'WIN')
    total_pnl = sum(t['pnl_pct'] for t in trades)
    return {
        'total':     total,
        'win_rate':  round(wins / total * 100, 2),
        'total_pnl': round(total_pnl, 4),
        'avg_pnl':   round(total_pnl / total, 4),
        'max_win':   round(max(t['pnl_pct'] for t in trades), 4),
        'max_loss':  round(min(t['pnl_pct'] for t in trades), 4),
        'trades':    trades[-50:],
    }
