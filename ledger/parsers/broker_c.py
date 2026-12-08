"""Broker C: JSON orders with fills."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from ..models import ParseResult
from .common import (
    build_trade,
    normalize_currency,
    normalize_ticker,
    parse_decimal,
    parse_iso_utc,
    parse_side,
    record,
)


def parse(path: Path) -> ParseResult:
    result = ParseResult()
    document = json.loads(path.read_text(encoding="utf-8-sig"))
    source_row = 0

    for order in document.get("orders", []):
        for fill in order.get("fills", []):
            source_row += 1
            raw = json.dumps(fill, ensure_ascii=False, separators=(",", ":"))

            number_error = False
            quantity = price = None
            fee = Decimal("0")

            try:
                quantity = parse_decimal(fill.get("quantity"))
            except ValueError:
                number_error = True
            try:
                price = parse_decimal(fill.get("price"))
            except ValueError:
                number_error = True
            fee_value = fill.get("fee")
            if fee_value is not None and str(fee_value).strip():
                try:
                    fee = parse_decimal(fee_value)
                except ValueError:
                    number_error = True

            executed_at = None
            try:
                executed_at = parse_iso_utc(fill.get("executed_at"))
            except ValueError:
                pass

            record(
                result,
                build_trade(
                    broker="C",
                    source_file=path.name,
                    source_row=source_row,
                    raw=raw,
                    executed_at_utc=executed_at,
                    ticker=normalize_ticker(order.get("symbol")),
                    side=parse_side(order.get("side")),
                    quantity=quantity,
                    price=price,
                    currency=normalize_currency(order.get("currency")),
                    fee=fee,
                    number_error=number_error,
                ),
            )

    return result
