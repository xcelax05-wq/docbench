# DocBench leaderboard — mini-100, real runs only

**Run dates:** 2026-12-25 (OCR rows) and 2026-12-27 (VLM row) · **Set:** DocBench
free mini-set v1.0.0 (`data/mini100/`, 100 synthetic PNGs: 40 invoices / 30 bills /
30 receipts) · **Grader:** `grader.py`
(overall = 50% field micro-F1 + 35% line-item F1 + 15% line-item amount accuracy)

Every row below was run by us on the exact mini-100 images. No vendor numbers,
no estimates. Raw output, predictions, grader reports and per-document timings
for all rows are in `leaderboard/` so anyone can re-grade or dispute these numbers.

## Results

| # | Pipeline | Version | Overall /100 | 95% CI⁴ | Field F1 | Item F1 | Amount acc | Math pass¹ | Numeric recall² | Latency/doc³ |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | **'agentic' combo VLM** (ValidOps AI gateway) + custom prompt, direct JSON, no parser | combo `agentic`, served mostly `openrelay/deepseek-v4.1-flash` (93/100; also `deepseek-v4.1-flash-1214` 6, `deepseek-v4.1-flash` 1), temp 0, run 2026-12-27 | **99.34** | [99.02, 99.62] | 0.9869 | 1.0000 | 1.0000 | 77/100 (0.77)⁵ | n/a (direct JSON) | 8.67s mean, 6.58s median (hosted API) |
| 2 | **OCRia-nano** (LlamaIndex, via LiteParse) + `extract.py` | liteparse 2.26.0, model ocria-nano@1.5.2 | **96.89** | [96.06, 97.65] | 0.9679 | 0.9731 | 0.9625 | 87/96 (0.906) | 0.9738 | 1.00s mean, 0.97s median |
| 3 | **Indra OCR** (Datalab) + `extract.py` | indra-ocr 1.3.1, model v1.2.0 (default variant, math on) | **94.38** | [91.53, 96.69] | 0.9376 | 0.9574 | 0.9328 | 79/89 (0.888) | 0.9647 | 2.19s mean, 2.20s median |

⁴ Paired percentile bootstrap over the 100 documents, 10,000 resamples, seed
20261227 (`leaderboard/bootstrap.py`, `leaderboard/reports/bootstrap.md`).
Pairwise: agentic − OCRia = +2.45 [95% CI +1.60, +3.38]; OCRia − Indra = +2.51
[+0.27, +5.25], P(OCRia > Indra) = 0.988. So the OCRia/Indra gap is real but
small; the VLM lead over both OCR+parser pipelines is outside noise on this set.

⁵ The VLM's low math-pass is the discount-sign finding below, not arithmetic
failure: 14 failures are discount documents (negative printed discount fed into
`subtotal − discount + tax`) and 9 are the intentional `tax_discrepancy` trap.
On math-consistent, non-discount documents it passes 77/77.

¹ Math pass = prediction's own `subtotal − discount + tax_total ≈ total`, over
documents where all three fields were extracted. **Read this with the trap in
mind:** 9 mini-100 documents are `tax_discrepancy` — the printed total
deliberately does not reconcile, and faithful transcription *should* fail the
math check. OCRia's 9 math failures are exactly those 9 documents (87/87 =
100% on math-consistent documents). Indra failed 10, of which 8 were the
discrepancy trap and 2 were genuine extraction errors (79/81 = 97.5% on
consistent documents). A pipeline that "fixes" totals to pass math would score
worse here, by design.

² Numeric token recall (`leaderboard/text_metrics.py`): share of ground-truth
money values (totals block + every line item's unit price and amount, 1,528
values) present anywhere in the raw OCR text, multiset-aware. This separates
OCR reading from parser losses.

³ Sequential, warm model, one warmup document excluded, model load excluded.
Hardware: 4 vCPU (AMD EPYC 9D25 host), 8 GB RAM, CPU-only, Python 3.12.
Latency is indicative, not a controlled benchmark — the two engines ran
back-to-back on the same box, nothing else heavy running.

### Per category (field F1 / item F1 / amount accuracy)

| Pipeline | Invoice (40) | Bill (30) | Receipt (30) |
|---|---|---|---|
| 'agentic' VLM direct JSON | 0.9822 / 1.0000 / 1.0000 | 0.9851 / 1.0000 / 1.0000 | 0.9965 / 1.0000 / 1.0000 |
| OCRia-nano + parser | 0.9777 / 0.9700 / 0.9418 | 0.9551 / 0.9655 / 0.9872 | 0.9675 / 0.9842 / 0.9627 |
| Indra + parser | 0.9642 / 0.9973 / 0.9947 | 0.9716 / 1.0000 / 1.0000 | 0.8507 / 0.8620 / 0.7950 |

The whole gap between the two engines is receipts. On invoices and bills Indra
is equal or better (perfect bill line items); on faded/skewed thermal receipts
its table rows shift and values land on the wrong label (see failure example).

### Worst edge-case tags (field F1)

| Pipeline | Worst tags |
|---|---|
| 'agentic' VLM | `discount` 0.9267 (16 docs, sign convention — see finding 1) · `creases` 0.9690 (12) · everything else ≥0.977; `faded_thermal`, `handwritten_tip`, `handwritten_note`, `low_contrast` all 1.0000 |
| OCRia-nano + parser | `long_numbers` 0.8585 (10 docs) · `handwritten_tip` 0.9080 (10) · `stamp_overlapping_total` 0.9249 (12) |
| Indra + parser | `handwritten_tip` 0.7205 (10 docs) · `faded_thermal` 0.7910 (10) · `long_numbers` 0.8038 (10) · `skew_rotation` 0.8466 (18) |

Full per-tag (all 19 perturbations × 3 rows) and per-field tables:
`leaderboard/reports/bootstrap.md` plus `leaderboard/reports/{agentic,ocria,indra}.md`
(machine-readable: same names, `.json`).

### Findings worth knowing

1. **The VLM read everything and still "failed" — on a sign convention.**
   The 'agentic' VLM row (99.34) is perfect on 11 of 12 scored fields
   (vendor, customer, doc number, dates, currency, subtotal, tax, total,
   amount paid, balance all F1 1.0000) and on all 506 line items
   (item F1 and amount accuracy 1.0000) — including faded thermal,
   handwritten tips and stamps over totals. Its only errors: 14 of 16
   discount documents returned `discount` as a **negative** number,
   faithfully transcribing the printed `-$24.20`, while the schema's ground
   truth stores discount as a positive magnitude (discount field F1 0.125).
   The OCR+parser rows score 1.000/0.968 on discount only because our parser
   takes `abs()` — a convention we knew and the VLM was never told. Lesson
   that generalizes: **state sign conventions in your extraction schema**;
   a model can transcribe perfectly and still break every downstream
   `subtotal − discount + tax` check. (We have since clarified the sign
   convention in `data/README.md`; scores above are as-run, unadjusted.)
2. **OCRia-nano + parser leads the OCR rows (96.89 vs 94.38) and is ~2.2×
   faster per document** — but the lead is entirely receipts. Indra wins
   bills outright (item F1 1.0000) and invoice line items (0.9973 vs 0.9700).
   Pick by document mix, not by the headline number.
3. **Math-check "failures" can be correct behaviour.** All 9 of OCRia's math
   failures are the intentional `tax_discrepancy` documents; it transcribed
   the non-reconciling printed totals faithfully instead of fixing them.
4. **Handwritten tips + faded thermal + skew is the killer combination for
   Indra.** Concrete example, `db-017` (receipt, faded/skewed/handwritten
   tip): Indra read the vendor as "DAKERY SONNENSCHETH", shifted the totals
   block up one row (subtotal ← tax value €41.78, tax ← total €459.60, total
   missing) and found 4 of 6 line items. OCRia got that document essentially
   perfect (vendor, doc number, date, subtotal/tax/total and the handwritten
   amount paid €528.54 all correct, 6/6 items).
5. **Weakest fields for both OCR rows:** `doc_number` (F1 0.900 OCRia / 0.899 Indra —
   single-character OCR errors in `INV-2026-NNNN` are scored as full misses)
   and `customer` (0.877 / 0.908). Currency was perfect for both (1.000);
   OCRia also scored 1.000 on subtotal and discount.
6. **Dataset quirk that caps balance recall:** on the 10 handwritten-tip
   receipts the ground truth has `balance: 0.00` but no balance line is
   printed (only the handwritten "Tip X total Y"). A faithful extractor
   cannot read a number that is not on the page, so both OCR pipelines miss
   balance there (the VLM row got balance 1.0000, i.e. it inferred 0). We report it rather than teach the parser to guess 0.

## Methodology

- **Inputs:** the 100 PNGs in `data/mini100/images/` exactly as shipped, no
  preprocessing, no upscaling, each engine's defaults. Indra ran in OCR mode
  (never a PDF text layer — inputs are images anyway), math-to-LaTeX on,
  4 ONNX threads. OCRia ran via LiteParse with `ocr_backend="ocria-nano"`,
  markdown output, library-default workers.
- **Structured extraction layer:** neither engine emits the grader schema, so
  both feed the same transparent regex/heuristic parser,
  `leaderboard/extract.py` (label-based header/totals extraction, table-row
  and plain-line item parsing, US/EU/Indian number grouping, labelled
  DD/MM vs MM/DD dates). **These rows measure OCR+parser pipelines, not pure
  models.** A VLM emitting JSON directly bypasses the parser and should say
  so in its row notes. Parser rules and known bottlenecks are documented in
  the `extract.py` docstring.
- **VLM row:** each PNG sent once to the ValidOps AI gateway combo model
  `agentic` (the only gateway model used, per maker rule) with a fixed custom
  prompt (`leaderboard/run_agentic.py`: schema, transcribe-don't-recompute,
  labelled date formats, EU/Indian number formats, nulls for absent fields),
  `stream: false`, temperature 0, up to 3 attempts on timeout/5xx/parse
  failure. Result: 100/100 predictions, all on attempt 1, no failures;
  served model, latency and token usage recorded per document in
  `leaderboard/timings_agentic.json` and `leaderboard/raw/agentic/`.
  A combo/router model can change what serves it — the served-model names
  above are part of the row's identity, and re-runs may differ.
- **Scoring:** `grader.py` against `data/mini100/ground_truth/`, 100/100
  predictions found for all three pipelines, no missing/extra documents.
- **Text-level check:** `leaderboard/text_metrics.py` numeric token recall
  (above) confirms the grader gap is mostly OCR reading on receipts, not
  parser loss: OCRia 0.9738 vs Indra 0.9647 overall; on receipts alone
  0.9175 vs 0.8985, while bills/invoices are ≥0.99 for both.

## Reproduce it

```bash
# 1. OCR (separate venvs; versions pinned)
python3 -m venv .venv-ocria && .venv-ocria/bin/pip install liteparse==2.26.0
.venv-ocria/bin/lit models pull ocria-nano
python3 -m venv .venv-indra && .venv-indra/bin/pip install indra-ocr==1.3.1

# 2. Run each engine on mini-100 (writes leaderboard/raw/<model>/ + timings)
.venv-ocria/bin/python leaderboard/run_ocria.py leaderboard/manifest_runner.json leaderboard
.venv-indra/bin/python leaderboard/run_indra.py leaderboard/manifest_runner.json leaderboard

# 3. Shared structured-extraction parser
python3 leaderboard/extract.py --raw leaderboard/raw/ocria --out leaderboard/predictions/ocria
python3 leaderboard/extract.py --raw leaderboard/raw/indra --out leaderboard/predictions/indra

# 4. Grade
python3 grader.py --pred leaderboard/predictions/ocria --gt data/mini100/ground_truth \
    --out leaderboard/reports/ocria.json --md leaderboard/reports/ocria.md
python3 grader.py --pred leaderboard/predictions/indra --gt data/mini100/ground_truth \
    --out leaderboard/reports/indra.json --md leaderboard/reports/indra.md

# 5. Optional text-level metric + bootstrap CIs
python3 leaderboard/text_metrics.py
python3 leaderboard/bootstrap.py   # paired 95% CIs, all rows

# 6. VLM row (OpenAI-compatible gateway via GATEWAY_BASE_URL/GATEWAY_API_KEY;
#    combo model 'agentic' only)
python3 leaderboard/run_agentic.py
python3 grader.py --pred leaderboard/predictions/agentic \
    --gt data/mini100/ground_truth \
    --out leaderboard/reports/agentic.json --md leaderboard/reports/agentic.md
```

Saved artifacts: `leaderboard/raw/{ocria,indra}/db-*.md`, `leaderboard/raw/agentic/db-*.json`
(served model + raw reply per doc), `leaderboard/predictions/<model>/db-*.json`,
`leaderboard/reports/<model>.{json,md}`, `leaderboard/timings_<model>.json`,
run logs `leaderboard/run_<model>.log`.

## Submit your model / pipeline

1. Run your system on `data/mini100/images/` (any method: OCR+parser, VLM
   direct JSON, hosted API — disclose which, plus model name/version and run
   date).
2. Emit one JSON per document, `<doc_id>.json`, in the ground-truth schema
   (see `data/README.md`). Partial predictions are allowed; missing fields
   count as false negatives, so emit `null`/omit rather than guessing.
   Transcribe printed values — do not recompute totals.
3. Grade yourself:
   `python3 grader.py --pred your_predictions/ --gt data/mini100/ground_truth --out report.json --md report.md`
4. Send the predictions directory + report + model/version/date/hardware
   notes for inclusion. Rows are only added from predictions we can re-grade;
   numbers without predictions do not get listed.

## Limitations — read before quoting

- **Synthetic set.** 100 generated documents, one generator, a handful of
  layouts. Scores will not transfer directly to real-world scans; the
  mini-set is for development and regression-testing. The paid holdout pack
  exists precisely because a public set gets absorbed into training data.
- **Parser bottleneck.** Both rows share our regex parser. Reading-order or
  label errors in OCR output lose fields even when the number was read
  (numeric recall shows the headroom). A better parser — or a VLM emitting
  JSON — could move either score; that is a pipeline result, not a pure
  model ranking.
- **Small n.** 100 documents; per-tag slices are 9–22 documents. Bootstrap
  95% CIs are in the table; treat differences whose paired CI includes 0 as
  noise. The receipt gap (≈12 field-F1 points) is well outside that.
- **VLM row caveats.** One prompt, one run, temperature 0, hosted combo model
  whose served backend can change; latency is API latency, not comparable to
  local CPU OCR. It also had the schema in its prompt (the OCR rows' parser
  encodes the same schema knowledge in code) — that is the honest comparison:
  pipeline vs pipeline.
- **Licences.** Indra and OCRia model weights are under modified OpenRAIL-M
  terms — check the respective licences before commercial use of the
  weights. DocBench mini-set data is CC BY 4.0 and the grader is MIT
  (see `LICENSE-FREE-SET.md`); that covers our data/code, not their weights.
- **One configuration each.** Defaults only; no tuning, no preprocessing, no
  ensembling, single run (both OCR engines are deterministic, so re-runs
  should reproduce exactly on the same versions/hardware class; the VLM row
  may not).
