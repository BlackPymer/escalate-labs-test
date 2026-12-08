from datetime import datetime
from decimal import Decimal

from ledger.models import Reason, Trade


def test_trade_id_uses_broker_and_source_row() -> None:
    trade = Trade(
        broker="B",
        source_row=12,
        source_file="broker_b.csv",
        executed_at_utc=datetime(2026, 4, 1),
        ticker="SAP",
        side="BUY",
        quantity=Decimal("5"),
        price=Decimal("100"),
        currency="EUR",
    )
    assert trade.trade_id == "B-12"


def test_reason_values_are_stable() -> None:
    assert {reason.value for reason in Reason} == {
        "duplicate",
        "bad_date",
        "missing_ticker",
        "non_positive_quantity",
        "non_positive_price",
        "unknown_currency",
        "bad_side",
        "unparseable_number",
        "sell_exceeds_holdings",
    }
