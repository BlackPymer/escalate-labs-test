import json
from datetime import date
from decimal import Decimal

from ledger.fx import StaticFxTable, fetch_fx_table


def test_static_fx_uses_latest_earlier_date() -> None:
    table = StaticFxTable(
        {
            ("EUR", date(2026, 4, 3)): Decimal("1.1"),
            ("EUR", date(2026, 4, 6)): Decimal("1.2"),
        }
    )

    assert table.rate("EUR", date(2026, 4, 5)) == (
        Decimal("1.1"),
        date(2026, 4, 3),
    )
    assert table.rate("EUR", date(2026, 4, 7)) == (
        Decimal("1.2"),
        date(2026, 4, 6),
    )


def test_usd_rate_is_one() -> None:
    table = StaticFxTable({})
    assert table.rate("USD", date(2026, 4, 5)) == (
        Decimal("1"),
        date(2026, 4, 5),
    )


def test_fetch_uses_cache_without_http(tmp_path, monkeypatch) -> None:
    cache_path = tmp_path / "fx.json"
    cache_path.write_text(
        json.dumps(
            {
                "version": 1,
                "ranges": [
                    {
                        "start": "2026-04-01",
                        "end": "2026-04-30",
                        "currencies": ["EUR"],
                    }
                ],
                "rates": {"EUR": {"2026-04-01": "1.1"}},
            }
        ),
        encoding="utf-8",
    )

    def fail(*args, **kwargs):
        raise AssertionError("HTTP should not be used for a cached range")

    monkeypatch.setattr("ledger.fx._fetch_range", fail)

    table = fetch_fx_table(
        ["EUR"],
        date(2026, 4, 2),
        date(2026, 4, 3),
        cache_path=str(cache_path),
    )

    assert table.rate("EUR", date(2026, 4, 2)) == (
        Decimal("1.1"),
        date(2026, 4, 1),
    )
