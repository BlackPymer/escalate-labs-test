"""Broker-specific readers."""

from pathlib import Path

from ..models import ParseResult
from . import broker_a, broker_b, broker_c

PARSERS = {
    "broker_a.csv": broker_a.parse,
    "broker_b.csv": broker_b.parse,
    "broker_c.json": broker_c.parse,
}


def parse_file(path: Path) -> ParseResult:
    return PARSERS[path.name](path)
