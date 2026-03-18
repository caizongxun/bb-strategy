"""
BB Middle-Band Bounce Strategy v2

進場邏輯：
  LONG:
    1. 前一根 K 棒穿出上軌 (prev.close >= prev.upper)
    2. 此根 low 测試中軌 (low <= mid * 1.003)  <- 確認有回落测試
    3. 此根 close 守住中軌 (close > mid)          <- 支撇有效
    4. 此根為陽線 (close > open)                   <- 有反彈力道
    5. BB 寬度足夠 ((upper-lower)/mid > 0.008)     <- 排除熱门行情

  SHORT:
    1. 前一根 K 棒穿出下軌 (prev.close <= prev.lower)
    2. 此根 high 测試中軌 (high >= mid * 0.997)
    3. 此根 close 守不住中軌 (close < mid)
    4. 此根為陰線 (close < open)
    5. BB 寬度足夠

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
    df['bb_width'] = (df['upper'] - df['lower']) / df['mid']
    return df


def generate_signals(
    df: pd.DataFrame,
    period: int     = 20,
    std_mult: float = 2.0,
    mid_tol: float  = 0.003,   # low/high 测試中軌的容差 (0.3%)
    min_bb_width: float = 0.008,  # BB 最小寬度
) -> pd.DataFrame:
    df = calc_bb(df, period, std_mult)
    signals = []

    for i in range(1, len(df)):
        prev = df.iloc[i - 1]
        curr = df.iloc[i]
        sig  = 0

        # BB 寬度過筎 - 表示行情沒波動不適合進場
        if curr['bb_width'] < min_bb_width:
            signals.append(0)
            continue

        mid = curr['mid']

        # LONG條件
        long_cond = (
            prev['close'] >= prev['upper']          # 前一根穿出上軌
            and curr['low']   <= mid * (1 + mid_tol)  # 此根 low 有回落测試中軌
            and curr['close'] > mid                   # 收盤守住中軌
            and curr['close'] > curr['open']           # 陽線
        )

        # SHORT條件
        short_cond = (
            prev['close'] <= prev['lower']           # 前一根穿出下軌
            and curr['high']  >= mid * (1 - mid_tol)  # 此根 high 有彈回测試中軌
            and curr['close'] < mid                   # 收盤守不住中軌
            and curr['close'] < curr['open']           # 陰線
        )

        if long_cond:
            sig = 1
        elif short_cond:
            sig = -1

        signals.append(sig)

    df = df.iloc[1:].copy()
    df['signal'] = signals
    return df


def backtest(
    df: pd.DataFrame,
    period: int       = 20,
    std_mult: float   = 2.0,
    tp_pct: float     = 0.015,
    sl_pct: float     = 0.008,
    fee_pct: float    = 0.0006,
    mid_tol: float    = 0.003,
    min_bb_width: float = 0.008,
) -> dict:
    df = generate_signals(df, period, std_mult, mid_tol, min_bb_width)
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
