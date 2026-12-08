import csv
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from ledger.fx import StaticFxTable
from ledger.models import Reason, Trade
from ledger.pipeline import deduplicate, run


def make_trade(
    row: int,
    offset_seconds: float,
    *,
    broker: str = "A",
    fee: str = "0",
) -> Trade:
    return Trade(
        broker=broker,
        source_row=row,
        source_file=f"broker_{broker.lower()}.csv",
        executed_at_utc=datetime(2026, 4, 1, 12, tzinfo=timezone.utc)
        + timedelta(seconds=offset_seconds),
        ticker="AAPL",
        side="BUY",
        quantity=Decimal("10"),
        price=Decimal("100"),
        currency="USD",
        fee=Decimal(fee),
        raw=f"row {row}",
    )


def test_duplicate_is_within_one_second_and_ignores_fee() -> None:
    base = make_trade(1, 0, fee="1")
    trades = [
        base,
        make_trade(2, 1, fee="9"),
        make_trade(3, 2),
        make_trade(4, 0, broker="B"),
    ]

    kept, anomalies = deduplicate(trades)

    assert [trade.source_row for trade in kept] == [1, 3, 4]
    assert len(anomalies) == 1
    assert anomalies[0].source_row == 2
    assert anomalies[0].reason is Reason.DUPLICATE


def test_run_writes_three_files(tmp_path) -> None:
    input_dir = tmp_path / "in"
    output_dir = tmp_path / "out"
    input_dir.mkdir()
    (input_dir / "broker_a.csv").write_text(
        "Date,Symbol,Side,Quantity,Price,Commission\n"
        "04/01/2026,AAPL,BUY,10,100,1.00\n",
        encoding="utf-8",
    )
    (input_dir / "broker_b.csv").write_text(
        "Trade Date;Instrument;Direction;Quantity;Price;Currency;Fee\n"
        "02.04.2026;AAPL.US;Sell;5;120;EUR;2,00\n",
        encoding="utf-8",
    )
    (input_dir / "broker_c.json").write_text(
        """{"orders": [{"symbol": "MSFT", "side": "B", "currency": "USD",
        "fills": [{"executed_at": "2026-04-03T10:00:00Z",
        "quantity": "2", "price": 50, "fee": 0.5}]}]}""",
        encoding="utf-8",
    )
    table = StaticFxTable({("EUR", date(2026, 4, 2)): Decimal("1.1")})

    run(input_dir, output_dir, fx_table=table)

    with (output_dir / "ledger.csv").open(encoding="utf-8", newline="") as handle:
        ledger = list(csv.DictReader(handle))
    assert [row["trade_id"] for row in ledger] == ["A-2", "B-2", "C-1"]
    assert ledger[1]["price_usd"] == "132.0000"
    assert ledger[1]["fee_usd"] == "2.2000"
    assert ledger[1]["fx_rate"] == "1.100000"
    assert ledger[1]["fx_date"] == "2026-04-02"

    with (output_dir / "pnl.csv").open(encoding="utf-8", newline="") as handle:
        pnl = list(csv.DictReader(handle))
    assert [row["ticker"] for row in pnl] == ["AAPL", "MSFT"]
    assert pnl[0]["realized_pnl_usd"] == "156.80"
    assert pnl[0]["fees_usd"] == "3.20"
    assert pnl[0]["open_quantity"] == "5"
    assert pnl[1]["realized_pnl_usd"] == "-0.50"

    with (output_dir / "anomalies.csv").open(encoding="utf-8", newline="") as handle:
        anomalies = list(csv.DictReader(handle))
    assert anomalies == []
