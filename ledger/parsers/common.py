"""Shared parsing and normalization helpers."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

from ..models import BUY, KNOWN_CURRENCIES, SELL, Anomaly, ParseResult, Reason, Trade


def text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def normalize_ticker(value: Any) -> str:
    ticker = text(value).upper()
    if "." in ticker:
        ticker = ticker.split(".", 1)[0]
    return ticker


def normalize_currency(value: Any) -> str:
    return text(value).upper()


def parse_side(value: Any) -> str | None:
    side = text(value).upper()
    if side in {"BUY", "B"}:
        return BUY
    if side in {"SELL", "S"}:
        return SELL
    return None


def parse_decimal(value: Any) -> Decimal:
    raw = text(value)
    if not raw:
        raise ValueError("empty number")
    try:
        number = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"invalid number: {raw!r}") from exc
    if not number.is_finite():
        raise ValueError(f"invalid number: {raw!r}")
    return number


def parse_eu_decimal(value: Any) -> Decimal:
    raw = text(value).replace("\u00a0", "").replace(" ", "")
    if not raw:
        raise ValueError("empty number")
    if "," in raw and "." in raw:
        raw = raw.replace(".", "").replace(",", ".")
    else:
        raw = raw.replace(",", ".")
    try:
        number = Decimal(raw)
    except InvalidOperation as exc:
        raise ValueError(f"invalid number: {value!r}") from exc
    if not number.is_finite():
        raise ValueError(f"invalid number: {value!r}")
    return number


def parse_iso_utc(value: Any) -> datetime:
    raw = text(value)
    if not raw:
        raise ValueError("empty timestamp")
    if raw.endswith(("Z", "z")):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError as exc:
        raise ValueError(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def anomaly(
    source_file: str,
    source_row: int,
    reason: Reason,
    raw: str,
) -> Anomaly:
    return Anomaly(
        source_file=source_file,
        source_row=source_row,
        reason=reason,
        raw=raw,
    )


def build_trade(
    *,
    broker: str,
    source_file: str,
    source_row: int,
    raw: str,
    executed_at_utc: datetime | None,
    ticker: str,
    side: str | None,
    quantity: Decimal | None,
    price: Decimal | None,
    currency: str,
    fee: Decimal | None,
    number_error: bool = False,
) -> Trade | Anomaly:
    def bad(reason: Reason) -> Anomaly:
        return anomaly(source_file, source_row, reason, raw)

    if number_error:
        return bad(Reason.UNPARSEABLE_NUMBER)
    if executed_at_utc is None:
        return bad(Reason.BAD_DATE)
    if not ticker:
        return bad(Reason.MISSING_TICKER)
    if side not in (BUY, SELL):
        return bad(Reason.BAD_SIDE)
    if currency not in KNOWN_CURRENCIES:
        return bad(Reason.UNKNOWN_CURRENCY)
    if quantity is None or price is None:
        return bad(Reason.UNPARSEABLE_NUMBER)
    if quantity <= 0:
        return bad(Reason.NON_POSITIVE_QUANTITY)
    if price <= 0:
        return bad(Reason.NON_POSITIVE_PRICE)

    return Trade(
        broker=broker,
        source_row=source_row,
        source_file=source_file,
        executed_at_utc=executed_at_utc,
        ticker=ticker,
        side=side,
        quantity=quantity,
        price=price,
        currency=currency,
        fee=fee if fee is not None else Decimal("0"),
        raw=raw,
    )


def record(result: ParseResult, item: Trade | Anomaly) -> None:
    if isinstance(item, Anomaly):
        result.anomalies.append(item)
    else:
        result.trades.append(item)
