# DocBench report

**Overall score: 96.89 / 100**  
Documents: 100 · predictions found: 100 · missing: 0 · extra: 0

## Overall

- Field micro P/R/F1: 0.9762 / 0.9597 / **0.9679**
- Line-item P/R/F1: 0.9819 / 0.9644 / **0.9731**
- Line-item amount accuracy: 0.9625
- Prediction math-check pass rate: 0.9062 (87/96)

## Fields

| Field | P | R | F1 | TP | FP | FN |
|---|---|---|---|---|---|---|
| vendor | 0.99 | 0.99 | 0.99 | 99 | 1 | 1 |
| customer | 0.8875 | 0.8659 | 0.8765 | 71 | 9 | 11 |
| doc_number | 0.9 | 0.9 | 0.9 | 90 | 10 | 10 |
| date | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| due_date | 0.9286 | 0.9286 | 0.9286 | 65 | 5 | 5 |
| currency | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| subtotal | 1.0 | 1.0 | 1.0 | 100 | 0 | 0 |
| discount | 1.0 | 1.0 | 1.0 | 16 | 0 | 0 |
| tax_total | 1.0 | 0.99 | 0.995 | 99 | 0 | 1 |
| total | 1.0 | 0.96 | 0.9796 | 96 | 0 | 4 |
| amount_paid | 1.0 | 0.99 | 0.995 | 99 | 0 | 1 |
| balance | 1.0 | 0.9 | 0.9474 | 90 | 0 | 10 |

## By category

| Category | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| bill | 30 | 0.9551 | 0.9655 | 0.9872 |
| invoice | 40 | 0.9777 | 0.97 | 0.9418 |
| receipt | 30 | 0.9675 | 0.9842 | 0.9627 |

## By edge-case tag

| Tag | Docs | Field F1 | Item F1 | Amount acc |
|---|---|---|---|---|
| long_numbers | 10 | 0.8585 | 1.0 | 1.0 |
| handwritten_tip | 10 | 0.908 | 0.9818 | 0.9643 |
| stamp_overlapping_total | 12 | 0.9249 | 0.9833 | 0.9833 |
| duplicate_line_items | 12 | 0.9295 | 0.9935 | 0.9872 |
| handwritten_note | 12 | 0.936 | 0.9771 | 0.9846 |
| split_table | 14 | 0.9459 | 0.9889 | 0.9889 |
| skew_rotation | 18 | 0.9508 | 0.9608 | 0.9423 |
| date_format_trap | 22 | 0.955 | 0.9636 | 0.9298 |
| handwritten_signature | 16 | 0.9568 | 0.9625 | 0.9506 |
| creases | 12 | 0.9572 | 0.971 | 0.9437 |
| faded_thermal | 10 | 0.9574 | 0.9815 | 0.9455 |
| similar_vendor_names | 14 | 0.9635 | 0.9474 | 0.9403 |
| multi_currency | 45 | 0.9685 | 0.967 | 0.944 |
| discount | 16 | 0.9711 | 0.9814 | 0.9634 |
| rounding | 10 | 0.9763 | 0.9623 | 0.9273 |
| noise_blur_jpeg | 16 | 0.9798 | 0.9595 | 0.9326 |
| tax_discrepancy | 9 | 0.9841 | 0.9592 | 0.9216 |
| low_contrast | 10 | 0.9854 | 0.9903 | 0.9808 |
| negative_credit_line | 11 | 0.9876 | 0.9836 | 0.9516 |

_Overall score = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy._
