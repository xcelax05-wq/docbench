#!/usr/bin/env python3
"""Build example predictions: perfect copy of a 20-doc subset + degraded
version of the same subset (deterministic corruptions, 1 file dropped,
1 extra bogus file) to demonstrate grader robustness."""
import json, os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
GT = os.path.join(HERE, "..", "data", "mini100", "ground_truth")
SYM = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹"}

def main():
    ids = sorted(f[:-5] for f in os.listdir(GT) if f.endswith(".json"))[::5]
    assert len(ids) == 20, ids
    for name in ("predictions_perfect", "predictions_degraded"):
        d = os.path.join(HERE, name)
        shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n, doc_id in enumerate(ids):
        with open(os.path.join(GT, doc_id + ".json")) as fh:
            gt = json.load(fh)
        with open(os.path.join(HERE, "predictions_perfect", doc_id + ".json"), "w") as fh:
            json.dump(gt, fh, indent=2, ensure_ascii=False)
        p = json.loads(json.dumps(gt))
        # deterministic degradations
        if n % 4 == 0:
            p.pop("customer", None)                      # missing field
        if n % 5 == 1:
            p["vendor"] = p["vendor"].replace("Ltd", "Limited").replace("Inc", "Incorporated")
        if n % 3 == 0 and p.get("line_items"):
            p["line_items"] = p["line_items"][:-1]       # dropped line item
        if n % 4 == 2:
            p["total"] = round(p["total"] * 1.1, 2)      # wrong total
        if n % 6 == 3:
            # "helpfully recompute" the total — wrong on tax_discrepancy docs,
            # and breaks the printed-truth rule generally
            p["total"] = round(p["subtotal"] - (p["discount"] or 0) + p["tax_total"], 2)
        if n % 2 == 0:
            p["currency"] = SYM[p["currency"]]           # symbol, should normalize
            p["subtotal"] = f"{SYM[gt['currency']]}{p['subtotal']:,.2f}"  # money string
        if n % 7 == 4 and p.get("date"):
            y, m, dd = p["date"].split("-")
            p["date"] = f"{dd}/{m}/{y}"                  # slash date, DD/MM
        if n == 19:
            continue                                     # one missing prediction file
        with open(os.path.join(HERE, "predictions_degraded", doc_id + ".json"), "w") as fh:
            json.dump(p, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(HERE, "predictions_degraded", "db-999.json"), "w") as fh:
        json.dump({"doc_id": "db-999", "vendor": "Bogus Extra Prediction"}, fh, indent=2)
    print(f"perfect: 20 files, degraded: 19 files + 1 extra (subset {ids[0]}..{ids[-1]})")

if __name__ == "__main__":
    main()
