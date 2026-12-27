#!/usr/bin/env python3
"""Text-level metric for DocBench leaderboard: numeric token recall.

For each model, take every ground-truth money value (subtotal, discount,
tax_total, total, amount_paid, balance, and each line item's unit_price and
amount) and check whether that value appears anywhere in the raw OCR text
for the same document (numbers parsed with US/EU/Indian grouping, tolerance
0.01, multiset-aware: a value needed twice must appear twice).

This isolates OCR reading from the structured parser: high numeric recall
with a low grader score means the parser/reading-order is the bottleneck;
low recall means the OCR itself missed the numbers.

Usage: python3 text_metrics.py [--gt ../data/mini100/ground_truth]
Writes reports/text_metrics.json and prints a table. Stdlib only.
"""
import argparse, json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract import parse_number  # noqa: E402

NUM_RE = re.compile(r"-?\d[\d.,]*\d|-?\d")

def raw_numbers(text):
    vals = []
    for m in NUM_RE.finditer(text):
        v = parse_number(m.group(0))
        if v is not None:
            vals.append(round(v, 2))
    return Counter(vals)

def gt_values(gt):
    vals = []
    for f in ("subtotal", "discount", "tax_total", "total",
              "amount_paid", "balance"):
        if gt.get(f) is not None:
            vals.append(round(float(gt[f]), 2))
    for it in gt.get("line_items") or []:
        for f in ("unit_price", "amount"):
            if it.get(f) is not None:
                vals.append(round(float(it[f]), 2))
    return vals

def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gt", default=os.path.join(
        here, "..", "data", "mini100", "ground_truth"))
    ap.add_argument("--raw-root", default=os.path.join(here, "raw"))
    ap.add_argument("--out", default=os.path.join(
        here, "reports", "text_metrics.json"))
    args = ap.parse_args(argv)

    gts = {}
    for name in sorted(os.listdir(args.gt)):
        if name.endswith(".json"):
            with open(os.path.join(args.gt, name), encoding="utf-8") as fh:
                g = json.load(fh)
            gts[g["doc_id"]] = g

    results = {}
    for model in sorted(os.listdir(args.raw_root)):
        raw_dir = os.path.join(args.raw_root, model)
        if not os.path.isdir(raw_dir):
            continue
        hit = total = docs = 0
        per_cat = {}
        for doc_id, gt in sorted(gts.items()):
            path = next((os.path.join(raw_dir, doc_id + ext)
                         for ext in (".md", ".txt")
                         if os.path.exists(os.path.join(raw_dir, doc_id + ext))),
                        None)
            if not path:
                continue
            docs += 1
            with open(path, encoding="utf-8", errors="replace") as fh:
                have = raw_numbers(fh.read())
            need = gt_values(gt)
            h = 0
            for v in need:
                # tolerance: exact rounded match, else any value within 0.01
                if have.get(v, 0) > 0:
                    have[v] -= 1
                    h += 1
                else:
                    near = next((k for k, c in have.items()
                                 if c > 0 and abs(k - v) <= 0.011), None)
                    if near is not None:
                        have[near] -= 1
                        h += 1
            hit += h
            total += len(need)
            c = per_cat.setdefault(gt.get("category"), [0, 0])
            c[0] += h
            c[1] += len(need)
        results[model] = {
            "docs": docs,
            "numeric_values_total": total,
            "numeric_values_found": hit,
            "numeric_token_recall": round(hit / total, 4) if total else None,
            "by_category": {k: round(v[0] / v[1], 4) if v[1] else None
                            for k, v in sorted(per_cat.items())},
        }
        r = results[model]
        print(f"{model}: numeric token recall {r['numeric_token_recall']} "
              f"({hit}/{total}, {docs} docs) {r['by_category']}")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(results, fh, indent=2)
    print(f"-> {args.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
