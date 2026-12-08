"""ECB exchange rates, loaded from Frankfurter."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, Protocol, Sequence

FRANKFURTER_URL = "https://api.frankfurter.dev/v1"


class FxTable(Protocol):
    def rate(self, currency: str, day: date) -> tuple[Decimal, date]:
        """Return (USD per unit, rate date) for the latest date <= day."""


@dataclass
class StaticFxTable:
    """Offline table used by tests; rates are USD per currency unit."""

    rates: dict[tuple[str, date], Decimal]

    def rate(self, currency: str, day: date) -> tuple[Decimal, date]:
        if currency == "USD":
            return Decimal("1"), day
        dates: Sequence[date] = sorted(
            rate_date
            for (code, rate_date) in self.rates
            if code == currency and rate_date <= day
        )
        if not dates:
            raise KeyError(f"no {currency} rate on or before {day}")
        rate_date = dates[-1]
        return self.rates[(currency, rate_date)], rate_date


def fetch_fx_table(
    currencies: Iterable[str],
    start: date,
    end: date,
    *,
    cache_path: str | None = ".fx-cache.json",
) -> StaticFxTable:
    """Load one date range from Frankfurter, using the cache when possible."""
    raise NotImplementedError("Frankfurter client is not implemented yet")
