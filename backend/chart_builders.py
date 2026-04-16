from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sqlalchemy.ext.asyncio import AsyncSession

from .db import fetch_price_rows


def _to_frame(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values("date")
    return frame


def _window_dates(finding: dict[str, Any], days: int = 60) -> tuple[str, str]:
    start = datetime.fromisoformat(finding["date_range"]["start"])
    end = datetime.fromisoformat(finding["date_range"]["end"])
    return (
        (start - timedelta(days=days)).date().isoformat(),
        (end + timedelta(days=days)).date().isoformat(),
    )


@dataclass
class BaseChartBuilder:
    async def _single_ticker_frame(self, finding: dict[str, Any], db: AsyncSession) -> pd.DataFrame:
        from_date, to_date = _window_dates(finding)
        ticker = finding["tickers"][0]
        rows = await fetch_price_rows(db, ticker=ticker, from_date=from_date, to_date=to_date)
        return _to_frame(rows)


class GenericChartBuilder(BaseChartBuilder):
    async def build(self, finding: dict[str, Any], db: AsyncSession) -> go.Figure:
        df = await self._single_ticker_frame(finding, db)
        fig = go.Figure()
        if not df.empty:
            fig.add_trace(go.Scatter(x=df["date"], y=df["close"], name=finding["tickers"][0]))
        fig.update_layout(title=f"Generic chart: {finding['type']}")
        return fig


class VolumeSpikeChartBuilder(BaseChartBuilder):
    async def build(self, finding: dict[str, Any], db: AsyncSession) -> go.Figure:
        df = await self._single_ticker_frame(finding, db)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4])
        if not df.empty:
            fig.add_trace(
                go.Candlestick(
                    x=df["date"],
                    open=df["open"],
                    high=df["high"],
                    low=df["low"],
                    close=df["close"],
                    name="Price",
                ),
                row=1,
                col=1,
            )
            start, end = finding["date_range"]["start"], finding["date_range"]["end"]
            colors = ["#ef4444" if start <= d.date().isoformat() <= end else "#9ca3af" for d in df["date"]]
            fig.add_trace(go.Bar(x=df["date"], y=df["volume"], marker_color=colors, name="Volume"), row=2, col=1)
            fig.add_vrect(x0=start, x1=end, fillcolor="red", opacity=0.1)
        return fig


class PriceJumpChartBuilder(BaseChartBuilder):
    async def build(self, finding: dict[str, Any], db: AsyncSession) -> go.Figure:
        df = await self._single_ticker_frame(finding, db)
        fig = go.Figure()
        if not df.empty:
            fig.add_trace(go.Scatter(x=df["date"], y=df["close"], mode="lines", name="Close"))
            jump_date = finding["date_range"]["start"]
            fig.add_vline(x=jump_date, line_color="red")
            jump_pct = finding.get("stats", {}).get("jump_pct", 0)
            fig.add_annotation(x=jump_date, y=float(df["close"].max()), text=f"{jump_pct:+.1%}")
        return fig


class VolRegimeChartBuilder(BaseChartBuilder):
    async def build(self, finding: dict[str, Any], db: AsyncSession) -> go.Figure:
        df = await self._single_ticker_frame(finding, db)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True)
        if not df.empty:
            rolling_vol = df["close"].pct_change().rolling(20).std() * (252**0.5)
            baseline_vol = float(rolling_vol.dropna().mean() or 0)
            fig.add_trace(go.Scatter(x=df["date"], y=df["close"], name="Price"), row=1, col=1)
            fig.add_trace(go.Scatter(x=df["date"], y=rolling_vol, name="20d Vol"), row=2, col=1)
            fig.add_hrect(
                y0=baseline_vol * 0.9,
                y1=baseline_vol * 1.1,
                fillcolor="green",
                opacity=0.1,
                row=2,
                col=1,
            )
        return fig


class CorrelationChartBuilder(BaseChartBuilder):
    async def build(self, finding: dict[str, Any], db: AsyncSession) -> go.Figure:
        tickers = finding["tickers"][:2]
        from_date, to_date = _window_dates(finding)
        rows_a = await fetch_price_rows(db, tickers[0], from_date, to_date)
        rows_b = await fetch_price_rows(db, tickers[1], from_date, to_date)
        a, b = _to_frame(rows_a), _to_frame(rows_b)
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True)
        if not a.empty and not b.empty:
            merged = a[["date", "close"]].merge(
                b[["date", "close"]], on="date", suffixes=("_a", "_b")
            )
            corr = merged["close_a"].pct_change().rolling(20).corr(merged["close_b"].pct_change())
            fig.add_trace(go.Scatter(x=merged["date"], y=corr, name="Rolling Corr"), row=1, col=1)
            baseline = float(corr.dropna().mean() or 0)
            fig.add_hline(y=baseline, line_dash="dash", row=1, col=1)
            norm_a = merged["close_a"] / float(merged["close_a"].iloc[0])
            norm_b = merged["close_b"] / float(merged["close_b"].iloc[0])
            fig.add_trace(go.Scatter(x=merged["date"], y=norm_a, name=tickers[0]), row=2, col=1)
            fig.add_trace(go.Scatter(x=merged["date"], y=norm_b, name=tickers[1]), row=2, col=1)
            fig.add_vrect(
                x0=finding["date_range"]["start"],
                x1=finding["date_range"]["end"],
                fillcolor="orange",
                opacity=0.1,
            )
        return fig


class ChartBuilderFactory:
    _builders = {
        "volume_spike": VolumeSpikeChartBuilder,
        "price_jump": PriceJumpChartBuilder,
        "vol_regime_change": VolRegimeChartBuilder,
        "sudden_correlation": CorrelationChartBuilder,
    }

    @classmethod
    def for_type(cls, anomaly_type: str) -> BaseChartBuilder:
        return cls._builders.get(anomaly_type, GenericChartBuilder)()
