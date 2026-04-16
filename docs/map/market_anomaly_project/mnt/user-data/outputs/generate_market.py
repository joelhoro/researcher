"""
Market simulation with injected anomalies.
Writes to SQLite (swap connection string for Postgres in production).

Tables:
  prices   — daily OHLCV per stock
  stocks   — stock metadata
  anomalies — ground truth anomaly log (for eval later)
"""

import numpy as np
import pandas as pd
from scipy.stats import norm
from sqlalchemy import create_engine, text
from datetime import date, timedelta
import json

# ── Config ────────────────────────────────────────────────────────────────────

N_STOCKS       = 100
N_DAYS         = 504          # ~2 trading years
START_DATE     = date(2022, 1, 3)
ANNUAL_VOL     = 0.20         # baseline annualized vol
DAILY_VOL      = ANNUAL_VOL / np.sqrt(252)
ANNUAL_DRIFT   = 0.05
DAILY_DRIFT    = ANNUAL_DRIFT / 252
BASE_VOLUME    = 1_000_000    # avg daily shares
DB_PATH        = "market.db"

rng = np.random.default_rng(42)

# ── Sector / correlation structure ───────────────────────────────────────────

SECTORS = ["Tech", "Finance", "Energy", "Healthcare", "Consumer"]

def make_sector_assignments(n: int) -> list[str]:
    return [SECTORS[i % len(SECTORS)] for i in range(n)]

def make_correlation_matrix(sectors: list[str]) -> np.ndarray:
    """
    Within-sector correlation ~0.4, cross-sector ~0.1.
    Cholesky decomposition used later for correlated returns.
    """
    n = len(sectors)
    C = np.full((n, n), 0.1)
    for i in range(n):
        for j in range(n):
            if sectors[i] == sectors[j]:
                C[i, j] = 0.4
    np.fill_diagonal(C, 1.0)
    # Nearest positive definite fix
    eigvals, eigvecs = np.linalg.eigh(C)
    eigvals = np.maximum(eigvals, 1e-8)
    C = eigvecs @ np.diag(eigvals) @ eigvecs.T
    return C

# ── Base price simulation (correlated GBM) ───────────────────────────────────

def simulate_base_returns(n_stocks: int, n_days: int, C: np.ndarray) -> np.ndarray:
    """
    Returns shape (n_days, n_stocks).
    Correlated via Cholesky decomposition of C.
    """
    L = np.linalg.cholesky(C)
    z = rng.standard_normal((n_days, n_stocks))
    correlated_z = z @ L.T
    returns = DAILY_DRIFT + DAILY_VOL * correlated_z
    return returns

def simulate_base_volume(n_stocks: int, n_days: int) -> np.ndarray:
    """Log-normal volume with day-of-week effect."""
    base = rng.lognormal(mean=np.log(BASE_VOLUME), sigma=0.3, size=(n_days, n_stocks))
    # Monday/Friday slightly lower volume (rows 0,4,5,9... mod 5)
    dow = np.array([0.85 if d % 5 in (0, 4) else 1.0 for d in range(n_days)])
    return base * dow[:, None]

# ── Anomaly injectors ─────────────────────────────────────────────────────────

anomaly_log = []  # ground truth

def log_anomaly(anomaly_type: str, stocks: list[int], start_day: int,
                end_day: int, params: dict):
    anomaly_log.append({
        "type": anomaly_type,
        "stock_indices": stocks,
        "start_day": start_day,
        "end_day": end_day,
        "params": params,
    })

# 1. Volume spike — single stock, single day or short burst
def inject_volume_spike(volume: np.ndarray, returns: np.ndarray,
                        stock_idx: int, day: int, multiplier: float = 8.0):
    duration = rng.integers(1, 4)
    end = min(day + duration, volume.shape[0])
    volume[day:end, stock_idx] *= multiplier
    log_anomaly("volume_spike", [stock_idx], day, end,
                {"multiplier": multiplier})

# 2. Price jump — stock teleports to new level
def inject_price_jump(returns: np.ndarray, stock_idx: int, day: int,
                      jump_pct: float):
    returns[day, stock_idx] += jump_pct
    log_anomaly("price_jump", [stock_idx], day, day,
                {"jump_pct": round(jump_pct, 4)})

# 3. Volatility regime change — vol multiplies for a period
def inject_vol_regime(returns: np.ndarray, stock_idx: int, day: int,
                      duration: int = 30, vol_multiplier: float = 3.0):
    end = min(day + duration, returns.shape[0])
    extra_noise = rng.standard_normal(end - day) * DAILY_VOL * (vol_multiplier - 1)
    returns[day:end, stock_idx] += extra_noise
    log_anomaly("vol_regime_change", [stock_idx], day, end,
                {"vol_multiplier": vol_multiplier, "duration": duration})

# 4. Momentum injection — sustained drift for N days
def inject_momentum(returns: np.ndarray, stock_idx: int, day: int,
                    duration: int = 20, daily_extra_drift: float = 0.005):
    end = min(day + duration, returns.shape[0])
    returns[day:end, stock_idx] += daily_extra_drift
    log_anomaly("momentum_injection", [stock_idx], day, end,
                {"daily_extra_drift": daily_extra_drift, "duration": duration})

# 5. Sudden correlation — two normally uncorrelated stocks start moving together
def inject_sudden_correlation(returns: np.ndarray, stock_a: int, stock_b: int,
                               day: int, duration: int = 40, strength: float = 0.8):
    """
    Stock B's returns become a blend of its own returns and stock A's.
    Only works well if stocks are from different sectors (low base correlation).
    """
    end = min(day + duration, returns.shape[0])
    original_b = returns[day:end, stock_b].copy()
    returns[day:end, stock_b] = (
        strength * returns[day:end, stock_a] +
        (1 - strength) * original_b
    )
    log_anomaly("sudden_correlation", [stock_a, stock_b], day, end,
                {"strength": strength, "duration": duration})

# 6. Contagion — stock A crashes, stock B follows with a lag
def inject_contagion(returns: np.ndarray, stock_a: int, stock_b: int,
                     day: int, lag: int = 3, decay: float = 0.5):
    crash_magnitude = -0.08  # 8% crash on stock A
    returns[day, stock_a] += crash_magnitude
    end = min(day + lag + 5, returns.shape[0])
    for t in range(lag, lag + 5):
        if day + t < returns.shape[0]:
            returns[day + t, stock_b] += crash_magnitude * (decay ** (t - lag))
    log_anomaly("contagion", [stock_a, stock_b], day, end,
                {"crash_magnitude": crash_magnitude, "lag": lag})

# 7. Sector rotation — whole sector shifts drift simultaneously
def inject_sector_rotation(returns: np.ndarray, sector_indices: list[int],
                            day: int, duration: int = 15,
                            drift_shift: float = 0.008):
    end = min(day + duration, returns.shape[0])
    for idx in sector_indices:
        returns[day:end, idx] += drift_shift
    log_anomaly("sector_rotation", sector_indices, day, end,
                {"drift_shift": drift_shift, "duration": duration})

# 8. Microstructure noise — autocorrelation suddenly appears (HFT signal)
def inject_microstructure(returns: np.ndarray, stock_idx: int, day: int,
                           duration: int = 10, autocorr_strength: float = 0.6):
    end = min(day + duration, returns.shape[0])
    for t in range(day + 1, end):
        returns[t, stock_idx] += autocorr_strength * returns[t - 1, stock_idx]
    log_anomaly("microstructure_noise", [stock_idx], day, end,
                {"autocorr_strength": autocorr_strength})

# ── Wire everything together ──────────────────────────────────────────────────

def build_dataset():
    sectors = make_sector_assignments(N_STOCKS)
    C = make_correlation_matrix(sectors)

    print("Simulating base returns...")
    returns = simulate_base_returns(N_STOCKS, N_DAYS, C)
    volume  = simulate_base_volume(N_STOCKS, N_DAYS)

    # Group stocks by sector for sector-level anomalies
    sector_map = {}
    for i, s in enumerate(sectors):
        sector_map.setdefault(s, []).append(i)

    print("Injecting anomalies...")

    # Volume spikes — 8 stocks
    for stock_idx in rng.choice(N_STOCKS, 8, replace=False):
        day = int(rng.integers(50, N_DAYS - 10))
        inject_volume_spike(volume, returns, int(stock_idx), day,
                            multiplier=float(rng.uniform(6, 12)))

    # Price jumps — 6 stocks (mix of up and down)
    for stock_idx in rng.choice(N_STOCKS, 6, replace=False):
        day = int(rng.integers(50, N_DAYS - 10))
        jump = float(rng.choice([-1, 1])) * float(rng.uniform(0.06, 0.15))
        inject_price_jump(returns, int(stock_idx), day, jump)

    # Vol regime changes — 5 stocks
    for stock_idx in rng.choice(N_STOCKS, 5, replace=False):
        day = int(rng.integers(50, N_DAYS - 60))
        inject_vol_regime(returns, int(stock_idx), day,
                          duration=int(rng.integers(20, 45)))

    # Momentum injections — 4 stocks
    for stock_idx in rng.choice(N_STOCKS, 4, replace=False):
        day = int(rng.integers(50, N_DAYS - 30))
        inject_momentum(returns, int(stock_idx), day,
                        duration=int(rng.integers(15, 30)),
                        daily_extra_drift=float(rng.uniform(0.003, 0.008)))

    # Sudden correlations — 3 cross-sector pairs
    tech   = sector_map["Tech"]
    energy = sector_map["Energy"]
    for _ in range(3):
        a = int(rng.choice(tech))
        b = int(rng.choice(energy))
        day = int(rng.integers(100, N_DAYS - 50))
        inject_sudden_correlation(returns, a, b, day,
                                  duration=int(rng.integers(30, 50)))

    # Contagion — 2 events
    for _ in range(2):
        a, b = rng.choice(N_STOCKS, 2, replace=False)
        day = int(rng.integers(100, N_DAYS - 20))
        inject_contagion(returns, int(a), int(b), day)

    # Sector rotation — 1 event (Finance sector)
    day = int(rng.integers(150, N_DAYS - 20))
    inject_sector_rotation(returns, sector_map["Finance"], day)

    # Microstructure noise — 3 stocks
    for stock_idx in rng.choice(N_STOCKS, 3, replace=False):
        day = int(rng.integers(50, N_DAYS - 15))
        inject_microstructure(returns, int(stock_idx), day)

    print("Building OHLCV from returns...")

    # Convert returns → prices → OHLCV
    trading_dates = pd.bdate_range(START_DATE, periods=N_DAYS)
    tickers = [f"STK{i:03d}" for i in range(N_STOCKS)]

    rows = []
    for s_idx, ticker in enumerate(tickers):
        price = 100.0
        for d_idx in range(N_DAYS):
            r = returns[d_idx, s_idx]
            open_  = price
            close  = price * (1 + r)
            high   = max(open_, close) * (1 + abs(rng.normal(0, 0.003)))
            low    = min(open_, close) * (1 - abs(rng.normal(0, 0.003)))
            vol    = max(int(volume[d_idx, s_idx]), 0)
            rows.append({
                "ticker":  ticker,
                "date":    trading_dates[d_idx].date(),
                "open":    round(open_, 4),
                "high":    round(high, 4),
                "low":     round(low, 4),
                "close":   round(close, 4),
                "volume":  vol,
                "sector":  sectors[s_idx],
            })
            price = close

    prices_df = pd.DataFrame(rows)

    stocks_df = pd.DataFrame({
        "ticker": tickers,
        "sector": sectors,
        "initial_price": 100.0,
    })

    anomalies_df = pd.DataFrame([{
        "type":          a["type"],
        "stock_indices": json.dumps(a["stock_indices"]),
        "tickers":       json.dumps([tickers[i] for i in a["stock_indices"]]),
        "start_day":     a["start_day"],
        "end_day":       a["end_day"],
        "start_date":    str(trading_dates[a["start_day"]].date()),
        "end_date":      str(trading_dates[min(a["end_day"], N_DAYS-1)].date()),
        "params":        json.dumps(a["params"]),
    } for a in anomaly_log])

    return prices_df, stocks_df, anomalies_df

# ── Write to DB ───────────────────────────────────────────────────────────────

def write_to_db(prices_df, stocks_df, anomalies_df, db_path: str):
    engine = create_engine(f"sqlite:///{db_path}")

    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS prices"))
        conn.execute(text("DROP TABLE IF EXISTS stocks"))
        conn.execute(text("DROP TABLE IF EXISTS anomalies"))

    prices_df.to_sql("prices",    engine, index=False, if_exists="replace")
    stocks_df.to_sql("stocks",    engine, index=False, if_exists="replace")
    anomalies_df.to_sql("anomalies", engine, index=False, if_exists="replace")

    with engine.begin() as conn:
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_prices_ticker ON prices(ticker)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_prices_date   ON prices(date)"))
        conn.execute(text("CREATE INDEX IF NOT EXISTS idx_prices_sector ON prices(sector)"))

    print(f"\nWrote to {db_path}")
    print(f"  prices:    {len(prices_df):,} rows  ({N_STOCKS} stocks × {N_DAYS} days)")
    print(f"  stocks:    {len(stocks_df)} rows")
    print(f"  anomalies: {len(anomalies_df)} rows (ground truth)")

# ── Summary ───────────────────────────────────────────────────────────────────

def print_summary(anomalies_df):
    print("\n── Injected anomalies (ground truth) ──────────────────────────")
    summary = anomalies_df.groupby("type").size().reset_index(name="count")
    print(summary.to_string(index=False))
    print("\nFull log:")
    for _, row in anomalies_df.iterrows():
        print(f"  [{row['type']:25s}] tickers={row['tickers']:30s} "
              f"days={row['start_day']}→{row['end_day']}  params={row['params']}")

# ── Main ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    prices_df, stocks_df, anomalies_df = build_dataset()
    write_to_db(prices_df, stocks_df, anomalies_df, DB_PATH)
    print_summary(anomalies_df)
    print(f"\nDone. Load with: pd.read_sql('SELECT * FROM prices', engine)")
