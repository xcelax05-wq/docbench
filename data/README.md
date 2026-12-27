# DocBench free mini-set (mini100) — data card & ground-truth schema

100 adversarial **synthetic** invoice / bill / receipt images (PNG, image-only)
with JSON ground truth, built for evaluating VLM/OCR document-extraction systems.

**Provenance, stated plainly:** these documents are synthetic, generated
2026-12-25 by `../generate_miniset.py` (seed `20261225`, fully reproducible).
They are not derived from any public dataset and were not published before
release. That is the whole claim — no stronger "uncontaminated / post-cutoff"
guarantee is made beyond generation date + synthetic + not previously published.

**Composition:** 40 invoices, 30 bills, 30 receipts. Currencies: USD, EUR, GBP,
INR (symbols and codes printed; some EUR amounts use `1.234,56` formatting and
some INR amounts use Indian digit grouping `1,23,456.78`).

## Layout

```
mini100/
  images/db-001.png … db-100.png
  ground_truth/db-001.json … db-100.json
  manifest.json / manifest.csv   (doc_id, category, paths, tags, difficulty, …)
```

## Ground-truth schema (one JSON per document)

| Field | Type | Meaning |
|---|---|---|
| `doc_id` | string | e.g. `db-042`; matches image/GT filenames |
| `category` | string | `invoice` \| `bill` \| `receipt` |
| `vendor` | string | exactly as printed |
| `customer` | string \| null | exactly as printed; null when not printed (some receipts) |
| `doc_number` | string | exactly as printed |
| `date` | string | ISO `YYYY-MM-DD`, regardless of printed format |
| `due_date` | string \| null | ISO; null for receipts |
| `currency` | string | ISO code: `USD` `EUR` `GBP` `INR` |
| `line_items` | array | `{description, qty, unit_price, amount}` as printed; credit lines have negative `unit_price`/`amount` |
| `subtotal` | number | printed subtotal |
| `discount` | number \| null | discount amount as a **positive magnitude** (the document prints it as `-$24.20`; ground truth stores `24.20`); null when no discount line is printed |
| `tax_total` | number | printed tax amount |
| `total` | number | **printed** total (see truth rule below) |
| `amount_paid` | number | printed amount paid; on handwritten-tip receipts, the handwritten total incl. tip |
| `balance` | number | printed balance due (0.00 on receipts) |
| `edge_case_tags` | array[string] | adversarial features present (below) |
| `difficulty` | string | `easy` \| `medium` \| `hard` (by tag load) |
| `math_consistent` | bool | whether printed arithmetic holds |
| `tax_rate_percent` | number | printed tax rate |
| `rounding_adjustment` | number | printed rounding line (0.00 if none) |
| `discrepancy_amount` | number | printed total − computed total (0.00 unless `tax_discrepancy`) |
| `handwritten_tip` | number \| null | handwritten tip amount, when present |
| `printed_date_format` | string | format used on the image |
| `notes`, `generation` | — | provenance / truth-rule notes |

### Truth rule (important)

**Printed fields are truth.** Your extractor should transcribe what is on the
document, not recompute it. On `tax_discrepancy` documents the printed total
deliberately does not equal `subtotal − discount + tax_total`
(`math_consistent: false`, delta in `discrepancy_amount`) — real documents do
this, and silently "fixing" the total is scored as an error. Everywhere else,
arithmetic is validated: `amount = qty × unit_price`,
`subtotal = Σ amounts`, and
`total = subtotal − discount + tax_total + rounding_adjustment`.

Sign convention: `discount` is always a positive magnitude in ground truth and
predictions, even though it is printed with a leading minus. Emitting the printed
negative value is scored as a miss (this is exactly what a VLM row on our
leaderboard did — see `../LEADERBOARD.md` finding 1).

Handwritten tips: `total` stays the printed total; the tip is in
`handwritten_tip` and `amount_paid = total + tip`.

Dates: slash dates are always labelled on the image (`03/04/2026 (DD/MM/YYYY)`
vs `04/03/2026 (MM/DD/YYYY)`), so the ISO ground truth is unambiguous from the
image alone. The trap is normalization, not guessing.

## Edge-case tags

`faded_thermal`, `skew_rotation`, `stamp_overlapping_total`,
`handwritten_tip`, `handwritten_note`, `handwritten_signature`,
`multi_currency` (non-USD), `tax_discrepancy`, `split_table` (items continue
in a second block, totals separated), `low_contrast`, `creases`,
`noise_blur_jpeg`, `similar_vendor_names` (e.g. *Northwind Traders Ltd* vs
*Northwind Trading Ltd*), `date_format_trap`, `discount`, `rounding`,
`negative_credit_line`, `duplicate_line_items` (identical-looking rows that
are both real), `long_numbers`. ~15 documents are clean baselines (no tags).

## Scoring

Use `../grader.py` — one JSON prediction per `doc_id`, same schema, partial
predictions allowed:

```bash
python3 ../grader.py --pred your_predictions/ --gt mini100/ground_truth \
    --out report.json --md report.md
```

## Licence

Free mini-set data: CC BY 4.0. Grader code: MIT. See `../LICENSE-FREE-SET.md`.
The paid 1,000-document holdout pack and custom-schema packs are **not**
included in, or licensed by, this free set.
