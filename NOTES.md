# Notes

## Status

Parsers for broker A, B and C are implemented and covered by tests. The
pipeline still stops after loading trades: duplicate detection, FX, FIFO and
the writers are next, then commit `output/`.

Time spent so far: ~1 hour of the 3 hour budget.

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

## Remaining ambiguities

- `anomalies.csv` has no specified sort order. Plan: `source_file`, then
  `source_row`.
- JSON `raw` is the fill serialized as JSON, not the parent order.
- Missing quantity/price is treated as `unparseable_number`; present values
  `<= 0` get the corresponding `non_positive_*` reason.
- Rounding mode is not specified. Plan: `ROUND_HALF_UP` at write time.
- FX cache location: `.fx-cache.json` in the working directory, gitignored.

## Next steps

1. Add duplicate detection and anomaly ordering.
2. Implement the Frankfurter range request with a local cache.
3. Implement FIFO and per-ticker aggregation.
4. Write the three CSV files with the required rounding.
5. Add FIFO tests, run on `data/`, inspect `output/`.
6. Update README/NOTES and commit the generated outputs.
