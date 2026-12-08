from datetime import date, datetime, timezone
from decimal import Decimal

from ledger.models import Reason, Trade
from ledger.pnl import compute_pnl


def make_trade(
    row: int,
    side: str,
    quantity: str,
    price: str,
    *,
    ticker: str = "AAPL",
    broker: str = "A",
    fee: str = "0",
    fx_rate: str = "1",
    currency: str = "USD",
    day: int = 1,
) -> Trade:
    return Trade(
        broker=broker,
        source_row=row,
        source_file=f"broker_{broker.lower()}.csv",
        executed_at_utc=datetime(2026, 4, day, tzinfo=timezone.utc),
        ticker=ticker,
        side=side,
        quantity=Decimal(quantity),
        price=Decimal(price),
        currency=currency,
        fee=Decimal(fee),
        fx_rate=Decimal(fx_rate),
        fx_date=date(2026, 4, day),
        raw=f"row {row}",
    )


def test_fifo_matches_oldest_lot_first() -> None:
    trades = [
        make_trade(1, "BUY", "10", "100", fee="1", day=1),
        make_trade(2, "BUY", "10", "110", fee="1", day=2),
        make_trade(3, "SELL", "15", "120", fee="2", day=3),
    ]

    rows, anomalies = compute_pnl(trades)

    assert anomalies == []
    assert len(rows) == 1
    row = rows[0]
    assert row.realized_pnl_usd == Decimal("246")
    assert row.fees_usd == Decimal("4")
    assert row.quantity_bought == Decimal("20")
    assert row.quantity_sold == Decimal("15")
    assert row.open_quantity == Decimal("5")
    assert (row.buys, row.sells) == (2, 1)


def test_sell_above_holdings_keeps_row_and_flags_it() -> None:
    trades = [
        make_trade(1, "BUY", "5", "10", day=1),
        make_trade(2, "SELL", "8", "12", day=2),
    ]

    rows, anomalies = compute_pnl(trades)

    assert rows[0].realized_pnl_usd == Decimal("10")
    assert rows[0].quantity_sold == Decimal("8")
    assert rows[0].open_quantity == Decimal("0")
    assert len(anomalies) == 1
    assert anomalies[0].source_row == 2
    assert anomalies[0].reason is Reason.SELL_EXCEEDS_HOLDINGS
    assert anomalies[0].raw == "row 2"


def test_fifo_compares_prices_in_usd() -> None:
    trades = [
        make_trade(1, "BUY", "10", "100", fx_rate="1.1", currency="EUR", day=1),
        make_trade(2, "SELL", "10", "120", fx_rate="1.2", currency="EUR", day=2),
    ]

    rows, _ = compute_pnl(trades)

    assert rows[0].realized_pnl_usd == Decimal("340")
    assert rows[0].open_quantity == Decimal("0")
