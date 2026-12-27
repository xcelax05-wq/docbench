# DocBench report

**Overall score: 94.38 / 100**  
Documents: 100 · predictions found: 100 · missing: 0 · extra: 0

## Overall

- Field micro P/R/F1: 0.9544 / 0.9213 / **0.9376**
- Line-item P/R/F1: 0.9833 / 0.9328 / **0.9574**
- Line-item amount accuracy: 0.9328
- Prediction math-check pass rate: 0.8876 (79/89)

## Fields

| Field | P | R | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| vendor | 0.94 | 0.94 | 0.94 | 94 | 6 | 6 |
| customer | 0.9136 | 0.9024 | 0.908 | 74 | 7 | 8 |
| doc_number | 0.9082 | 0.89 | 0.899 | 89 | 9 | 11 |
| date | 1.0 | 0.97 | 0.9848 | 97 | 0 | 3 |
| due_date | 0.9286 | 0.9286 | 0.9286 | 65 | 5 | 5 |
| currency | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| subtotal | 0.9588 | 0.93 | 0.9442 | 93 | 4 | 7 |
| discount | 1.0 | 0.9375 | 0.9677 | 15 | 0 | 1 |
| tax_total | 0.9681 | 0.91 | 0.9381 | 91 | 3 | 9 |
| total | 0.9787 | 0.92 | 0.9485 | 92 | 2 | 8 |
| amount_paid | 0.9381 | 0.91 | 0.9239 | 91 | 6 | 9 |
| balance | 0.9432 | 0.83 | 0.883 | 83 | 5 | 17 |

## By category

| Category | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| bill | 30 | 0.9716 | 1.0 | 1.0 |
| invoice | 40 | 0.9642 | 0.9973 | 0.9947 |
| receipt | 30 | 0.8507 | 0.862 | 0.795 |

## By edge-case tag

| Tag | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| handwritten_tip | 10 | 0.7205 | 0.7292 | 0.625 |
| faded_thermal | 10 | 0.791 | 0.7475 | 0.6727 |
| long_numbers | 10 | 0.8038 | 0.8791 | 0.8333 |
| skew_rotation | 18 | 0.8466 | 0.8673 | 0.8173 |
| handwritten_signature | 16 | 0.8626 | 0.7972 | 0.7037 |
| rounding | 10 | 0.867 | 0.8515 | 0.7818 |
| duplicate_line_items | 12 | 0.8926 | 0.9605 | 0.9359 |
| handwritten_note | 12 | 0.8952 | 0.9206 | 0.8923 |
| creases | 12 | 0.9012 | 0.8872 | 0.831 |
| date_format_trap | 22 | 0.9067 | 0.9507 | 0.9298 |
| stamp_overlapping_total | 12 | 0.9183 | 0.9483 | 0.9167 |
| similar_vendor_names | 14 | 0.9184 | 0.9291 | 0.8806 |
| multi_currency | 45 | 0.9312 | 0.9649 | 0.9483 |
| noise_blur_jpeg | 16 | 0.9395 | 0.9829 | 0.9663 |
| tax_discrepancy | 9 | 0.9405 | 1.0 | 1.0 |
| low_contrast | 10 | 0.9417 | 0.9903 | 0.9808 |
| split_table | 14 | 0.9428 | 0.948 | 0.9111 |
| discount | 16 | 0.9554 | 0.9939 | 0.9878 |
| negative_credit_line | 11 | 0.9623 | 1.0 | 1.0 |

_Overall score = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy._
