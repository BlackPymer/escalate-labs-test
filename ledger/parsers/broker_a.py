"""Broker A: US-style CSV."""

from pathlib import Path

from ..models import ParseResult


def parse(path: Path) -> ParseResult:
    raise NotImplementedError("broker A parser is not implemented yet")
