"""FIFO profit and loss per ticker."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from decimal import Decimal

from .models import BUY, SELL, Anomaly, Reason, TickerPnl, Trade


@dataclass
class _Lot:
    quantity: Decimal
    price_usd: Decimal


def _price_usd(trade: Trade) -> Decimal:
    if trade.fx_rate is None:
        raise ValueError(f"missing fx_rate for {trade.trade_id}")
    return trade.price * trade.fx_rate


def _fee_usd(trade: Trade) -> Decimal:
    if trade.fx_rate is None:
        raise ValueError(f"missing fx_rate for {trade.trade_id}")
    return trade.fee * trade.fx_rate


def compute_pnl(trades: list[Trade]) -> tuple[list[TickerPnl], list[Anomaly]]:
    """Aggregate ledger trades per ticker and match sells against buys."""
    grouped: dict[str, list[Trade]] = {}
    for trade in trades:
        grouped.setdefault(trade.ticker, []).append(trade)

    rows: list[TickerPnl] = []
    anomalies: list[Anomaly] = []

    for ticker in sorted(grouped):
        lots: deque[_Lot] = deque()
        buys = sells = 0
        quantity_bought = quantity_sold = matched_total = Decimal("0")
        pnl = fees = Decimal("0")

        for trade in grouped[ticker]:
            price_usd = _price_usd(trade)
            fees += _fee_usd(trade)

            if trade.side == BUY:
                buys += 1
                quantity_bought += trade.quantity
                lots.append(_Lot(trade.quantity, price_usd))
                continue

            if trade.side != SELL:
                raise ValueError(f"unexpected side {trade.side!r} in ledger")

            sells += 1
            quantity_sold += trade.quantity
            remaining = trade.quantity

            while remaining > 0 and lots:
                lot = lots[0]
                matched = min(remaining, lot.quantity)
                pnl += matched * (price_usd - lot.price_usd)
                matched_total += matched
                lot.quantity -= matched
                remaining -= matched
                if lot.quantity == 0:
                    lots.popleft()

            if remaining > 0:
                anomalies.append(
                    Anomaly(
                        source_file=trade.source_file,
                        source_row=trade.source_row,
                        reason=Reason.SELL_EXCEEDS_HOLDINGS,
                        raw=trade.raw,
                    )
                )

        rows.append(
            TickerPnl(
                ticker=ticker,
                buys=buys,
                sells=sells,
                quantity_bought=quantity_bought,
                quantity_sold=quantity_sold,
                realized_pnl_usd=pnl - fees,
                fees_usd=fees,
                open_quantity=quantity_bought - matched_total,
            )
        )

    return rows, anomalies
