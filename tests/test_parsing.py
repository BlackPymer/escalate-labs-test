from datetime import datetime, timezone
from decimal import Decimal

from ledger.models import Reason
from ledger.parsers import broker_a, broker_b, broker_c


def test_broker_a_counts_physical_lines_including_blanks(tmp_path) -> None:
    path = tmp_path / "broker_a.csv"
    path.write_text(
        "\ufeffDate,Symbol,Side,Quantity,Price,Commission\n"
        "04/01/2026,AAPL,BUY,80,231.29,1.00\n"
        "\n"
        "13/45/2026,NVDA,BUY,12,148.24,1.00\n"
        "05/12/2026,AAPL,BUY,0,249.38,1.00\n",
        encoding="utf-8",
    )

    result = broker_a.parse(path)

    assert len(result.trades) == 1
    trade = result.trades[0]
    assert trade.source_row == 2
    assert trade.ticker == "AAPL"
    assert trade.executed_at_utc == datetime(2026, 4, 1, tzinfo=timezone.utc)
    assert trade.fee == Decimal("1.00")
    assert [(item.source_row, item.reason) for item in result.anomalies] == [
        (4, Reason.BAD_DATE),
        (5, Reason.NON_POSITIVE_QUANTITY),
    ]


def test_broker_b_handles_decimal_comma_and_suffix(tmp_path) -> None:
    path = tmp_path / "broker_b.csv"
    path.write_text(
        "Trade Date;Instrument;Direction;Quantity;Price;Currency;Fee\n"
        "07.04.2026;ASML.NL;Sell;10;1 174,23;EUR;10,57\n"
        "14.04.2026; sap.de ;Sell;23;239,50;EUR;4,96\n"
        "11.05.2026;SAP.DE;Buy;7;277,83;XYZ;2,50\n"
        "12.05.2026;;Sell;10;279,58;EUR;2,50\n"
        "16.04.2026;ASML.NL;Buy;3;-5;EUR;2,50\n",
        encoding="utf-8",
    )

    result = broker_b.parse(path)

    assert [(trade.ticker, trade.side) for trade in result.trades] == [
        ("ASML", "SELL"),
        ("SAP", "SELL"),
    ]
    assert result.trades[0].price == Decimal("1174.23")
    assert result.trades[0].fee == Decimal("10.57")
    assert [(item.source_row, item.reason) for item in result.anomalies] == [
        (4, Reason.UNKNOWN_CURRENCY),
        (5, Reason.MISSING_TICKER),
        (6, Reason.NON_POSITIVE_PRICE),
    ]


def test_broker_c_uses_fill_number_as_source_row(tmp_path) -> None:
    path = tmp_path / "broker_c.json"
    path.write_text(
        """{
  "orders": [
    {
      "symbol": "MSFT",
      "side": "BUY",
      "currency": "USD",
      "fills": [
        {"executed_at": "2026-04-02T11:16:04Z", "quantity": "34", "price": 411.57, "fee": 5.6},
        {"executed_at": "2026-04-02T11:16:10Z", "quantity": "1O", "price": 413.94, "fee": 1.32}
      ]
    },
    {
      "symbol": "AZN",
      "side": "B",
      "currency": "GBP",
      "fills": [
        {"executed_at": "2026-04-13T12:49:02+02:00", "quantity": "10", "price": 104.98, "fee": 0.42}
      ]
    },
    {
      "symbol": "AZN",
      "side": "hold",
      "currency": "GBP",
      "fills": [
        {"executed_at": "2026-04-24T08:59:33Z", "quantity": "18", "price": 100.12, "fee": 0.72}
      ]
    }
  ]
}
""",
        encoding="utf-8",
    )

    result = broker_c.parse(path)

    assert [trade.source_row for trade in result.trades] == [1, 3]
    assert result.trades[1].side == "BUY"
    assert result.trades[1].executed_at_utc == datetime(2026, 4, 13, 10, 49, 2, tzinfo=timezone.utc)
    assert [(item.source_row, item.reason) for item in result.anomalies] == [
        (2, Reason.UNPARSEABLE_NUMBER),
        (4, Reason.BAD_SIDE),
    ]
    assert '"1O"' in result.anomalies[0].raw
