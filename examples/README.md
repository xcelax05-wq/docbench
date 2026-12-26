# Examples

- `predictions_perfect/` — exact ground-truth copies for a 20-document subset
  (every 5th doc). Precision is 1.0; the overall score is low only because
  80 documents have no prediction (recall). Note the math-check pass rate is
  below 1.0 even here: `tax_discrepancy` documents are printed with
  inconsistent arithmetic on purpose, and printed fields are truth.
- `predictions_degraded/` — same subset with deterministic corruptions
  (dropped fields/items, wrong totals, "helpfully recomputed" totals,
  currency symbols and money strings that should normalize, slash dates),
  one prediction file missing, and one extra bogus file (`db-999.json`) to
  show the grader reports rather than crashes.
- `report_perfect.json/.md`, `report_degraded.json/.md` — grader output for
  the two folders above.
- `make_examples.py` — regenerates the prediction folders.
- `contact_sheet_hardest12.png` — the 12 hardest documents (most edge-case
  tags) for a visual sanity check.

Regenerate reports:

```bash
python3 ../grader.py --pred predictions_perfect  --gt ../data/mini100/ground_truth --out report_perfect.json  --md report_perfect.md
python3 ../grader.py --pred predictions_degraded --gt ../data/mini100/ground_truth --out report_degraded.json --md report_degraded.md
```
