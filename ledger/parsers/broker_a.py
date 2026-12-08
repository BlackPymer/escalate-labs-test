"""Broker A: US-style CSV."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from ..models import ParseResult
from .common import (
    build_trade,
    normalize_ticker,
    parse_decimal,
    parse_side,
    record,
)

DATE_FORMAT = "%m/%d/%Y"


def parse(path: Path) -> ParseResult:
    result = ParseResult()
    content = path.read_text(encoding="utf-8-sig")

    for source_row, raw in enumerate(content.splitlines(), start=1):
        if source_row == 1 or not raw.strip():
            continue

        try:
            fields = next(csv.reader([raw]))
        except csv.Error:
            fields = []
        fields = (fields + [""] * 6)[:6]
        date_text, symbol, side_text, quantity_text, price_text, fee_text = fields

        number_error = False
        quantity = price = None
        fee = Decimal("0")

        try:
            quantity = parse_decimal(quantity_text)
        except ValueError:
            number_error = True
        try:
            price = parse_decimal(price_text)
        except ValueError:
            number_error = True
        if fee_text.strip():
            try:
                fee = parse_decimal(fee_text)
            except ValueError:
                number_error = True

        executed_at = None
        try:
            day = datetime.strptime(date_text.strip(), DATE_FORMAT)
            executed_at = day.replace(tzinfo=timezone.utc)
        except ValueError:
            pass

        record(
            result,
            build_trade(
                broker="A",
                source_file=path.name,
                source_row=source_row,
                raw=raw,
                executed_at_utc=executed_at,
                ticker=normalize_ticker(symbol),
                side=parse_side(side_text),
                quantity=quantity,
                price=price,
                currency="USD",
                fee=fee,
                number_error=number_error,
            ),
        )

    return result
