"""CSV output and required formatting."""

from __future__ import annotations

import csv
from datetime import timezone
from decimal import ROUND_HALF_UP, Decimal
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

RATE_QUANTUM = Decimal("0.000001")
USD_QUANTUM = Decimal("0.0001")
PNL_QUANTUM = Decimal("0.01")


def _plain(value: Decimal) -> str:
    return format(value, "f")


def _rounded(value: Decimal, quantum: Decimal) -> str:
    return format(value.quantize(quantum, rounding=ROUND_HALF_UP), "f")


def _timestamp(value) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(path: Path, columns: list[str], rows: list[list[object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def _ledger_row(trade: Trade) -> list[object]:
    if trade.fx_rate is None or trade.fx_date is None:
        raise ValueError(f"missing FX data for {trade.trade_id}")
    return [
        trade.trade_id,
        trade.broker,
        _timestamp(trade.executed_at_utc),
        trade.ticker,
        trade.side,
        _plain(trade.quantity),
        _plain(trade.price),
        trade.currency,
        _plain(trade.fee),
        _rounded(trade.price * trade.fx_rate, USD_QUANTUM),
        _rounded(trade.fee * trade.fx_rate, USD_QUANTUM),
        _rounded(trade.fx_rate, RATE_QUANTUM),
        trade.fx_date.isoformat(),
        trade.source_file,
        trade.source_row,
    ]


def _pnl_row(row: TickerPnl) -> list[object]:
    return [
        row.ticker,
        row.buys,
        row.sells,
        _plain(row.quantity_bought),
        _plain(row.quantity_sold),
        _rounded(row.realized_pnl_usd, PNL_QUANTUM),
        _rounded(row.fees_usd, PNL_QUANTUM),
        _plain(row.open_quantity),
    ]


def _anomaly_row(item: Anomaly) -> list[object]:
    return [item.source_file, item.source_row, item.reason.value, item.raw]


def write_outputs(
    out_dir: Path,
    trades: list[Trade],
    pnl: list[TickerPnl],
    anomalies: list[Anomaly],
) -> None:
    """Write ledger.csv, pnl.csv and anomalies.csv."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(
        out_dir / "ledger.csv",
        LEDGER_COLUMNS,
        [_ledger_row(trade) for trade in trades],
    )
    _write(
        out_dir / "pnl.csv",
        PNL_COLUMNS,
        [_pnl_row(row) for row in pnl],
    )
    ordered_anomalies = sorted(
        anomalies,
        key=lambda item: (item.source_file, item.source_row, item.reason.value),
    )
    _write(
        out_dir / "anomalies.csv",
        ANOMALY_COLUMNS,
        [_anomaly_row(item) for item in ordered_anomalies],
    )
