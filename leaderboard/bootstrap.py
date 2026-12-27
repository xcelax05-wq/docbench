#!/usr/bin/env python3
"""Bootstrap 95% CIs for DocBench leaderboard rows (paired doc resampling).
Resamples the 100 mini-set documents with replacement (same resample for every
model), recomputes grader overall score, reports percentile CIs + pairwise
difference CIs. Seed fixed for reproducibility. Stdlib only.
Usage: python3 leaderboard/bootstrap.py [model ...]  (default ocria indra agentic)
Writes leaderboard/reports/bootstrap.json + .md
"""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GT = os.path.join(ROOT, "data/mini100/ground_truth")
N_BOOT, SEED = 10000, 20261227

def overall(per_doc, ids):
    s = grader.score_group(ids, per_doc)
    return 100 * (0.50*s["field_micro"]["f1"] + 0.35*s["line_items"]["f1"]
                  + 0.15*s["line_items"]["amount_accuracy"])

def pct(sorted_vals, q):
    return sorted_vals[min(len(sorted_vals)-1, max(0, int(q*len(sorted_vals))))]

def main():
    models = sys.argv[1:] or ["ocria", "indra", "agentic"]
    reports, per_docs = {}, {}
    for m in models:
        r = grader.grade(os.path.join(ROOT, "leaderboard/predictions", m), GT)
        reports[m], per_docs[m] = r, r["per_doc"]
        print(m, "point", r["overall_score"], "preds", r["predictions_found"])
    ids = sorted(next(iter(per_docs.values())).keys())
    rng = random.Random(SEED)
    boot = {m: [] for m in models}
    for _ in range(N_BOOT):
        sample = [rng.choice(ids) for _ in ids]
        for m in models:
            boot[m].append(overall(per_docs[m], sample))
    out = {"n_docs": len(ids), "n_bootstrap": N_BOOT, "seed": SEED,
           "method": "paired percentile bootstrap over documents (same resample all models)",
           "models": {}, "pairwise": {}}
    for m in models:
        vals = sorted(boot[m])
        out["models"][m] = {"overall": reports[m]["overall_score"],
                            "ci95": [round(pct(vals, .025), 2), round(pct(vals, .975), 2)],
                            "field_f1": reports[m]["overall"]["field_micro"]["f1"],
                            "item_f1": reports[m]["overall"]["line_items"]["f1"],
                            "amount_acc": reports[m]["overall"]["line_items"]["amount_accuracy"],
                            "math_pass": reports[m]["prediction_math_check"],
                            "by_category": {c: {"field_f1": v["field_micro"]["f1"],
                                                "item_f1": v["line_items"]["f1"],
                                                "amount_acc": v["line_items"]["amount_accuracy"]}
                                            for c, v in reports[m]["by_category"].items()},
                            "by_edge_tag": reports[m]["by_edge_tag"]}
    for i, a in enumerate(models):
        for b in models[i+1:]:
            diffs = sorted(x-y for x, y in zip(boot[a], boot[b]))
            out["pairwise"][f"{a} - {b}"] = {
                "diff": round(reports[a]["overall_score"]-reports[b]["overall_score"], 2),
                "ci95": [round(pct(diffs, .025), 2), round(pct(diffs, .975), 2)],
                "p_a_gt_b": round(sum(1 for d in diffs if d > 0)/len(diffs), 4)}
    os.makedirs(os.path.join(ROOT, "leaderboard/reports"), exist_ok=True)
    json.dump(out, open(os.path.join(ROOT, "leaderboard/reports/bootstrap.json"), "w"), indent=1)
    lines = ["# Bootstrap 95% CIs — DocBench mini-100 leaderboard", "",
             f"Paired percentile bootstrap over documents, {N_BOOT} resamples, seed {SEED}. "
             "Same resampled document set for every model, so pairwise differences are paired.", "",
             "| Model | Overall | 95% CI |", "|---|---|---|"]
    for m in models:
        d = out["models"][m]
        lines.append(f"| {m} | {d['overall']} | [{d['ci95'][0]}, {d['ci95'][1]}] |")
    lines += ["", "| Pairwise difference | Diff | 95% CI | P(first > second) |", "|---|---|---|---|"]
    for k, v in out["pairwise"].items():
        lines.append(f"| {k} | {v['diff']:+} | [{v['ci95'][0]:+}, {v['ci95'][1]:+}] | {v['p_a_gt_b']} |")
    lines += ["", "Per-perturbation (edge-tag) field F1:", "",
              "| Tag | Docs | " + " | ".join(models) + " |",
              "|---|---|" + "---|"*len(models)]
    tags = sorted(next(iter(reports.values()))["by_edge_tag"].keys())
    for t in tags:
        row = [t, str(reports[models[0]]["by_edge_tag"][t]["docs"])]
        row += [f"{reports[m]['by_edge_tag'][t]['field_f1']:.4f}" for m in models]
        lines.append("| " + " | ".join(row) + " |")
    open(os.path.join(ROOT, "leaderboard/reports/bootstrap.md"), "w").write("\n".join(lines)+"\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
