# DocBench report

**Overall score: 99.34 / 100**  
Documents: 100 · predictions found: 100 · missing: 0 · extra: 0

## Overall

- Field micro P/R/F1: 0.9869 / 0.9869 / **0.9869**
- Line-item P/R/F1: 1.0 / 1.0 / **1.0**
- Line-item amount accuracy: 1.0
- Prediction math-check pass rate: 0.77 (77/100)

## Fields

| Field | P | R | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| vendor | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| customer | 1.0 | 1.0 | 1.0 | 82 | 0 | 0 |
| doc_number | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| date | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| due_date | 1.0 | 1.0 | 1.0 | 70 | 0 | 0 |
| currency | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| subtotal | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| discount | 0.125 | 0.125 | 0.125 | 2 | 14 | 14 |
| tax_total | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| total | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| amount_paid | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| balance | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |

## By category

| Category | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| bill | 30 | 0.9851 | 1.0 | 1.0 |
| invoice | 40 | 0.9822 | 1.0 | 1.0 |
| receipt | 30 | 0.9965 | 1.0 | 1.0 |

## By edge-case tag

| Tag | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| discount | 16 | 0.9267 | 1.0 | 1.0 |
| creases | 12 | 0.969 | 1.0 | 1.0 |
| noise_blur_jpeg | 16 | 0.977 | 1.0 | 1.0 |
| long_numbers | 10 | 0.9817 | 1.0 | 1.0 |
| negative_credit_line | 11 | 0.9835 | 1.0 | 1.0 |
| duplicate_line_items | 12 | 0.9839 | 1.0 | 1.0 |
| stamp_overlapping_total | 12 | 0.9846 | 1.0 | 1.0 |
| multi_currency | 45 | 0.9855 | 1.0 | 1.0 |
| similar_vendor_names | 14 | 0.9868 | 1.0 | 1.0 |
| split_table | 14 | 0.9868 | 1.0 | 1.0 |
| date_format_trap | 22 | 0.9872 | 1.0 | 1.0 |
| skew_rotation | 18 | 0.9892 | 1.0 | 1.0 |
| tax_discrepancy | 9 | 0.9895 | 1.0 | 1.0 |
| rounding | 10 | 0.9906 | 1.0 | 1.0 |
| handwritten_signature | 16 | 0.9939 | 1.0 | 1.0 |
| faded_thermal | 10 | 1.0 | 1.0 | 1.0 |
| handwritten_note | 12 | 1.0 | 1.0 | 1.0 |
| handwritten_tip | 10 | 1.0 | 1.0 | 1.0 |
| low_contrast | 10 | 1.0 | 1.0 | 1.0 |

_Overall score = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy._
