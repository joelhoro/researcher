import pandas as pd
import numpy as np
from anthropic import Anthropic

client = Anthropic()

# ── 1. Feature extraction ─────────────────────────────────────────────────────

def compute_features(ticker: str, prices: pd.Series) -> dict:
    """
    Compress a raw price series into a compact feature dict.
    This is the key step — Python does the heavy lifting, not the LLM.
    """
    returns = prices.pct_change().dropna()

    # Trend
    x = np.arange(len(prices))
    slope, _ = np.polyfit(x, prices, 1)

    # Rolling stats (last 20 days vs full period)
    recent = returns.tail(20)

    # Autocorrelation at lag 1 (mean reversion vs momentum signal)
    autocorr = returns.autocorr(lag=1)

    # Max drawdown
    cumulative = (1 + returns).cumprod()
    rolling_max = cumulative.cummax()
    drawdown = (cumulative - rolling_max) / rolling_max
    max_drawdown = drawdown.min()

    # Volatility regime: is recent vol elevated vs historical?
    hist_vol = returns.std()
    recent_vol = recent.std()
    vol_ratio = recent_vol / hist_vol if hist_vol > 0 else 1.0

    return {
        "ticker": ticker,
        "mean_return_pct": round(returns.mean() * 100, 4),
        "annualized_vol_pct": round(returns.std() * np.sqrt(252) * 100, 2),
        "sharpe": round(returns.mean() / returns.std() * np.sqrt(252), 3) if returns.std() > 0 else 0,
        "skewness": round(returns.skew(), 3),
        "kurtosis": round(returns.kurt(), 3),       # fat tails if >> 3
        "max_drawdown_pct": round(max_drawdown * 100, 2),
        "trend_slope": round(float(slope), 4),       # positive = uptrend
        "autocorr_lag1": round(autocorr, 3),         # negative = mean-reverting
        "recent_vol_ratio": round(vol_ratio, 3),     # >1.5 = vol spike recently
        "recent_mean_return_pct": round(recent.mean() * 100, 4),
        "recent_sharpe": round(recent.mean() / recent.std() * np.sqrt(252), 3) if recent.std() > 0 else 0,
    }


# ── 2. Simulate 1000 stocks ───────────────────────────────────────────────────

def generate_mock_stocks(n: int = 1000, days: int = 252) -> dict[str, pd.Series]:
    """Generate synthetic price series. Replace with real data in production."""
    np.random.seed(42)
    stocks = {}
    for i in range(n):
        ticker = f"STK{i:04d}"

        # Inject anomalies into ~5% of stocks
        if i % 20 == 0:
            # Sudden vol spike in last 20 days
            returns = np.random.normal(0.0002, 0.01, days)
            returns[-20:] = np.random.normal(-0.005, 0.05, 20)  # crash + high vol
        elif i % 23 == 0:
            # Strong negative trend
            returns = np.random.normal(-0.003, 0.015, days)
        else:
            returns = np.random.normal(0.0003, 0.012, days)

        prices = pd.Series(100 * (1 + returns).cumprod())
        stocks[ticker] = prices

    return stocks


# ── 3. Build feature table ────────────────────────────────────────────────────

def build_feature_table(stocks: dict[str, pd.Series]) -> pd.DataFrame:
    features = [compute_features(ticker, prices) for ticker, prices in stocks.items()]
    return pd.DataFrame(features).set_index("ticker")


# ── 4. Heuristic pre-filter (pure Python, no LLM) ────────────────────────────

def prefilter(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cheap first pass. Narrows 1000 stocks to a small suspicious set.
    The LLM wrote criteria like these in the agentic version;
    here they're hardcoded for illustration.
    """
    flagged = df[
        (df["sharpe"] < -0.5) |
        (df["max_drawdown_pct"] < -25) |
        (df["recent_vol_ratio"] > 2.0) |
        (df["skewness"] < -1.5)
    ].copy()
    return flagged


# ── 5. LLM diagnosis on the shortlist ────────────────────────────────────────

def diagnose_with_llm(flagged: pd.DataFrame) -> str:
    """
    LLM only sees the compact feature table of flagged stocks.
    No raw price data ever enters the context.
    """
    # Format as a readable CSV-like string
    table = flagged.to_string()

    prompt = f"""You are a quantitative analyst. Below is a feature table for {len(flagged)} stocks 
that were flagged by a heuristic screen across a 1000-stock universe.

Each row is one stock. Columns are computed statistics over a 252-day period:
- mean_return_pct: average daily return
- annualized_vol_pct: annualized volatility
- sharpe: annualized Sharpe ratio
- skewness: return distribution skew (negative = left tail)
- kurtosis: fat tails indicator
- max_drawdown_pct: worst peak-to-trough drawdown
- trend_slope: linear price trend (negative = declining)
- autocorr_lag1: lag-1 autocorrelation (negative = mean-reverting)
- recent_vol_ratio: recent 20d vol / full-period vol (>1.5 = vol regime change)
- recent_mean_return_pct: average return over last 20 days
- recent_sharpe: Sharpe over last 20 days

FLAGGED STOCKS:
{table}

Tasks:
1. Identify clusters of similar pathology (e.g. "vol spike group", "trend breakdown group")
2. Rank the top 5 most concerning stocks and explain why
3. Suggest what raw data you would want to see next for the top 5 only
"""

    response = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1500,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.content[0].text


# ── 6. Main ───────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Generating 1000 stocks...")
    stocks = generate_mock_stocks(1000)

    print("Computing features (pure Python)...")
    features = build_feature_table(stocks)
    print(f"Feature table shape: {features.shape}")

    print("Pre-filtering...")
    flagged = prefilter(features)
    print(f"Flagged {len(flagged)} stocks out of 1000")

    print(f"\nFlagged stocks feature table:\n{flagged.to_string()}\n")

    print("Sending shortlist to LLM for diagnosis...")
    diagnosis = diagnose_with_llm(flagged)

    print("\n── LLM DIAGNOSIS ──────────────────────────────────────────")
    print(diagnosis)
