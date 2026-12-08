"""Core dataclasses shared by every pipeline stage."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

BUY = "BUY"
SELL = "SELL"
KNOWN_CURRENCIES = frozenset({"USD", "EUR", "PLN", "CHF", "GBP"})


class Reason(str, Enum):
    DUPLICATE = "duplicate"
    BAD_DATE = "bad_date"
    MISSING_TICKER = "missing_ticker"
    NON_POSITIVE_QUANTITY = "non_positive_quantity"
    NON_POSITIVE_PRICE = "non_positive_price"
    UNKNOWN_CURRENCY = "unknown_currency"
    BAD_SIDE = "bad_side"
    UNPARSEABLE_NUMBER = "unparseable_number"
    SELL_EXCEEDS_HOLDINGS = "sell_exceeds_holdings"


@dataclass(frozen=True)
class Trade:
    broker: str
    source_row: int
    source_file: str
    executed_at_utc: datetime
    ticker: str
    side: str
    quantity: Decimal
    price: Decimal
    currency: str
    fee: Decimal = Decimal("0")
    fx_rate: Decimal | None = None
    fx_date: date | None = None
    raw: str = ""

    @property
    def trade_id(self) -> str:
        return f"{self.broker}-{self.source_row}"


@dataclass(frozen=True)
class Anomaly:
    source_file: str
    source_row: int
    reason: Reason
    raw: str


@dataclass(frozen=True)
class TickerPnl:
    ticker: str
    buys: int
    sells: int
    quantity_bought: Decimal
    quantity_sold: Decimal
    realized_pnl_usd: Decimal
    fees_usd: Decimal
    open_quantity: Decimal


@dataclass
class ParseResult:
    trades: list[Trade] = field(default_factory=list)
    anomalies: list[Anomaly] = field(default_factory=list)
