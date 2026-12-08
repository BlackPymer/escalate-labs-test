"""Pipeline orchestration."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from .fx import FxTable, StaticFxTable, fetch_fx_table
from .models import Anomaly, ParseResult, Reason, Trade
from .parsers import PARSERS
from .pnl import compute_pnl
from .writer import write_outputs


def load_trades(input_dir: Path) -> ParseResult:
    result = ParseResult()
    for filename, parser in PARSERS.items():
        path = input_dir / filename
        if not path.exists():
            raise FileNotFoundError(path)
        parsed = parser(path)
        result.trades.extend(parsed.trades)
        result.anomalies.extend(parsed.anomalies)
    return result


def deduplicate(trades: list[Trade]) -> tuple[list[Trade], list[Anomaly]]:
    """Drop rows matching an earlier trade within one second."""
    kept: list[Trade] = []
    anomalies: list[Anomaly] = []
    seen: dict[tuple, list[Trade]] = {}

    for trade in trades:
        key = (
            trade.broker,
            trade.ticker,
            trade.side,
            trade.quantity,
            trade.price,
        )
        duplicate = any(
            abs((trade.executed_at_utc - prior.executed_at_utc).total_seconds()) <= 1
            for prior in seen.get(key, [])
        )
        if duplicate:
            anomalies.append(
                Anomaly(
                    source_file=trade.source_file,
                    source_row=trade.source_row,
                    reason=Reason.DUPLICATE,
                    raw=trade.raw,
                )
            )
            continue
        kept.append(trade)
        seen.setdefault(key, []).append(trade)

    return kept, anomalies


def apply_fx(trades: list[Trade], table: FxTable) -> list[Trade]:
    priced: list[Trade] = []
    for trade in trades:
        rate, fx_date = table.rate(
            trade.currency,
            trade.executed_at_utc.date(),
        )
        priced.append(replace(trade, fx_rate=rate, fx_date=fx_date))
    return priced


def _load_fx(trades: list[Trade]) -> FxTable:
    currencies = {trade.currency for trade in trades if trade.currency != "USD"}
    if not currencies:
        return StaticFxTable({})
    start = min(trade.executed_at_utc.date() for trade in trades) - timedelta(days=10)
    end = max(trade.executed_at_utc.date() for trade in trades)
    return fetch_fx_table(currencies, start, end)


def run(
    input_dir: Path,
    out_dir: Path,
    *,
    fx_table: FxTable | None = None,
) -> None:
    parsed = load_trades(input_dir)
    trades, duplicate_anomalies = deduplicate(parsed.trades)

    anomalies = list(parsed.anomalies)
    anomalies.extend(duplicate_anomalies)

    if fx_table is None:
        fx_table = _load_fx(trades)
    trades = apply_fx(trades, fx_table)
    trades.sort(key=lambda trade: (trade.executed_at_utc, trade.trade_id))

    pnl, pnl_anomalies = compute_pnl(trades)
    anomalies.extend(pnl_anomalies)

    write_outputs(out_dir, trades, pnl, anomalies)
