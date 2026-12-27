#!/usr/bin/env python3
"""DocBench leaderboard structured-extraction layer (OCR text -> grader JSON).

This is a transparent regex/heuristic parser. It is deliberately the SAME
parser for every OCR engine on the leaderboard, so leaderboard rows measure
an OCR+parser pipeline, not a pure model. A VLM that emits JSON directly
would bypass this layer entirely (and should say so in its row notes).

What it does, in order:
  1. Normalises OCR markdown/HTML tables to pipe-separated text lines
     (Indra and OCRia both emit HTML <table> rows; plain-text OCR emits plain
     text lines). Markdown heading/bold markers are stripped.
  2. Header fields by label: doc_number (INV/BILL/RCP-YYYY-NNNN pattern or
     "(Invoice|Bill|Receipt) no:" label), Date:/Due date: (ISO, labelled
     DD/MM/YYYY or MM/DD/YYYY, "12 Jan 2026", "January 12, 2026"),
     Currency: code, else Total (CODE), else most frequent currency symbol.
  3. Vendor = first non-title, non-meta line. Customer = value after
     "Billed to:" / "Account holder:" / "Customer:" (same line or next).
  4. Money fields by label (Subtotal, Discount, Sales tax/VAT/GST/Tax,
     Rounding adjustment, Total, Amount paid, Balance due/Balance,
     AMOUNT DUE as balance fallback): last money token on the labelled
     line, or a money-only next line. Percent tokens are never money.
     Discount is stored positive (printed as a negative). Handwritten-tip
     receipts: a "Tip X total Y" line sets amount_paid = Y.
  5. Line items: table rows (desc | qty | unit | amount, or desc | amount)
     and plain lines ending in "qty unit amount" or a single amount
     (receipt style, qty=1), with receipt "qty x unit" continuation lines
     attached to the previous item and wrapped description lines appended
     to the previous item. Item parsing stops at the totals block.
     Identical duplicate rows are kept (they can both be real).

Known parser bottlenecks (documented, not hidden): reading-order errors in
the OCR output move fields out of label reach; wrapped descriptions and
merged columns break row parsing; a mis-OCR'd label ("Subtota1") loses the
field even if the number was read perfectly. Numbers are parsed with
US (1,234.56), EU (1.234,56) and Indian (1,23,456.78) grouping support.

Usage:
  python3 extract.py --raw raw/<model> --out predictions/<model>
  python3 extract.py --file raw/indra/db-001.md --doc-id db-001   # print JSON
Stdlib only.
"""
import argparse, html, json, os, re, sys
from collections import Counter
from datetime import datetime

# ---------------------------------------------------------------- numbers --
MONEY_RE = re.compile(
    r"(?<![\w.,])\(?-?\s*[$€£₹]?\s*-?\d[\d.,]*\d\)?%?|(?<![\w.,])\(?-?\s*[$€£₹]\s*-?\d\)?%?")
PLAIN_NUM_RE = re.compile(r"^-?[\d][\d.,]*$")  # grouping separators allowed

def parse_number(v):
    """Parse US/EU/Indian grouped numbers and money strings to float|None."""
    if v is None:
        return None
    s = str(v).strip()
    if not s:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    s = re.sub(r"(?i)\b(USD|EUR|GBP|INR|RS\.?)\b", "", s)
    s = s.replace("$", "").replace("€", "").replace("£", "").replace("₹", "")
    s = s.replace(" ", "").replace("'", "").rstrip("%")
    if s.startswith("-"):
        neg, s = True, s[1:]
    if s.startswith("+"):
        s = s[1:]
    if "," in s and "." in s:
        if s.rfind(",") > s.rfind("."):          # 1.234,56
            s = s.replace(".", "").replace(",", ".")
        else:                                    # 1,234.56 / 1,23,456.78
            s = s.replace(",", "")
    elif "," in s:
        parts = s.split(",")
        if len(parts[-1]) == 2:                  # 1234,56 decimal comma
            s = "".join(parts[:-1]) + "." + parts[-1] if len(parts) > 2 \
                else s.replace(",", ".")
        else:
            s = s.replace(",", "")
    try:
        val = float(s)
    except ValueError:
        return None
    return -val if neg else val

def money_tokens(line):
    """Money-like tokens in a line: must carry a currency symbol or exactly
    two decimal digits; percent tokens are excluded."""
    out = []
    for m in MONEY_RE.finditer(line):
        tok = m.group(0).strip()
        if tok.endswith("%"):
            continue
        has_sym = any(c in tok for c in "$€£₹")
        dec = re.search(r"[.,](\d{2})\)?$", tok)
        if not has_sym and not dec:
            continue
        val = parse_number(tok)
        if val is not None:
            out.append((tok, val, m.start(), m.end()))
    return out

# ------------------------------------------------------------- normalise --
def normalise_lines(text):
    # HTML table rows -> "cell | cell | ..."
    def row_sub(m):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", m.group(0),
                           flags=re.S | re.I)
        cells = [re.sub(r"<[^>]+>", " ", c) for c in cells]
        return "\n" + " | ".join(html.unescape(c).strip() for c in cells) + "\n"
    text = re.sub(r"<tr[^>]*>.*?</tr>", row_sub, text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    lines = []
    for raw in text.splitlines():
        s = raw.strip().strip("#").strip()
        s = s.replace("**", "").replace("__", "")
        s = re.sub(r"^\|", "", s)
        s = re.sub(r"\|$", "", s)
        s = re.sub(r"\s+", " ", s).strip()
        if s and set(s) - set("|-= "):
            lines.append(s)
    return lines

# ------------------------------------------------------------------ dates --
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun",
     "jul", "aug", "sep", "oct", "nov", "dec"])}

def _iso(y, mo, d):
    try:
        return datetime(int(y), int(mo), int(d)).date().isoformat()
    except (ValueError, OverflowError):
        return None

def find_date(segment):
    """First date in a text segment, ISO string or None."""
    if not segment:
        return None
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", segment)
    if m:
        return _iso(*m.groups())
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b\s*"
                  r"(?:\((DD/MM/YYYY|MM/DD/YYYY)\))?", segment, re.I)
    if m:
        a, b, y, label = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        if label and label.upper().startswith("MM"):
            return _iso(y, a, b)
        if label and label.upper().startswith("DD"):
            return _iso(y, b, a)
        if a > 12 and b <= 12:
            return _iso(y, b, a)
        if b > 12 and a <= 12:
            return _iso(y, a, b)
        return _iso(y, b, a)  # ambiguous unlabelled slash date: assume DD/MM
    m = re.search(r"\b(\d{1,2})\.(\d{1,2})\.(\d{4})\b", segment)
    if m:
        return _iso(m.group(3), m.group(2), m.group(1))
    m = re.search(r"\b(\d{1,2})\s+([A-Za-z]{3,9})\.?\s+(\d{4})\b", segment)
    if m and m.group(2)[:3].lower() in MONTHS:
        return _iso(m.group(3), MONTHS[m.group(2)[:3].lower()], m.group(1))
    m = re.search(r"\b([A-Za-z]{3,9})\.?\s+(\d{1,2}),?\s+(\d{4})\b", segment)
    if m and m.group(1)[:3].lower() in MONTHS:
        return _iso(m.group(3), MONTHS[m.group(1)[:3].lower()], m.group(2))
    return None

def labelled_date(lines, label_re):
    for i, line in enumerate(lines):
        m = re.search(label_re, line, re.I)
        if m:
            seg = line[m.end():m.end() + 48]
            d = find_date(seg)
            if d:
                return d
            if i + 1 < len(lines):
                d = find_date(lines[i + 1][:48])
                if d:
                    return d
    return None

# ----------------------------------------------------------------- labels --
TITLE_RE = re.compile(r"^(invoice|statement\s*/\s*bill|bill|receipt|"
                      r"\*+\s*receipt\s*\*+)$", re.I)
META_RE = re.compile(
    r"(invoice|bill|receipt)\s*no\b|account ref|^date\b|^due date\b|"
    r"^currency\b|billed to|account holder|^customer\b|amount due|"
    r"description.*qty|items continued|^-+\s*continued", re.I)
TOTALS_LABELS = [
    ("subtotal", re.compile(r"\bsub\s*-?\s*total\b", re.I)),
    ("discount", re.compile(r"\bdiscount\b", re.I)),
    ("tax_total", re.compile(r"\b(sales tax|vat|gst|tax)\b\s*(\(|$|:|\|)", re.I)),
    ("rounding_adjustment", re.compile(r"\brounding\b", re.I)),
    ("amount_paid", re.compile(r"\bamount paid\b", re.I)),
    ("balance", re.compile(r"\bbalance(\s+due)?\b", re.I)),
]
TOTAL_RE = re.compile(r"(?<![a-z])total\s*(\((USD|EUR|GBP|INR)\))?\s*[:|]?", re.I)

def labelled_money(lines, label_re, prefer_currency_total=False):
    """First labelled line carrying a money token -> last token's value.
    Falls back to a money-only following line (e.g. AMOUNT DUE / $897.12)."""
    fallback = None
    for i, line in enumerate(lines):
        m = label_re.search(line)
        if not m:
            continue
        # the label must lead its line/cell, not appear mid-sentence
        before = line[:m.start()].strip(" |")
        if before and len(before.split()) > 2:
            continue
        toks = money_tokens(line[m.start():])
        # drop a percent-adjacent or label-internal number (e.g. VAT (20%))
        toks = [t for t in toks if not line[m.start() + t[3]:].lstrip().startswith("%")]
        if toks:
            val = toks[-1][1]
            if prefer_currency_total and not m.group(1):
                if fallback is None:
                    fallback = val
                continue
            return val
        if i + 1 < len(lines):
            nt = money_tokens(lines[i + 1])
            if nt and len(lines[i + 1].split()) <= 3:
                return nt[-1][1]
    return fallback

# ------------------------------------------------------------------- main --
def extract(text, doc_id):
    lines = normalise_lines(text)
    joined = "\n".join(lines)
    pred = {"doc_id": doc_id}

    # vendor: first non-title, non-meta line
    for line in lines[:8]:
        cand = line.split("|")[0].strip()
        # vendor often shares a line with address / account ref / doc title
        cand = re.split(r"\baccount ref\b", cand, flags=re.I)[0]
        cand = re.sub(r"\*+\s*receipt\s*\*+.*$", "", cand, flags=re.I)
        cand = re.split(r"\s+\d+\s+(?=[A-Z])", cand)[0]  # cut street address
        cand = cand.strip(" -*")
        if TITLE_RE.match(cand) or META_RE.search(cand):
            continue
        cand = re.sub(r"\s+(INVOICE|STATEMENT\s*/\s*BILL|RECEIPT)\s*$", "",
                      cand, flags=re.I).strip(" -*")
        if len(re.sub(r"[^A-Za-z]", "", cand)) >= 3:
            pred["vendor"] = cand
            break

    # customer
    for i, line in enumerate(lines):
        m = re.search(r"(billed to|account holder|customer)\s*:\s*(.*)$",
                      line, re.I)
        if not m:
            continue
        val = m.group(2).split("|")[0].strip()
        if not val or money_tokens(val) or META_RE.search(val):
            val = lines[i + 1].split("|")[0].strip() if i + 1 < len(lines) else ""
        if val and not META_RE.search(val) and not TITLE_RE.match(val) \
                and len(re.sub(r"[^A-Za-z]", "", val)) >= 3:
            pred["customer"] = val
        break

    # doc number
    m = re.search(r"\b(INV|BILL|RCP|REC)[-\s]?(\d{4})[-\s]?(\d{3,})\b",
                  joined, re.I)
    if m:
        pred["doc_number"] = f"{m.group(1).upper()}-{m.group(2)}-{m.group(3)}"
    else:
        m = re.search(r"(?:invoice|bill|receipt)\s*no\.?\s*:?\s*"
                      r"([A-Za-z0-9][A-Za-z0-9\-/]{3,})", joined, re.I)
        if m:
            pred["doc_number"] = m.group(1).upper()

    # dates (due first so "Due date:" is never read as the issue date)
    due = labelled_date(lines, r"due date\s*:?")
    date = None
    for i, line in enumerate(lines):
        for m in re.finditer(r"(?<!due )date\s*:?", line, re.I):
            if line[max(0, m.start() - 4):m.start()].lower().endswith("due "):
                continue
            date = find_date(line[m.end():m.end() + 48])
            if date:
                break
        if date:
            break
    if not date:
        date = find_date(joined)
    if date:
        pred["date"] = date
    if due:
        pred["due_date"] = due

    # currency
    m = re.search(r"currency\s*:?\s*(USD|EUR|GBP|INR)\b", joined, re.I) or \
        re.search(r"total\s*\((USD|EUR|GBP|INR)\)", joined, re.I)
    if m:
        pred["currency"] = m.group(1).upper()
    else:
        syms = Counter(c for c in joined if c in "$€£₹")
        if syms:
            pred["currency"] = {"$": "USD", "€": "EUR",
                                "£": "GBP", "₹": "INR"}[syms.most_common(1)[0][0]]
        elif re.search(r"\bRs\.?\s*\d", joined):
            pred["currency"] = "INR"

    # labelled money fields
    for field, label_re in TOTALS_LABELS:
        val = labelled_money(lines, label_re)
        if val is not None:
            pred[field] = round(abs(val) if field == "discount" else val, 2)
    total = labelled_money(lines, TOTAL_RE, prefer_currency_total=True)
    if total is not None:
        pred["total"] = round(total, 2)
    if "balance" not in pred:
        val = labelled_money(lines, re.compile(r"\bamount due\b", re.I))
        if val is not None:
            pred["balance"] = round(val, 2)
    # handwritten tip: "Tip 27.68 total $212.19" -> amount_paid is that total
    m = re.search(r"\btip\b[^\n]*?\btotal\b\s*[:|]?\s*"
                  r"(-?[$€£₹]?\s*-?\d[\d.,]*\d)", joined, re.I)
    if m:
        val = parse_number(m.group(1))
        if val is not None:
            pred["amount_paid"] = round(val, 2)

    # line items
    items = []
    in_totals = False
    for line in lines:
        low = line.lower()
        if re.search(r"\bsub\s*-?\s*total\b", low) or \
                re.search(r"(?<![a-z])total\s*\((usd|eur|gbp|inr)\)", low):
            in_totals = True
        if in_totals:
            continue
        if META_RE.search(line) or TITLE_RE.match(line.split("|")[0].strip()):
            continue
        if re.search(r"\b(amount paid|balance due|amount due|discount|"
                     r"sales tax|vat|gst|rounding)\b", low) and money_tokens(line):
            continue
        # receipt continuation: "2 x 10.46"
        m = re.match(r"^(\d+(?:[.,]\d+)?)\s*[x×]\s*"
                     r"(-?[$€£₹]?\s*-?\d[\d.,]*\d)\s*$", line, re.I)
        if m and items:
            items[-1]["qty"] = parse_number(m.group(1))
            items[-1]["unit_price"] = parse_number(m.group(2))
            continue
        # table row
        if "|" in line:
            cells = [c.strip() for c in line.split("|")]
            cells = [c for c in cells if c != ""] if len(cells) > 4 else cells
            nums = [parse_number(c) if PLAIN_NUM_RE.match(
                c.replace("$", "").replace("€", "").replace("£", "")
                 .replace("₹", "").strip()) else None for c in cells]
            if len(cells) >= 4 and all(n is not None for n in nums[-3:]) \
                    and len(re.sub(r"[^A-Za-z]", "", cells[0])) >= 3 \
                    and not re.search(r"description|subtotal|total|tax|"
                                      r"discount|balance|paid", cells[0], re.I):
                items.append({"description": " ".join(cells[:-3]).strip(),
                              "qty": nums[-3], "unit_price": nums[-2],
                              "amount": nums[-1]})
                continue
            if len(cells) == 2 and nums[-1] is not None \
                    and len(re.sub(r"[^A-Za-z]", "", cells[0])) >= 3 \
                    and not re.search(r"subtotal|total|tax|discount|"
                                      r"balance|paid|description", cells[0], re.I):
                desc, qty, unit = cells[0], 1.0, nums[-1]
                qm = re.search(r"^(.*?)\s+(\d+(?:[.,]\d+)?)\s*[x×]\s*"
                               r"(-?[\d][\d.,]*)$", desc)
                if qm:
                    desc, qty, unit = qm.group(1), parse_number(qm.group(2)), \
                        parse_number(qm.group(3))
                items.append({"description": desc, "qty": qty,
                              "unit_price": unit, "amount": nums[-1]})
                continue
            continue
        # plain line ending in qty unit amount
        toks = line.split()
        if len(toks) >= 4:
            tail = [parse_number(t) if PLAIN_NUM_RE.match(
                t.replace("$", "").replace("€", "").replace("£", "")
                 .replace("₹", "")) else None for t in toks[-3:]]
            desc = " ".join(toks[:-3])
            if all(n is not None for n in tail) \
                    and re.search(r"[.,]\d{2}$", toks[-1]) \
                    and re.search(r"[.,]\d{2}$", toks[-2]) \
                    and len(re.sub(r"[^A-Za-z]", "", desc)) >= 3 \
                    and not re.search(r"thank|payment|please|queries|signed|"
                                      r"^tip\b|^paid\b", desc, re.I):
                items.append({"description": desc, "qty": tail[0],
                              "unit_price": tail[1], "amount": tail[2]})
                continue
        # plain line ending in a single amount (receipt style)
        mt = money_tokens(line)
        if mt:
            tok, val, start, _ = mt[-1]
            desc = line[:start].strip(" -–—:")
            if desc and len(re.sub(r"[^A-Za-z]", "", desc)) >= 3 \
                    and not re.search(r"thank|payment|please|queries|signed|"
                                      r"^tip\b|^paid\b|account ref|"
                                      r"^\d+\s+\w+\s+(road|street|avenue|lane|"
                                      r"drive|platz|straße)", desc, re.I) \
                    and desc != pred.get("vendor"):
                qty, unit = 1.0, val
                qm = re.search(r"^(.*?)\s+(\d+(?:[.,]\d+)?)\s*[x×]\s*"
                               r"(-?[\d][\d.,]*)$", desc)
                if qm:
                    desc, qty, unit = qm.group(1), parse_number(qm.group(2)), \
                        parse_number(qm.group(3))
                items.append({"description": desc, "qty": qty,
                              "unit_price": unit, "amount": val})
                continue
        # wrapped description continuation (pure text right after an item)
        if items and not money_tokens(line) \
                and len(re.sub(r"[^A-Za-z]", "", line)) >= 3 \
                and not re.search(r"thank|payment|please|queries|signed|"
                                  r"continued|description", low) \
                and line != pred.get("vendor") and line != pred.get("customer"):
            # only if it looks like a fragment, not a new section/footer:
            # short, and the previous item came from a wrapped layout
            if len(line.split()) <= 6:
                items[-1]["description"] = \
                    (items[-1]["description"] + " " + line).strip()
    pred["line_items"] = items[:30]
    return pred

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", help="directory of raw OCR .md/.txt files")
    ap.add_argument("--out", help="output predictions directory")
    ap.add_argument("--file", help="single raw OCR file (prints JSON)")
    ap.add_argument("--doc-id", help="doc_id for --file mode")
    args = ap.parse_args(argv)
    if args.file:
        doc_id = args.doc_id or os.path.splitext(os.path.basename(args.file))[0]
        with open(args.file, encoding="utf-8", errors="replace") as fh:
            print(json.dumps(extract(fh.read(), doc_id), indent=2,
                             ensure_ascii=False))
        return 0
    if not (args.raw and args.out):
        ap.error("--raw and --out are required (or --file)")
    os.makedirs(args.out, exist_ok=True)
    n = 0
    for name in sorted(os.listdir(args.raw)):
        if not name.endswith((".md", ".txt")):
            continue
        doc_id = os.path.splitext(name)[0]
        with open(os.path.join(args.raw, name), encoding="utf-8",
                  errors="replace") as fh:
            pred = extract(fh.read(), doc_id)
        with open(os.path.join(args.out, doc_id + ".json"), "w",
                  encoding="utf-8") as fh:
            json.dump(pred, fh, indent=2, ensure_ascii=False)
        n += 1
    print(f"extract: {n} predictions -> {args.out}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
