"""CSV output and required formatting."""

from __future__ import annotations

from pathlib import Path

from .models import Anomaly, TickerPnl, Trade

LEDGER_COLUMNS = [
    "trade_id",
    "broker",
    "executed_at_utc",
    "ticker",
    "side",
    "quantity",
    "price",
    "currency",
    "fee",
    "price_usd",
    "fee_usd",
    "fx_rate",
    "fx_date",
    "source_file",
    "source_row",
]

PNL_COLUMNS = [
    "ticker",
    "buys",
    "sells",
    "quantity_bought",
    "quantity_sold",
    "realized_pnl_usd",
    "fees_usd",
    "open_quantity",
]

ANOMALY_COLUMNS = ["source_file", "source_row", "reason", "raw"]


def write_outputs(
    out_dir: Path,
    trades: list[Trade],
    pnl: list[TickerPnl],
    anomalies: list[Anomaly],
) -> None:
    """Write ledger.csv, pnl.csv and anomalies.csv."""
    raise NotImplementedError("CSV writer is not implemented yet")
