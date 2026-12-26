# DocBench report

**Overall score: 33.62 / 100**  
Documents: 100 · predictions found: 20 · missing: 80 · extra: 0

## Overall

- Field micro P/R/F1: 1.0 / 0.2032 / **0.3377**
- Line-item P/R/F1: 1.0 / 0.2332 / **0.3782**
- Line-item amount accuracy: 0.2332
- Prediction math-check pass rate: 0.8 (16/20)

## Fields

| Field | P | R | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| vendor | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| customer | 1.0 | 0.1951 | 0.3265 | 16 | 0 | 66 |
| doc_number | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| date | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| due_date | 1.0 | 0.2 | 0.3333 | 14 | 0 | 56 |
| currency | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| subtotal | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| discount | 1.0 | 0.4375 | 0.6087 | 7 | 0 | 9 |
| tax_total | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| total | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| amount_paid | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |
| balance | 1.0 | 0.2 | 0.3333 | 20 | 0 | 80 |

## By category

| Category | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| bill | 30 | 0.3846 | 0.4242 | 0.2692 |
| invoice | 40 | 0.3025 | 0.3421 | 0.2063 |
| receipt | 30 | 0.3353 | 0.3737 | 0.2298 |

## By edge-case tag

| Tag | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| handwritten_signature | 16 | 0.125 | 0.1379 | 0.0741 |
| long_numbers | 10 | 0.1833 | 0.2545 | 0.1458 |
| creases | 12 | 0.2685 | 0.3095 | 0.1831 |
| handwritten_note | 12 | 0.2857 | 0.3117 | 0.1846 |
| duplicate_line_items | 12 | 0.2897 | 0.3043 | 0.1795 |
| multi_currency | 45 | 0.3028 | 0.3127 | 0.1853 |
| date_format_trap | 22 | 0.3032 | 0.3478 | 0.2105 |
| handwritten_tip | 10 | 0.3243 | 0.3768 | 0.2321 |
| low_contrast | 10 | 0.3252 | 0.3492 | 0.2115 |
| noise_blur_jpeg | 16 | 0.3269 | 0.367 | 0.2247 |
| faded_thermal | 10 | 0.3304 | 0.3582 | 0.2182 |
| stamp_overlapping_total | 12 | 0.4146 | 0.4 | 0.25 |
| split_table | 14 | 0.4513 | 0.4615 | 0.3 |
| similar_vendor_names | 14 | 0.4646 | 0.4598 | 0.2985 |
| rounding | 10 | 0.4857 | 0.4286 | 0.2727 |
| negative_credit_line | 11 | 0.5422 | 0.6067 | 0.4355 |
| skew_rotation | 18 | 0.5747 | 0.585 | 0.4135 |
| discount | 16 | 0.6058 | 0.6667 | 0.5 |
| tax_discrepancy | 9 | 0.6232 | 0.64 | 0.4706 |

Missing predictions: db-002, db-003, db-004, db-005, db-007, db-008, db-009, db-010, db-012, db-013, db-014, db-015, db-017, db-018, db-019, db-020, db-022, db-023, db-024, db-025 …

_Overall score = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy._
