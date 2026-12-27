# Bootstrap 95% CIs — DocBench mini-100 leaderboard

Paired percentile bootstrap over documents, 10000 resamples, seed 20261227. Same resampled document set for every model, so pairwise differences are paired.

| Model | Overall | 95% CI |
|---|---|---|
| ocria | 96.89 | [96.06, 97.65] |
| indra | 94.38 | [91.53, 96.69] |
| agentic | 99.34 | [99.02, 99.62] |

| Pairwise difference | Diff | 95% CI | P(first > second) |
|---|---|---|---|
| ocria - indra | +2.51 | [+0.27, +5.25] | 0.9876 |
| ocria - agentic | -2.45 | [-3.38, -1.6] | 0.0 |
| indra - agentic | -4.96 | [-7.87, -2.58] | 0.0 |

Per-perturbation (edge-tag) field F1:

| Tag | Docs | ocria | indra | agentic |
|---|---|---|---|---|
| creases | 12 | 0.9572 | 0.9012 | 0.9690 |
| date_format_trap | 22 | 0.9550 | 0.9067 | 0.9872 |
| discount | 16 | 0.9711 | 0.9554 | 0.9267 |
| duplicate_line_items | 12 | 0.9295 | 0.8926 | 0.9839 |
| faded_thermal | 10 | 0.9574 | 0.7910 | 1.0000 |
| handwritten_note | 12 | 0.9360 | 0.8952 | 1.0000 |
| handwritten_signature | 16 | 0.9568 | 0.8626 | 0.9939 |
| handwritten_tip | 10 | 0.9080 | 0.7205 | 1.0000 |
| long_numbers | 10 | 0.8585 | 0.8038 | 0.9817 |
| low_contrast | 10 | 0.9854 | 0.9417 | 1.0000 |
| multi_currency | 45 | 0.9685 | 0.9312 | 0.9855 |
| negative_credit_line | 11 | 0.9876 | 0.9623 | 0.9835 |
| noise_blur_jpeg | 16 | 0.9798 | 0.9395 | 0.9770 |
| rounding | 10 | 0.9763 | 0.8670 | 0.9906 |
| similar_vendor_names | 14 | 0.9635 | 0.9184 | 0.9868 |
| skew_rotation | 18 | 0.9508 | 0.8466 | 0.9892 |
| split_table | 14 | 0.9459 | 0.9428 | 0.9868 |
| stamp_overlapping_total | 12 | 0.9249 | 0.9183 | 0.9846 |
| tax_discrepancy | 9 | 0.9841 | 0.9405 | 0.9895 |
