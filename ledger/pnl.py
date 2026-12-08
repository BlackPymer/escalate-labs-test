"""FIFO profit and loss per ticker."""

from __future__ import annotations

from .models import Anomaly, TickerPnl, Trade


def compute_pnl(trades: list[Trade]) -> tuple[list[TickerPnl], list[Anomaly]]:
    """Aggregate ledger trades per ticker and match sells against buys."""
    raise NotImplementedError("FIFO engine is not implemented yet")
