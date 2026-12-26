#!/usr/bin/env python3
"""Unit sanity checks: dataset integrity + grader normalization/matching.
Run: python3 -m unittest discover tests  (from docbench/)"""
import json, os, sys, unittest
from collections import Counter
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, ROOT)
import grader  # noqa: E402
from PIL import Image  # noqa: E402

GT_DIR = os.path.join(ROOT, "data", "mini100", "ground_truth")
IMG_DIR = os.path.join(ROOT, "data", "mini100", "images")

def load_gt():
    out = {}
    for name in sorted(os.listdir(GT_DIR)):
        if name.endswith(".json"):
            with open(os.path.join(GT_DIR, name)) as fh:
                d = json.load(fh)
            out[d["doc_id"]] = d
    return out

class TestDataset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gt = load_gt()

    def test_counts(self):
        self.assertEqual(len(self.gt), 100)
        self.assertEqual(Counter(d["category"] for d in self.gt.values()),
                         {"invoice": 40, "bill": 30, "receipt": 30})
        self.assertEqual(len([f for f in os.listdir(IMG_DIR) if f.endswith(".png")]), 100)

    def test_images_open_and_match_ids(self):
        for doc_id in self.gt:
            path = os.path.join(IMG_DIR, doc_id + ".png")
            with Image.open(path) as im:
                im.verify()
            with Image.open(path) as im:
                self.assertGreaterEqual(im.width, 700)
                self.assertGreaterEqual(im.height, 900)

    def test_arithmetic(self):
        for d in self.gt.values():
            items_sum = sum(Decimal(str(i["amount"])) for i in d["line_items"])
            self.assertAlmostEqual(float(items_sum), d["subtotal"], places=2, msg=d["doc_id"])
            for i in d["line_items"]:
                self.assertAlmostEqual(i["qty"] * i["unit_price"], i["amount"],
                                       delta=0.011, msg=d["doc_id"])
            computed = (d["subtotal"] - (d["discount"] or 0) + d["tax_total"]
                        + d["rounding_adjustment"])
            if d["math_consistent"]:
                self.assertAlmostEqual(computed, d["total"], delta=0.011, msg=d["doc_id"])
                self.assertEqual(d["discrepancy_amount"], 0)
            else:
                self.assertIn("tax_discrepancy", d["edge_case_tags"])
                self.assertAlmostEqual(d["total"] - computed,
                                       d["discrepancy_amount"], delta=0.011, msg=d["doc_id"])
            if d["category"] == "receipt":
                self.assertEqual(d["balance"], 0)
                self.assertAlmostEqual(d["amount_paid"],
                                       d["total"] + (d["handwritten_tip"] or 0),
                                       delta=0.011, msg=d["doc_id"])
            else:
                self.assertAlmostEqual(d["balance"], d["total"] - d["amount_paid"],
                                       delta=0.011, msg=d["doc_id"])

    def test_tag_and_currency_coverage(self):
        tags = Counter(t for d in self.gt.values() for t in d["edge_case_tags"])
        for tag in ["faded_thermal", "skew_rotation", "stamp_overlapping_total",
                    "handwritten_tip", "handwritten_note", "handwritten_signature",
                    "multi_currency", "tax_discrepancy", "split_table", "low_contrast",
                    "creases", "noise_blur_jpeg", "similar_vendor_names",
                    "date_format_trap", "discount", "rounding", "negative_credit_line",
                    "duplicate_line_items", "long_numbers"]:
            self.assertGreaterEqual(tags[tag], 8, tag)
        self.assertEqual(set(d["currency"] for d in self.gt.values()),
                         {"USD", "EUR", "GBP", "INR"})

    def test_manifest(self):
        with open(os.path.join(ROOT, "data", "mini100", "manifest.json")) as fh:
            m = json.load(fh)
        self.assertEqual(m["count"], 100)
        self.assertEqual(m["seed"], 20261225)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "data", "mini100", "manifest.csv")))

class TestGraderNormalization(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(grader.parse_number("$1,234.56"), 1234.56)
        self.assertEqual(grader.parse_number("1.234,56"), 1234.56)
        self.assertEqual(grader.parse_number("€1.234,56"), 1234.56)
        self.assertEqual(grader.parse_number("(12.00)"), -12.00)
        self.assertEqual(grader.parse_number("-₹1,23,456.78"), -123456.78)
        self.assertEqual(grader.parse_number("12,34"), 12.34)
        self.assertIsNone(grader.parse_number("abc"))
        self.assertIsNone(grader.parse_number(None))

    def test_dates(self):
        self.assertEqual(grader.parse_date("2026-04-03"), "2026-04-03")
        self.assertEqual(grader.parse_date("03/04/2026 (DD/MM/YYYY)"), "2026-04-03")
        self.assertEqual(grader.parse_date("04/03/2026 (MM/DD/YYYY)"), "2026-04-03")
        self.assertEqual(grader.parse_date("3 Apr 2026"), "2026-04-03")
        self.assertEqual(grader.parse_date("April 3, 2026"), "2026-04-03")
        self.assertEqual(grader.parse_date("04/13/2026"), "2026-04-13")  # only valid as MM/DD

    def test_currency_and_text(self):
        self.assertEqual(grader.norm_currency("€"), "EUR")
        self.assertEqual(grader.norm_currency("Rs."), "INR")
        self.assertEqual(grader.norm_currency("usd"), "USD")
        self.assertTrue(grader.field_correct("vendor", "ACME  Supplies, Inc.",
                                             "Acme Supplies Inc"))
        self.assertFalse(grader.field_correct("vendor", "Acme Supply Inc",
                                              "Acme Supplies Inc"))

    def test_item_matching_duplicates(self):
        gt = [{"description": "Coffee", "qty": 1, "unit_price": 4.0, "amount": 4.0},
              {"description": "Coffee", "qty": 1, "unit_price": 4.0, "amount": 4.0},
              {"description": "Cake", "qty": 1, "unit_price": 6.0, "amount": 6.0}]
        pred = [dict(gt[0]), dict(gt[2])]
        matches = grader.match_items(pred, gt)
        self.assertEqual(len(matches), 2)  # one duplicate coffee left unmatched

    def test_math_check(self):
        self.assertTrue(grader.math_check(
            {"subtotal": 100, "discount": 10, "tax_total": 18, "total": 108}))
        self.assertFalse(grader.math_check(
            {"subtotal": 100, "discount": None, "tax_total": 18, "total": 999}))
        self.assertIsNone(grader.math_check({"subtotal": 100}))

    def test_grade_perfect_subset_and_robustness(self):
        report = grader.grade(os.path.join(ROOT, "examples", "predictions_perfect"), GT_DIR)
        self.assertEqual(report["predictions_found"], 20)
        self.assertEqual(len(report["missing_predictions"]), 80)
        # every predicted field/item correct -> precision 1.0
        self.assertEqual(report["overall"]["field_micro"]["precision"], 1.0)
        self.assertEqual(report["overall"]["line_items"]["precision"], 1.0)
        degraded = grader.grade(os.path.join(ROOT, "examples", "predictions_degraded"), GT_DIR)
        self.assertEqual(degraded["extra_predictions"], ["db-999"])
        self.assertLess(degraded["overall_score"], report["overall_score"])

if __name__ == "__main__":
    unittest.main()
