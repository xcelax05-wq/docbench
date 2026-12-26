# DocBench report

**Overall score: 30.81 / 100**  
Documents: 100 · predictions found: 19 · missing: 81 · extra: 1

## Overall

- Field micro P/R/F1: 0.9655 / 0.1835 / **0.3084**
- Line-item P/R/F1: 1.0 / 0.2115 / **0.3491**
- Line-item amount accuracy: 0.2115
- Prediction math-check pass rate: 0.6842 (13/19)

## Fields

| Field | P | R | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| vendor | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| customer | 1.0 | 0.1463 | 0.2553 | 12 | 0 | 70 |
| doc_number | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| date | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| due_date | 1.0 | 0.1857 | 0.3133 | 13 | 0 | 57 |
| currency | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| subtotal | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| discount | 1.0 | 0.4375 | 0.6087 | 7 | 0 | 9 |
| tax_total | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| total | 0.6316 | 0.12 | 0.2017 | 12 | 7 | 88 |
| amount_paid | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |
| balance | 1.0 | 0.19 | 0.3193 | 19 | 0 | 81 |

## By category

| Category | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| bill | 30 | 0.3671 | 0.4 | 0.25 |
| invoice | 40 | 0.2515 | 0.2973 | 0.1746 |
| receipt | 30 | 0.3235 | 0.3571 | 0.2174 |

## By edge-case tag

| Tag | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| handwritten_signature | 16 | 0.1143 | 0.1379 | 0.0741 |
| long_numbers | 10 | 0.1667 | 0.2545 | 0.1458 |
| multi_currency | 45 | 0.259 | 0.2751 | 0.1595 |
| creases | 12 | 0.2685 | 0.3095 | 0.1831 |
| duplicate_line_items | 12 | 0.2759 | 0.3043 | 0.1795 |
| date_format_trap | 22 | 0.2816 | 0.3111 | 0.1842 |
| handwritten_note | 12 | 0.2857 | 0.3117 | 0.1846 |
| stamp_overlapping_total | 12 | 0.2876 | 0.2857 | 0.1667 |
| noise_blur_jpeg | 16 | 0.2995 | 0.3364 | 0.2022 |
| faded_thermal | 10 | 0.313 | 0.3333 | 0.2 |
| handwritten_tip | 10 | 0.3243 | 0.3768 | 0.2321 |
| low_contrast | 10 | 0.3252 | 0.3492 | 0.2115 |
| split_table | 14 | 0.4352 | 0.4348 | 0.2778 |
| similar_vendor_names | 14 | 0.449 | 0.4235 | 0.2687 |
| rounding | 10 | 0.4714 | 0.3824 | 0.2364 |
| negative_credit_line | 11 | 0.5212 | 0.5909 | 0.4194 |
| skew_rotation | 18 | 0.5426 | 0.5556 | 0.3846 |
| discount | 16 | 0.5714 | 0.6218 | 0.4512 |
| tax_discrepancy | 9 | 0.5797 | 0.5833 | 0.4118 |

Missing predictions: db-002, db-003, db-004, db-005, db-007, db-008, db-009, db-010, db-012, db-013, db-014, db-015, db-017, db-018, db-019, db-020, db-022, db-023, db-024, db-025 …

Extra predictions (ignored): db-999

_Overall score = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy._
