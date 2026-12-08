"""Broker B: European CSV."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from ..models import ParseResult
from .common import (
    build_trade,
    normalize_currency,
    normalize_ticker,
    parse_eu_decimal,
    parse_side,
    record,
)

DATE_FORMAT = "%d.%m.%Y"


def parse(path: Path) -> ParseResult:
    result = ParseResult()
    content = path.read_text(encoding="utf-8-sig")

    for source_row, raw in enumerate(content.splitlines(), start=1):
        if source_row == 1 or not raw.strip():
            continue

        try:
            fields = next(csv.reader([raw], delimiter=";"))
        except csv.Error:
            fields = []
        fields = (fields + [""] * 7)[:7]
        date_text, symbol, side_text, quantity_text, price_text, currency_text, fee_text = fields

        number_error = False
        quantity = price = None
        fee = Decimal("0")

        try:
            quantity = parse_eu_decimal(quantity_text)
        except ValueError:
            number_error = True
        try:
            price = parse_eu_decimal(price_text)
        except ValueError:
            number_error = True
        if fee_text.strip():
            try:
                fee = parse_eu_decimal(fee_text)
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
                broker="B",
                source_file=path.name,
                source_row=source_row,
                raw=raw,
                executed_at_utc=executed_at,
                ticker=normalize_ticker(symbol),
                side=parse_side(side_text),
                quantity=quantity,
                price=price,
                currency=normalize_currency(currency_text),
                fee=fee,
                number_error=number_error,
            ),
        )

    return result
