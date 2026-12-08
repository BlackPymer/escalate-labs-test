# Architecture

## Flow

    data/ -> parsers -> dedupe -> FX -> sort -> P&L -> writers -> output/

Each step is a pure function over plain dataclasses. Parsers never print and
never touch the network; the CLI is the only place that reports progress.

## Modules

| Module | Responsibility |
| --- | --- |
| `ledger.models` | `Trade`, `Anomaly`, `TickerPnl`, `Reason`, `ParseResult` |
| `ledger.parsers.broker_a` | US CSV: BOM, `MM/DD/YYYY`, comma separator |
| `ledger.parsers.broker_b` | EU CSV: `;`, `DD.MM.YYYY`, decimal comma, suffixes |
| `ledger.parsers.broker_c` | JSON orders and fills, ISO timestamps with offsets |
| `ledger.fx` | `FxTable` protocol, static table for tests, Frankfurter loader |
| `ledger.pnl` | FIFO engine and per-ticker aggregates |
| `ledger.writer` | CSV formatting and rounding |
| `ledger.pipeline` | Orchestration and duplicate detection |
| `ledger.__main__` | Argument parsing and exit codes |

## Decisions

- Money and quantities use `Decimal`; rounding happens only in the writer.
- Parsers return `(trades, anomalies)` and leave bad rows out of the trade list.
- `FxTable` is injected into the pipeline so tests run offline.
- FX is loaded with one range request over the whole data set, then cached.
- FIFO is the only stateful step; `sell_exceeds_holdings` is emitted there.
- Duplicate detection keeps the first row in processing order (A, B, C) and
  compares parsed values plus `abs(dt) <= 1s`.
- Reason precedence (implemented): `unparseable_number`, `bad_date`,
  `missing_ticker`, `bad_side`, `unknown_currency`,
  `non_positive_quantity`, `non_positive_price`, then `duplicate`.
