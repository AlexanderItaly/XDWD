import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA_PATH = Path('xdwd_yahoo.csv')
COST_BPS = 5.0
ALLOC = 1.0


def load_data():
    if DATA_PATH.exists():
        frame = pd.read_csv(DATA_PATH, index_col=0, parse_dates=True)
    else:
        import yfinance as yf
        frame = yf.download('XDWD.DE', start='2015-01-01', auto_adjust=False, progress=False)
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame[['Open', 'High', 'Low', 'Close']].apply(pd.to_numeric, errors='coerce')
    frame = frame[~frame.index.duplicated()].sort_index()
    frame = frame.replace([np.inf, -np.inf], np.nan).dropna()
    frame = frame[(frame > 0).all(axis=1)]
    frame['High'] = frame[['Open', 'High', 'Low', 'Close']].max(axis=1)
    frame['Low'] = frame[['Open', 'High', 'Low', 'Close']].min(axis=1)
    return frame


def make_target(frame, spec):
    close = frame['Close']
    kind = spec['type']
    if kind == 'sma':
        signal = close > close.rolling(spec['slow']).mean()
        warmup = spec['slow']
    elif kind == 'cross':
        fast = close.rolling(spec['fast']).mean()
        slow = close.rolling(spec['slow']).mean()
        signal = fast > slow
        warmup = spec['slow']
    elif kind == 'donchian':
        prior_high = frame['High'].rolling(spec['n']).max().shift(1)
        signal = close > prior_high
        warmup = spec['n']
    elif kind == 'momentum':
        signal = close > close.shift(spec['n'])
        warmup = spec['n']
    else:
        raise ValueError(kind)
    target = signal.fillna(False).astype(int)
    target.iloc[:warmup] = 0
    return target


def run_backtest(frame, target, cost_bps=COST_BPS, alloc=ALLOC):
    open_ = frame['Open'].to_numpy(dtype=float)
    close = frame['Close'].to_numpy(dtype=float)
    n = len(frame)
    positions = np.zeros(n, dtype=int)
    if n > 1:
        positions[1:] = target.to_numpy(dtype=int)[:-1]
    previous_positions = np.zeros(n, dtype=int)
    previous_positions[1:] = positions[:-1]
    overnight = np.zeros(n, dtype=float)
    overnight[1:] = open_[1:] / close[:-1] - 1.0
    intraday = close / open_ - 1.0
    changes = np.zeros(n, dtype=bool)
    changes[1:] = positions[1:] != positions[:-1]
    cost_factor = 1.0 - alloc * cost_bps / 1e4
    factors = (1.0 + alloc * previous_positions * overnight) * (1.0 + alloc * positions * intraday)
    factors *= np.where(changes, cost_factor, 1.0)
    equity = np.cumprod(factors)
    trades = int(changes.sum())
    if positions[-1]:
        equity[-1] *= cost_factor
        trades += 1
    return pd.Series(equity, index=frame.index), positions, trades


def buy_hold(frame):
    return pd.Series(frame['Close'].to_numpy(dtype=float) / frame['Open'].iloc[0], index=frame.index)


def perf_from_equity(equity):
    returns = equity.pct_change().dropna()
    years = max((equity.index[-1] - equity.index[0]).days / 365.25, 1e-9)
    final = float(equity.iloc[-1])
    cagr = final ** (1 / years) - 1 if final > 0 else -1.0
    maxdd = float((equity / equity.cummax() - 1).min())
    sharpe = float(returns.mean() / returns.std() * np.sqrt(252)) if returns.std() > 0 else np.nan
    calmar = cagr / abs(maxdd) if maxdd < 0 and not np.isnan(cagr) else np.nan
    return {'CAGR': cagr, 'MaxDD': maxdd, 'Sharpe': sharpe, 'Calmar': calmar, 'FinalX': final}


def candidate_specs():
    specs = []
    for slow in [150, 200, 250, 300]:
        specs.append({'name': f'SMA{slow}', 'type': 'sma', 'slow': slow})
    for fast, slow in [(20, 200), (50, 200), (50, 250), (50, 300), (20, 250)]:
        specs.append({'name': f'Cross{fast}_{slow}', 'type': 'cross', 'fast': fast, 'slow': slow})
    for n in [20, 60, 120, 252]:
        specs.append({'name': f'Donchian{n}', 'type': 'donchian', 'n': n})
    for n in [126, 252]:
        specs.append({'name': f'Momentum{n}', 'type': 'momentum', 'n': n})
    return specs


def evaluate(frame, spec):
    target = make_target(frame, spec)
    equity, positions, trades = run_backtest(frame, target)
    perf = perf_from_equity(equity)
    perf['trades'] = trades
    perf['exposure'] = float(positions.mean())
    return perf


def main():
    frame = load_data()
    specs = candidate_specs()
    full_rows = []
    for spec in specs:
        row = {'strategy': spec['name'], **spec, **evaluate(frame, spec)}
        full_rows.append(row)
    full = pd.DataFrame(full_rows).sort_values('CAGR', ascending=False)
    benchmark_full = perf_from_equity(buy_hold(frame))

    folds = []
    oos_chunks = []
    bh_chunks = []
    cumulative = 1.0
    bh_cumulative = 1.0
    years = sorted(frame.index.year.unique())
    for year in years:
        if year < years[0] + 3:
            continue
        train = frame[frame.index < pd.Timestamp(f'{year}-01-01')]
        test = frame[(frame.index >= pd.Timestamp(f'{year}-01-01')) & (frame.index < pd.Timestamp(f'{year + 1}-01-01'))]
        if len(train) < 750 or len(test) < 20:
            continue
        best = None
        for spec in specs:
            perf = evaluate(train, spec)
            score = perf['Calmar'] if not np.isnan(perf['Calmar']) else -np.inf
            if perf['trades'] < 10:
                score = -np.inf
            if best is None or score > best[0]:
                best = (score, spec, perf)
        if best is None:
            continue
        _, spec, train_perf = best
        full_target = make_target(frame, spec)
        test_target = full_target.loc[test.index]
        test_equity, _, test_trades = run_backtest(test, test_target)
        test_perf = perf_from_equity(test_equity)
        test_bh = buy_hold(test)
        test_bh_perf = perf_from_equity(test_bh)
        folds.append({
            'year': year,
            'strategy': spec['name'],
            'train_CAGR': train_perf['CAGR'],
            'train_Calmar': train_perf['Calmar'],
            'test_CAGR': test_perf['CAGR'],
            'test_MaxDD': test_perf['MaxDD'],
            'test_Sharpe': test_perf['Sharpe'],
            'test_trades': test_trades,
            'bh_test_CAGR': test_bh_perf['CAGR'],
        })
        oos_chunks.append(test_equity * cumulative)
        bh_chunks.append(test_bh * bh_cumulative)
        cumulative *= test_equity.iloc[-1]
        bh_cumulative *= test_bh.iloc[-1]

    oos_equity = pd.concat(oos_chunks) if oos_chunks else pd.Series(dtype=float)
    bh_equity = pd.concat(bh_chunks) if bh_chunks else pd.Series(dtype=float)
    oos_perf = perf_from_equity(oos_equity) if len(oos_equity) else {}
    bh_oos_perf = perf_from_equity(bh_equity) if len(bh_equity) else {}
    folds_df = pd.DataFrame(folds)

    print('=== FULL PERIOD ===')
    print(frame.index[0].date(), '->', frame.index[-1].date(), 'rows:', len(frame))
    print(full[['strategy', 'CAGR', 'MaxDD', 'Sharpe', 'Calmar', 'FinalX', 'trades', 'exposure']].round(4).to_string(index=False))
    print('Buy & Hold:', {k: round(v, 4) if isinstance(v, float) else v for k, v in benchmark_full.items()})
    print('\n=== WALK-FORWARD FOLDS ===')
    if len(folds_df):
        print(folds_df.round(4).to_string(index=False))
    print('\n=== OOS CHAINED ===')
    print('OOS:', {k: round(v, 4) if isinstance(v, float) else v for k, v in oos_perf.items()})
    print('Buy & Hold OOS:', {k: round(v, 4) if isinstance(v, float) else v for k, v in bh_oos_perf.items()})

    results = {
        'data': {'start': str(frame.index[0].date()), 'end': str(frame.index[-1].date()), 'rows': len(frame)},
        'cost_bps': COST_BPS,
        'full_period': full_rows,
        'benchmark_full': benchmark_full,
        'folds': folds,
        'oos': oos_perf,
        'benchmark_oos': bh_oos_perf,
    }


if __name__ == '__main__':
    main()
