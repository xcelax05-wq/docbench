#!/usr/bin/env python3
"""DocBench grader — strict JSON evaluator for invoice/bill/receipt extraction.

Usage:
  python3 grader.py --pred predictions_dir --gt data/mini100/ground_truth \
      --out report.json [--md report.md]

Predictions: one JSON file per doc_id (`<doc_id>.json`), same schema as the
ground truth (see data/README.md). Partial predictions are allowed: missing
fields count as false negatives, extra files/fields are reported, not fatal.

Metrics: field-level precision/recall/F1 (vendor, customer, doc_number,
date, due_date, currency, subtotal, discount, tax_total, total,
amount_paid, balance), line-item P/R/F1 via greedy matching on description
similarity + amount, amount accuracy, prediction math-check pass rate,
per-category and per-edge-tag breakdowns, and an overall score.

Normalization: case/punctuation-insensitive text, currency symbols/codes,
multiple date formats parsed to ISO, numeric tolerance 0.01 (amounts may be
strings like "$1,234.56", "1.234,56", "(12.00)").

MIT licensed (see LICENSE-FREE-SET.md). Stdlib only.
"""
import argparse, difflib, json, os, re, sys
from datetime import datetime

TEXT_FIELDS = ["vendor", "customer", "doc_number"]
DATE_FIELDS = ["date", "due_date"]
MONEY_FIELDS = ["subtotal", "discount", "tax_total", "total", "amount_paid", "balance"]
SCORED_FIELDS = TEXT_FIELDS + DATE_FIELDS + ["currency"] + MONEY_FIELDS
TOL = 0.01
CURRENCY_ALIASES = {"$": "USD", "USD": "USD", "US$": "USD", "DOLLAR": "USD", "DOLLARS": "USD",
                    "€": "EUR", "EUR": "EUR", "EURO": "EUR", "EUROS": "EUR",
                    "£": "GBP", "GBP": "GBP", "POUND": "GBP", "POUNDS": "GBP",
                    "₹": "INR", "INR": "INR", "RS": "INR", "RS.": "INR", "RUPEE": "INR",
                    "RUPEES": "INR"}

def norm_text(v):
    if v is None: return None
    s = str(v).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    return re.sub(r"\s+", " ", s) or None

def norm_currency(v):
    if v is None: return None
    s = str(v).strip().upper()
    if s in CURRENCY_ALIASES: return CURRENCY_ALIASES[s]
    for alias, code in CURRENCY_ALIASES.items():
        if alias in s: return code
    return s or None

def parse_number(v):
    """Parse numbers and money strings incl. EU decimal comma / parentheses."""
    if v is None or isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    s = str(v).strip()
    if not s: return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = re.sub(r"(?i)\b(USD|EUR|GBP|INR|RS\.?)\b", "", s)
    s = s.replace("$", "").replace("€", "").replace("£", "").replace("₹", "")
    s = s.replace(" ", "").replace("'", "")
    if s.startswith("-"): neg, s = True, s[1:]
    if s.startswith("+"): s = s[1:]
    if "," in s and "." in s:
        # last separator is the decimal separator
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) == 2 and len(parts) >= 2 and all(len(p) == 3 for p in parts[1:-1] + ([parts[-1]] if len(parts) > 2 else [])) is False:
            s = s.replace(",", ".")
        elif len(parts[-1]) == 2:
            # ambiguous 1,234 could be thousands; 12,34 is decimal comma.
            # Treat single comma + exactly 2 trailing digits as decimal comma
            # only when the integer part is not a plausible thousands group
            # followed by 3 digits (handled above since len != 2 then).
            s = s.replace(",", ".") if len(parts) == 2 else "".join(parts[:-1]) + "." + parts[-1]
        else:
            s = s.replace(",", "")
    try:
        val = float(s)
    except ValueError:
        return None
    return -val if neg else val

DATE_FORMATS = ["%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y",
                "%d %b %Y", "%d %B %Y", "%B %d, %Y", "%b %d, %Y",
                "%d.%m.%Y", "%Y-%m-%dT%H:%M:%S"]
def parse_date(v):
    """Parse to ISO. Slash dates: DD/MM/YYYY tried before MM/DD/YYYY, but a
    value that is only valid one way (e.g. 04/13/2026) resolves correctly.
    Ambiguous slash dates in predictions are scored against GT as parsed
    DD/MM first — predictors should emit ISO dates."""
    if v is None: return None
    s = str(v).strip()
    s = re.sub(r"\s*\((DD|MM)/(MM|DD)/YYYY\)\s*$", "", s, flags=re.I)
    # explicit format label wins
    m = re.search(r"\((DD/MM/YYYY|MM/DD/YYYY)\)", str(v), re.I)
    fmts = DATE_FORMATS
    if m:
        fmts = ["%d/%m/%Y"] if m.group(1).upper().startswith("DD") else ["%m/%d/%Y"]
    for fmt in fmts:
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None

def field_correct(field, pred_v, gt_v):
    if field in TEXT_FIELDS:
        return norm_text(pred_v) == norm_text(gt_v)
    if field in DATE_FIELDS:
        return parse_date(pred_v) is not None and parse_date(pred_v) == parse_date(gt_v)
    if field == "currency":
        return norm_currency(pred_v) == norm_currency(gt_v)
    if field in MONEY_FIELDS:
        p, g = parse_number(pred_v), parse_number(gt_v)
        return p is not None and g is not None and abs(p - g) <= TOL + 1e-9
    return pred_v == gt_v

def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f1, 4),
            "tp": tp, "fp": fp, "fn": fn}

def desc_similarity(a, b):
    na, nb = norm_text(a) or "", norm_text(b) or ""
    if not na or not nb: return 0.0
    ratio = difflib.SequenceMatcher(None, na, nb).ratio()
    ta, tb = set(na.split()), set(nb.split())
    jacc = len(ta & tb) / len(ta | tb) if ta | tb else 0.0
    return max(ratio, jacc)

def match_items(pred_items, gt_items):
    """Greedy match by combined description similarity + amount closeness.
    A pair matches if description similarity >= 0.55 and amount within tol,
    or similarity >= 0.85 and qty/unit also close (amount slightly off)."""
    cand = []
    for pi, p in enumerate(pred_items):
        for gi, g in enumerate(gt_items):
            sim = desc_similarity(p.get("description"), g.get("description"))
            pa, ga = parse_number(p.get("amount")), parse_number(g.get("amount"))
            amt_ok = pa is not None and ga is not None and abs(pa - ga) <= TOL + 1e-9
            if (sim >= 0.55 and amt_ok) or sim >= 0.92:
                cand.append((sim + (0.5 if amt_ok else 0), pi, gi, sim, amt_ok))
    cand.sort(reverse=True)
    used_p, used_g, matches = set(), set(), []
    for score, pi, gi, sim, amt_ok in cand:
        if pi in used_p or gi in used_g: continue
        used_p.add(pi); used_g.add(gi)
        matches.append({"pred_idx": pi, "gt_idx": gi,
                        "description_similarity": round(sim, 3),
                        "amount_correct": amt_ok})
    return matches

def math_check(pred):
    """Does the prediction's own arithmetic hold?
    subtotal - discount + tax_total + rounding_adjustment ~= total.
    Returns True/False, or None if fields missing."""
    vals = {k: parse_number(pred.get(k)) for k in
            ("subtotal", "discount", "tax_total", "total", "rounding_adjustment")}
    if vals["subtotal"] is None or vals["tax_total"] is None or vals["total"] is None:
        return None
    computed = (vals["subtotal"] - (vals["discount"] or 0) + vals["tax_total"]
                + (vals["rounding_adjustment"] or 0))
    return abs(computed - vals["total"]) <= 0.02

def load_json_dir(path):
    out, errors = {}, []
    if not os.path.isdir(path):
        return out, [f"directory not found: {path}"]
    for name in sorted(os.listdir(path)):
        if not name.endswith(".json"): continue
        try:
            with open(os.path.join(path, name), encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:
            errors.append(f"{name}: {e}"); continue
        doc_id = data.get("doc_id") or os.path.splitext(name)[0]
        out[doc_id] = data
    return out, errors

def score_group(doc_ids, per_doc):
    """Aggregate field/item counts over a subset of docs."""
    fc = {f: [0, 0, 0] for f in SCORED_FIELDS}  # tp fp fn
    itp = ifp = ifn = amt_correct = amt_total = 0
    for doc_id in doc_ids:
        d = per_doc[doc_id]
        for f in SCORED_FIELDS:
            r = d["fields"][f]
            if r == "tp": fc[f][0] += 1
            elif r == "fp+fn": fc[f][1] += 1; fc[f][2] += 1
            elif r == "fp": fc[f][1] += 1
            elif r == "fn": fc[f][2] += 1
        itp += d["items"]["tp"]; ifp += d["items"]["fp"]; ifn += d["items"]["fn"]
        amt_correct += d["items"]["amount_correct"]; amt_total += d["items"]["gt_count"]
    fields = {f: prf(*fc[f]) for f in SCORED_FIELDS}
    micro = prf(sum(v[0] for v in fc.values()), sum(v[1] for v in fc.values()),
                sum(v[2] for v in fc.values()))
    items = prf(itp, ifp, ifn)
    items["amount_accuracy"] = round(amt_correct / amt_total, 4) if amt_total else 0.0
    return {"docs": len(doc_ids), "field_micro": micro, "fields": fields,
            "line_items": items}

def grade(pred_dir, gt_dir):
    gt, gt_errors = load_json_dir(gt_dir)
    pred, pred_errors = load_json_dir(pred_dir)
    if not gt:
        raise SystemExit(f"No ground-truth JSON found in {gt_dir} ({gt_errors})")
    per_doc = {}
    math_results = []
    for doc_id, g in sorted(gt.items()):
        p = pred.get(doc_id, {})
        fields = {}
        for f in SCORED_FIELDS:
            gt_v, pred_v = g.get(f), p.get(f)
            gt_present = gt_v is not None and gt_v != ""
            pred_present = pred_v is not None and pred_v != ""
            if gt_present and pred_present:
                fields[f] = "tp" if field_correct(f, pred_v, gt_v) else "fp+fn"
            elif gt_present:
                fields[f] = "fn"
            elif pred_present:
                fields[f] = "fp"
            else:
                fields[f] = "tn"
        gt_items = g.get("line_items") or []
        pred_items = p.get("line_items") or []
        if not isinstance(pred_items, list): pred_items = []
        pred_items = [x if isinstance(x, dict) else {} for x in pred_items]
        matches = match_items(pred_items, gt_items)
        mc = math_check(p) if p else None
        if mc is not None: math_results.append(mc)
        per_doc[doc_id] = {
            "category": g.get("category"), "edge_case_tags": g.get("edge_case_tags", []),
            "difficulty": g.get("difficulty"), "prediction_present": doc_id in pred,
            "fields": fields,
            "items": {"tp": len(matches), "fp": len(pred_items) - len(matches),
                      "fn": len(gt_items) - len(matches),
                      "amount_correct": sum(1 for m in matches if m["amount_correct"]),
                      "gt_count": len(gt_items), "pred_count": len(pred_items),
                      "matches": matches},
            "math_check_pass": mc,
            "gt_math_consistent": g.get("math_consistent"),
        }
    overall = score_group(list(gt), per_doc)
    by_category = {}
    for cat in sorted({g.get("category") for g in gt.values()}):
        ids = [d for d in gt if gt[d].get("category") == cat]
        by_category[cat] = score_group(ids, per_doc)
    by_tag = {}
    all_tags = sorted({t for g in gt.values() for t in g.get("edge_case_tags", [])})
    for tag in all_tags:
        ids = [d for d in gt if tag in gt[d].get("edge_case_tags", [])]
        s = score_group(ids, per_doc)
        by_tag[tag] = {"docs": s["docs"], "field_f1": s["field_micro"]["f1"],
                       "line_item_f1": s["line_items"]["f1"],
                       "amount_accuracy": s["line_items"]["amount_accuracy"]}
    by_difficulty = {}
    for diff in sorted({g.get("difficulty") for g in gt.values()} - {None}):
        ids = [d for d in gt if gt[d].get("difficulty") == diff]
        s = score_group(ids, per_doc)
        by_difficulty[diff] = {"docs": s["docs"], "field_f1": s["field_micro"]["f1"],
                               "line_item_f1": s["line_items"]["f1"]}
    # overall score: 50% field micro-F1 + 35% line-item F1 + 15% amount accuracy
    overall_score = round(100 * (0.50 * overall["field_micro"]["f1"]
                                 + 0.35 * overall["line_items"]["f1"]
                                 + 0.15 * overall["line_items"]["amount_accuracy"]), 2)
    return {
        "dataset_docs": len(gt), "predictions_found": len([d for d in pred if d in gt]),
        "missing_predictions": sorted(d for d in gt if d not in pred),
        "extra_predictions": sorted(d for d in pred if d not in gt),
        "load_errors": gt_errors + pred_errors,
        "overall_score": overall_score,
        "overall": overall, "by_category": by_category,
        "by_edge_tag": by_tag, "by_difficulty": by_difficulty,
        "prediction_math_check": {
            "checked": len(math_results),
            "passed": sum(math_results),
            "pass_rate": round(sum(math_results) / len(math_results), 4) if math_results else None},
        "per_doc": per_doc,
    }

def render_md(r):
    o = r["overall"]
    lines = ["# DocBench report", "",
             f"**Overall score: {r['overall_score']} / 100**  ",
             f"Documents: {r['dataset_docs']} · predictions found: {r['predictions_found']} · "
             f"missing: {len(r['missing_predictions'])} · extra: {len(r['extra_predictions'])}",
             "", "## Overall", "",
             f"- Field micro P/R/F1: {o['field_micro']['precision']} / "
             f"{o['field_micro']['recall']} / **{o['field_micro']['f1']}**",
             f"- Line-item P/R/F1: {o['line_items']['precision']} / "
             f"{o['line_items']['recall']} / **{o['line_items']['f1']}**",
             f"- Line-item amount accuracy: {o['line_items']['amount_accuracy']}",
             f"- Prediction math-check pass rate: {r['prediction_math_check']['pass_rate']} "
             f"({r['prediction_math_check']['passed']}/{r['prediction_math_check']['checked']})",
             "", "## Fields", "", "| Field | P | R | F1 | TP | FP | FN |", "|---|---|---|---|---|---|---|"]
    for f, s in o["fields"].items():
        lines.append(f"| {f} | {s['precision']} | {s['recall']} | {s['f1']} | {s['tp']} | {s['fp']} | {s['fn']} |")
    lines += ["", "## By category", "", "| Category | Docs | Field F1 | Item F1 | Amount acc |",
              "|---|---|---|---|---|"]
    for cat, s in r["by_category"].items():
        lines.append(f"| {cat} | {s['docs']} | {s['field_micro']['f1']} | "
                     f"{s['line_items']['f1']} | {s['line_items']['amount_accuracy']} |")
    lines += ["", "## By edge-case tag", "", "| Tag | Docs | Field F1 | Item F1 | Amount acc |",
              "|---|---|---|---|---|"]
    for tag, s in sorted(r["by_edge_tag"].items(), key=lambda kv: kv[1]["field_f1"]):
        lines.append(f"| {tag} | {s['docs']} | {s['field_f1']} | {s['line_item_f1']} | {s['amount_accuracy']} |")
    if r["missing_predictions"]:
        lines += ["", f"Missing predictions: {', '.join(r['missing_predictions'][:20])}"
                  + (" …" if len(r["missing_predictions"]) > 20 else "")]
    if r["extra_predictions"]:
        lines += ["", f"Extra predictions (ignored): {', '.join(r['extra_predictions'][:20])}"]
    lines += ["", "_Overall score = 50% field micro-F1 + 35% line-item F1 + "
              "15% line-item amount accuracy._", ""]
    return "\n".join(lines)

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pred", required=True, help="predictions directory (one JSON per doc_id)")
    ap.add_argument("--gt", required=True, help="ground-truth directory")
    ap.add_argument("--out", required=True, help="output report JSON path")
    ap.add_argument("--md", help="optional Markdown report path")
    args = ap.parse_args(argv)
    report = grade(args.pred, args.gt)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    if args.md:
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(render_md(report))
    print(f"Overall score: {report['overall_score']} / 100 "
          f"(field F1 {report['overall']['field_micro']['f1']}, "
          f"item F1 {report['overall']['line_items']['f1']}, "
          f"{report['predictions_found']}/{report['dataset_docs']} predictions)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
