# Notes

## Status

Complete: all three parsers, duplicate detection, Frankfurter FX with a local
cache, FIFO P&L and the three CSV writers are implemented. The outputs are
generated from `data/` and committed.

Run result: 159 ledger rows, 10 tickers, 14 anomalies (7 invalid rows,
6 duplicates, 1 sell larger than holdings).

Time spent so far: ~2 hours of the 3 hour budget.

## Assumptions forced by the data

- `broker_a.csv` has a UTF-8 BOM and physical blank lines; line numbers must
  count blank lines because `source_row` is the physical CSV line.
- Broker B mixes thousands spaces with decimal commas, lower-case tickers and
  surrounding spaces, and exchange suffixes. The suffix is display noise, so
  `AAPL.US` and `AAPL` are the same instrument for P&L.
- Broker C uses inconsistent side spellings and string quantities. `hold` is an
  unknown side; `1O` is an unparseable number.
- Some broker C fills are exact duplicates, and one duplicate is exactly one
  second after the original. The "within 1 s" rule is treated as inclusive.
- One broker C fill is `00:40+02:00`, which is the previous UTC day. FX must
  use the UTC date, not the local date in the export.
- Duplicate comparison is per broker, so the same ticker traded by different
  brokers is kept. FIFO still merges those rows by ticker.
- Fees of all ledger trades for a ticker are subtracted from P&L, including
  fees on sells that exceed holdings.
- `open_quantity` is bought quantity minus matched sold quantity, not bought
  minus sold.
- Processing order for duplicates is A, then B, then C, each in document order.

## Decisions where the spec was open

- `anomalies.csv` has no specified sort order; it is sorted by `source_file`,
  then `source_row`, then reason.
- JSON `raw` is the fill serialized as compact JSON, not the parent order.
- Missing quantity/price is treated as `unparseable_number`; present values
  `<= 0` get the corresponding `non_positive_*` reason.
- Rounding mode is `ROUND_HALF_UP`, applied only in the writer.
- `price_usd` and `fee_usd` are computed from the full-precision FX rate, then
  rounded independently. Recomputing them from the six-decimal `fx_rate`
  column can therefore differ in the last displayed digit.
- Likewise P&L uses unrounded prices and fees. Recomputing P&L from the
  rounded ledger columns can occasionally differ by one cent.
- FX cache location: `.fx-cache.json` in the working directory, gitignored.
  One range request covers the whole data set; later runs reuse the cache.

## What I would do next

1. Add a property-based test for FIFO invariants and golden-file tests for the
   three outputs.
2. Make broker file names and column layouts configurable instead of hardcoded.
3. Add retries and a clearer diagnostic when Frankfurter is unavailable and the
   cache is empty.
4. Stream large inputs instead of loading every file into memory.
5. Add a `--no-fx-cache` flag and a small summary printed to stderr.
