"""ECB exchange rates, loaded from Frankfurter."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable, Protocol, Sequence

FRANKFURTER_URL = "https://api.frankfurter.dev/v1"
CACHE_VERSION = 1


class FxError(RuntimeError):
    pass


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
            raise FxError(f"no {currency} rate on or before {day.isoformat()}")
        rate_date = dates[-1]
        return self.rates[(currency, rate_date)], rate_date


def _empty_cache() -> dict[str, Any]:
    return {"version": CACHE_VERSION, "ranges": [], "rates": {}}


def _load_cache(cache_path: Path | None) -> dict[str, Any]:
    if cache_path is None or not cache_path.exists():
        return _empty_cache()
    try:
        payload = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _empty_cache()
    if not isinstance(payload, dict) or payload.get("version") != CACHE_VERSION:
        return _empty_cache()
    payload.setdefault("ranges", [])
    payload.setdefault("rates", {})
    return payload


def _save_cache(cache_path: Path | None, cache: dict[str, Any]) -> None:
    if cache_path is None:
        return
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = cache_path.with_name(cache_path.name + ".tmp")
        temporary.write_text(
            json.dumps(cache, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        temporary.replace(cache_path)
    except OSError:
        pass


def _is_covered(
    cache: dict[str, Any],
    currencies: Sequence[str],
    start: date,
    end: date,
) -> bool:
    start_text = start.isoformat()
    end_text = end.isoformat()
    for currency in currencies:
        if not any(
            currency in entry.get("currencies", [])
            and entry.get("start", "") <= start_text
            and entry.get("end", "") >= end_text
            for entry in cache["ranges"]
        ):
            return False
    return True


def _fetch_range(
    cache: dict[str, Any],
    currencies: Sequence[str],
    start: date,
    end: date,
) -> None:
    query = urllib.parse.urlencode(
        {"base": "USD", "symbols": ",".join(currencies)}
    )
    url = f"{FRANKFURTER_URL}/{start.isoformat()}..{end.isoformat()}?{query}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "trade-ledger/0.1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.load(response)
    except (OSError, ValueError) as exc:
        raise FxError(f"could not load FX rates: {exc}") from exc

    rates = payload.get("rates")
    if not isinstance(rates, dict) or not rates:
        raise FxError("FX response contains no rates")

    for day_text, day_rates in rates.items():
        if not isinstance(day_rates, dict):
            continue
        for currency, value in day_rates.items():
            if currency not in currencies:
                continue
            try:
                usd_per_unit = Decimal("1") / Decimal(str(value))
            except ArithmeticError as exc:
                raise FxError(f"invalid FX rate for {currency}: {value!r}") from exc
            cache["rates"].setdefault(currency, {})[day_text] = str(usd_per_unit)

    cache["ranges"].append(
        {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "currencies": list(currencies),
        }
    )


def fetch_fx_table(
    currencies: Iterable[str],
    start: date,
    end: date,
    *,
    cache_path: str | None = ".fx-cache.json",
) -> StaticFxTable:
    """Load one date range from Frankfurter, using the cache when possible."""
    symbols = sorted({str(currency).upper() for currency in currencies} - {"USD"})
    if not symbols:
        return StaticFxTable({})
    if start > end:
        start, end = end, start

    cache_file = Path(cache_path) if cache_path else None
    cache = _load_cache(cache_file)
    if not _is_covered(cache, symbols, start, end):
        _fetch_range(cache, symbols, start, end)
        _save_cache(cache_file, cache)

    rates: dict[tuple[str, date], Decimal] = {}
    for currency in symbols:
        for day_text, value in cache["rates"].get(currency, {}).items():
            rates[(currency, date.fromisoformat(day_text))] = Decimal(value)
    return StaticFxTable(rates)
