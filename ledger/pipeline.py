"""Pipeline orchestration."""

from __future__ import annotations

from pathlib import Path

from .fx import FxTable
from .models import Anomaly, ParseResult, Trade
from .parsers import PARSERS


def load_trades(input_dir: Path) -> ParseResult:
    result = ParseResult()
    for filename, parser in PARSERS.items():
        path = input_dir / filename
        if not path.exists():
            raise FileNotFoundError(path)
        parsed = parser(path)
        result.trades.extend(parsed.trades)
        result.anomalies.extend(parsed.anomalies)
    return result


def deduplicate(trades: list[Trade]) -> tuple[list[Trade], list[Anomaly]]:
    """Drop rows matching an earlier trade within one second."""
    raise NotImplementedError("duplicate detection is not implemented yet")


def run(
    input_dir: Path,
    out_dir: Path,
    *,
    fx_table: FxTable | None = None,
) -> None:
    raise NotImplementedError("the ledger pipeline is not implemented yet")
