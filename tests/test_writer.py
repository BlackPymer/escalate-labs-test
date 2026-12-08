import csv
from datetime import date, datetime, timezone
from decimal import Decimal

from ledger.models import Trade
from ledger.writer import write_outputs


def test_writer_rounds_only_at_output(tmp_path) -> None:
    trade = Trade(
        broker="B",
        source_row=7,
        source_file="broker_b.csv",
        executed_at_utc=datetime(2026, 4, 2, 3, 4, 5, tzinfo=timezone.utc),
        ticker="SAP",
        side="BUY",
        quantity=Decimal("3"),
        price=Decimal("100"),
        currency="EUR",
        fee=Decimal("2"),
        fx_rate=Decimal("1.23456789"),
        fx_date=date(2026, 4, 2),
        raw="raw row",
    )

    write_outputs(tmp_path, [trade], [], [])

    with (tmp_path / "ledger.csv").open(encoding="utf-8", newline="") as handle:
        row = next(csv.DictReader(handle))

    assert row["executed_at_utc"] == "2026-04-02T03:04:05Z"
    assert row["price_usd"] == "123.4568"
    assert row["fee_usd"] == "2.4691"
    assert row["fx_rate"] == "1.234568"
    assert row["fx_date"] == "2026-04-02"
