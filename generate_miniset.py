#!/usr/bin/env python3
"""DocBench free mini-set generator.

Generates 100 adversarial synthetic invoice/bill/receipt PNGs with JSON
ground truth. Fully reproducible: SEED = 20261225 (documented, fixed).
All documents are synthetic, generated 2026-12-25, not derived from any
public dataset, and were not published before release. No claim beyond
that is made.

Ground-truth rule: printed fields are truth. On `tax_discrepancy` docs the
printed total deliberately does not equal subtotal - discount + tax; the
printed values are recorded verbatim, `math_consistent` is false and
`discrepancy_amount` records printed_total - computed_total.

Usage: python3 generate_miniset.py [--out data/mini100] [--seed 20261225]
Requires: Pillow only.
"""
import argparse, csv, io, json, math, os, random
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

SEED = 20261225
GENERATED = "2026-12-25"
VERSION = "1.0.0"
D = lambda x: Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

FONT_DIR_L = "/usr/share/fonts/truetype/liberation"
FONT_DIR_D = "/usr/share/fonts/truetype/dejavu"
def font(name, size):
    for d in (FONT_DIR_L, FONT_DIR_D):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

F = {
    "sans": "LiberationSans-Regular.ttf", "sans_b": "LiberationSans-Bold.ttf",
    "sans_i": "LiberationSans-Italic.ttf",
    "serif": "LiberationSerif-Regular.ttf", "serif_b": "LiberationSerif-Bold.ttf",
    "serif_i": "LiberationSerif-Italic.ttf",
    "mono": "DejaVuSansMono.ttf", "mono_b": "DejaVuSansMono-Bold.ttf",
    "dserif": "DejaVuSerif.ttf", "dserif_b": "DejaVuSerif-Bold.ttf",
    "dsans": "DejaVuSans.ttf", "dsans_b": "DejaVuSans-Bold.ttf",
}
def ft(kind, size): return font(F[kind], size)

SYMBOL = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹"}
TAX_LABEL = {"USD": "Sales tax", "EUR": "VAT", "GBP": "VAT", "INR": "GST"}

def group_int(n, indian=False):
    s = str(abs(int(n)))
    if indian and len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        return ",".join(parts + [tail])
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out; s = s[:-3]
    return s + out

def fmt_money(v, cur, style="us", symbol=True):
    v = D(v); neg = v < 0; v = abs(v)
    whole, cents = int(v), int((v - int(v)) * 100)
    if style == "eu":      # 1.234,56
        body = group_int(whole).replace(",", ".") + f",{cents:02d}"
    elif style == "in":    # 1,23,456.78
        body = group_int(whole, indian=True) + f".{cents:02d}"
    else:
        body = group_int(whole) + f".{cents:02d}"
    s = (SYMBOL[cur] + body) if symbol else body
    return ("-" + s) if neg else s

def fmt_qty(q):
    q = Decimal(str(q))
    return str(int(q)) if q == int(q) else str(q.normalize())

# ---------------------------------------------------------------- pools
SIMILAR_PAIRS = [
    ("Northwind Traders Ltd", "Northwind Trading Ltd"),
    ("Acme Supplies Inc", "Acme Supply Inc"),
    ("Bluepeak Consulting LLC", "Blue Peak Consulting LLC"),
    ("Harborlight Studio Ltd", "Harbor Light Studio Ltd"),
    ("Vertex Office Goods", "Vertex Office Goods Ltd"),
    ("Sharma Traders", "Sharma Trading Co"),
    ("Müller Bau GmbH", "Müller Bau und Sohn GmbH"),
    ("Thames Print Services", "Thames Printing Services"),
]
VENDORS = {
    "invoice": ["Northwind Traders Ltd", "Acme Supplies Inc", "Bluepeak Consulting LLC",
                "Harborlight Studio Ltd", "Vertex Office Goods", "Sharma Traders",
                "Müller Bau GmbH", "Thames Print Services", "Copperline Design Co",
                "Atlas Freight Services", "Kaveri Textiles Pvt Ltd", "Lumière Conseil SAS",
                "Brightpath Tutoring", "Stonebridge Legal LLP", "Pixelforge Software Inc",
                "Greenacre Landscaping", "Orbitel Networks", "Casa Verde Catering"],
    "bill": ["City Power & Light", "Metro Water Authority", "Orbitel Broadband",
             "Northgate Gas Supply", "Clearwave Telecom", "Municipal Waste Services",
             "Metro Mobile Services", "Thames Water Utilities", "Rhein Energie AG",
             "SunGrid Solar Utilities", "Harbor Internet Co", "Punjab Power Distribution"],
    "receipt": ["The Daily Grind Café", "FreshMart Grocery", "City Books & Stationery",
                "Burger Barn", "PharmaPlus Chemist", "Hotel Lindenhof", "Taxi Metro Cab Co",
                "Green Bowl Salads", "TechZone Electronics", "Bakery Sonnenschein",
                "Spice Route Restaurant", "Corner Hardware Store", "Bloom Florist",
                "AutoCare Garage", "Sakura Sushi Bar", "Chai Point Kiosk"],
}
CUSTOMERS = ["Jordan Ellis", "Priya Nair", "Marcus Webb", "Elena Fischer", "Tom Okafor",
             "Sarah Lindqvist", "Rahul Mehta", "Claire Dubois", "Ben Hartley",
             "Meera Krishnan", "Lucas Meyer", "Aisha Khan", "David Chen", "Nina Petrova",
             "Omar Haddad", "Grace Murphy", "Felix Wagner", "Anita Desai"]
COMPANIES = ["Willow Creek Retail Group", "Harborview Hotels", "Northgate Logistics",
             "Bluefin Accounting", "Maple Street Clinic", "Quantum Leap Tutoring",
             "Redwood Property Management", "Silverline Events", "Cascade Fitness Clubs",
             "Mehta & Sons Exports", "Fischer Immobilien GmbH", "Thameside Restaurants Ltd"]
ITEMS = {
    "invoice": [("Consulting services — strategy workshop", 150, 900),
                ("Web design and development (hourly)", 60, 220),
                ("Office chairs, ergonomic mesh", 90, 420),
                ("Printer paper A4, box of 5 reams", 18, 55),
                ("Cloud hosting — monthly plan", 29, 499),
                ("Brand identity design package", 400, 2500),
                ("Freight shipping, palletised goods", 120, 1400),
                ("Cotton fabric rolls, 50m", 75, 380),
                ("Legal review of supplier contract", 250, 1800),
                ("Software licence, annual seat", 49, 699),
                ("Catering for 40 guests, buffet", 320, 1600),
                ("Landscaping maintenance, monthly", 180, 750),
                ("Network switch 24-port gigabit", 140, 620),
                ("Tutoring sessions, mathematics", 35, 120),
                ("Translation, technical documents", 90, 650),
                ("Replacement laptop batteries", 45, 160)],
    "bill": [("Electricity usage (kWh)", 0.12, 0.45),
             ("Standing charge, daily", 0.25, 1.10),
             ("Water consumption (m³)", 1.20, 4.50),
             ("Broadband fibre 500 Mbps, monthly", 29, 89),
             ("Mobile data plan, 50 GB", 15, 65),
             ("Gas usage (therms)", 0.80, 2.40),
             ("Waste collection, weekly", 8, 35),
             ("Equipment rental — router", 4, 15),
             ("Sewerage services charge", 6, 40),
             ("Late payment fee", 5, 25),
             ("Solar export credit adjustment", 10, 60),
             ("Line rental, monthly", 12, 38)],
    "receipt": [("Flat white coffee", 3.0, 6.5), ("Croissant, butter", 2.5, 5.5),
                ("Chicken burger meal", 8, 16), ("Mineral water 500ml", 1, 3.5),
                ("Notebook A5 ruled", 4, 12), ("Ballpoint pens, pack of 4", 2, 8),
                ("Paracetamol 500mg x24", 2.5, 9), ("Room night, double", 70, 240),
                ("Taxi fare, airport run", 18, 65), ("Caesar salad bowl", 7, 15),
                ("USB-C cable 1m", 6, 25), ("Sourdough loaf", 4, 9),
                ("Masala dosa", 90, 320), ("Filter coffee", 30, 120),
                ("Sushi platter, 12 pieces", 12, 32), ("Bouquet, seasonal flowers", 15, 60),
                ("Engine oil change", 35, 110), ("Brake pad replacement", 60, 220),
                ("Masala chai", 20, 80), ("Paneer tikka starter", 180, 450)],
}
STREETS = ["14 Market Street", "228 Elm Avenue", "9 Bahnhofstrasse", "41 MG Road",
           "7 Thames Embankment", "1200 Congress Ave", "3 Rue de la Paix",
           "56 Anna Salai", "18 King Street", "77 Lindenallee"]
ACCENTS = [(31, 78, 120), (146, 43, 43), (32, 102, 72), (90, 60, 140),
           (176, 96, 24), (40, 40, 46), (14, 116, 144)]

# ---------------------------------------------------------------- doc spec
def assign_tags(rng, cats):
    """Guaranteed-coverage tag assignment. 15 clean baseline docs."""
    n = len(cats)
    idx = list(range(n)); rng.shuffle(idx)
    clean = set(idx[:15])
    tags = {i: set() for i in range(n)}
    def pick(tag, count, eligible=lambda i: True):
        pool = [i for i in range(n) if i not in clean and eligible(i) and tag not in tags[i]]
        rng.shuffle(pool)
        for i in pool[:count]:
            tags[i].add(tag)
    is_receipt = lambda i: cats[i] == "receipt"
    pick("faded_thermal", 10, is_receipt)
    pick("handwritten_tip", 10, is_receipt)
    pick("skew_rotation", 18)
    pick("stamp_overlapping_total", 12)
    pick("handwritten_note", 12)
    pick("handwritten_signature", 16)
    pick("tax_discrepancy", 9)
    pick("split_table", 14)
    pick("low_contrast", 10, lambda i: "faded_thermal" not in tags[i])
    pick("creases", 12)
    pick("noise_blur_jpeg", 16)
    pick("similar_vendor_names", 14)
    pick("date_format_trap", 22)
    pick("discount", 16)
    pick("rounding", 10)
    pick("negative_credit_line", 11)
    pick("duplicate_line_items", 12)
    pick("long_numbers", 10)
    # currency: 55 USD / 18 EUR / 12 GBP / 15 INR; clean docs forced USD
    non_usd = (["EUR"] * 18 + ["GBP"] * 12 + ["INR"] * 15)
    pool = [i for i in range(n) if i not in clean]; rng.shuffle(pool)
    currency = {i: "USD" for i in range(n)}
    for i, cur in zip(pool, non_usd):
        currency[i] = cur; tags[i].add("multi_currency")
    return tags, currency, clean

def build_spec(rng, i, cat, tags, cur):
    doc_id = f"db-{i+1:03d}"
    if "similar_vendor_names" in tags:
        pair = rng.choice(SIMILAR_PAIRS); vendor = rng.choice(pair)
    else:
        vendor = rng.choice(VENDORS[cat])
    if cat == "receipt":
        customer = rng.choice(CUSTOMERS) if rng.random() < 0.6 else None
    elif cat == "invoice":
        customer = rng.choice(COMPANIES + CUSTOMERS)
    else:
        customer = rng.choice(CUSTOMERS + COMPANIES)
    # INR prices scale up for realism on receipt food items priced in rupees already;
    # for non-INR docs avoid rupee-scale items by rescaling when needed below.
    base_date = date(2026, 1, 5) + timedelta(days=rng.randrange(0, 340))
    due = None if cat == "receipt" else base_date + timedelta(days=rng.choice([7, 14, 15, 30, 30, 45]))
    prefix = {"invoice": "INV", "bill": "BILL", "receipt": "RCP"}[cat]
    if "long_numbers" in tags:
        doc_number = f"{prefix}-{base_date:%Y%m%d}-{rng.randrange(0, 99999999):08d}-{rng.randrange(0,9)}"
    else:
        doc_number = f"{prefix}-2026-{rng.randrange(1, 9999):04d}"
    n_items = rng.randint(3, 7 if cat != "bill" else 6)
    if "split_table" in tags: n_items = max(n_items, 6)
    if "duplicate_line_items" in tags: n_items = max(n_items, 4)
    pool = ITEMS[cat][:]
    rng.shuffle(pool)
    items = []
    scale = 1.0
    if cur == "INR" and cat != "receipt": scale = 55.0
    if cur != "INR" and cat == "receipt": scale = 1.0
    inflated = False
    for desc, lo, hi in pool[:n_items]:
        # rupee-priced receipt items on non-INR docs: rescale down
        p_lo, p_hi = lo, hi
        if cat == "receipt" and cur != "INR" and lo >= 20 and "dosa" in desc or \
           cat == "receipt" and cur != "INR" and lo >= 80:
            p_lo, p_hi = lo / 55.0, hi / 55.0
        if cat == "receipt" and cur == "INR" and hi <= 16:
            p_lo, p_hi = lo * 55, hi * 55
        unit = D(rng.uniform(p_lo, p_hi) * (scale if cat != "receipt" else 1.0))
        if "long_numbers" in tags and not inflated and rng.random() < 0.6:
            unit = D(unit * rng.choice([9, 17, 33])); inflated = True
        if cat == "bill" and "kWh" in desc or cat == "bill" and "m³" in desc or cat == "bill" and "therms" in desc:
            qty = Decimal(rng.randint(40, 900))
        elif rng.random() < 0.25:
            qty = Decimal(rng.choice(["0.5", "1.5", "2.5", "3.5", "0.75"]))
        else:
            qty = Decimal(rng.randint(1, 12 if cat != "receipt" else 4))
        if "long_numbers" in tags and not inflated and rng.random() < 0.5:
            qty = Decimal(rng.randint(1000, 9999)); inflated = True
        items.append({"description": desc, "qty": qty, "unit_price": unit,
                      "amount": D(qty * unit)})
    if "duplicate_line_items" in tags:
        dup = dict(items[rng.randrange(len(items))])
        items.insert(rng.randrange(len(items) + 1), dup)
    if "negative_credit_line" in tags:
        credit = D(rng.uniform(5, 120) * (55 if cur == "INR" and cat != "receipt" else 1))
        items.append({"description": rng.choice(
            ["Credit: returned goods", "Credit: service outage refund",
             "Credit: loyalty rebate applied", "Credit: overcharge reversal"]),
            "qty": Decimal(1), "unit_price": -credit, "amount": -credit})
    subtotal = D(sum(it["amount"] for it in items))
    if subtotal <= 0:  # keep totals positive; shrink credit
        items[-1]["unit_price"] = items[-1]["amount"] = D(-abs(subtotal) / 4 - 1)
        subtotal = D(sum(it["amount"] for it in items))
    discount = None
    if "discount" in tags:
        pct = rng.choice([5, 10, 10, 15, 20])
        discount = D(subtotal * pct / 100)
        discount_pct = pct
    else:
        discount_pct = None
    taxable = subtotal - (discount or Decimal(0))
    tax_rate = {"USD": rng.choice(["0", "5", "7.5", "8.25", "10"]),
                "EUR": rng.choice(["7", "10", "19", "20", "21"]),
                "GBP": rng.choice(["5", "20", "20"]),
                "INR": rng.choice(["5", "12", "18", "18", "28"])}[cur]
    tax = D(taxable * Decimal(tax_rate) / 100)
    computed = D(taxable + tax)
    rounding_adj = Decimal("0.00")
    total = computed
    if "rounding" in tags:
        rounded = (computed * 20).quantize(Decimal("1"), rounding=ROUND_HALF_UP) / 20
        rounding_adj = D(rounded - computed)
        if rounding_adj == 0:
            rounding_adj = Decimal("-0.02")
        total = D(computed + rounding_adj)
    discrepancy = Decimal("0.00")
    if "tax_discrepancy" in tags:
        delta = D(Decimal(rng.choice(["1.00", "2.50", "5.00", "10.00", "-3.00", "0.90"])) *
                  (10 if cur == "INR" else 1))
        discrepancy = delta
        total = D(total + delta)
    tip = None
    if "handwritten_tip" in tags:
        tip = D(max(total * Decimal(str(rng.choice([0.10, 0.15, 0.20]))), Decimal("1.00")))
    if cat == "receipt":
        amount_paid = D(total + (tip or Decimal(0))); balance = Decimal("0.00")
    else:
        r = rng.random()
        if r < 0.45: amount_paid = Decimal("0.00")
        elif r < 0.75: amount_paid = D(total * Decimal(str(rng.choice([0.25, 0.5]))))
        else: amount_paid = total
        balance = D(total - amount_paid)
    style = "us"
    if cur == "EUR" and rng.random() < 0.55: style = "eu"
    if cur == "INR" and rng.random() < 0.55: style = "in"
    # date print format
    if "date_format_trap" in tags:
        # ensure day<=12 so slash order genuinely matters; format is labelled
        base_date = base_date.replace(day=rng.randint(1, 12))
        if due: due = base_date + timedelta(days=(due - base_date).days if False else rng.choice([14, 30]))
        fmt = rng.choice(["DMY", "MDY"])
    else:
        fmt = rng.choice(["LONG", "ISO", "TEXT"])
    difficulty = "easy" if len(tags) <= 1 else ("medium" if len(tags) <= 3 else "hard")
    spec = dict(doc_id=doc_id, category=cat, vendor=vendor, customer=customer,
                doc_number=doc_number, date=base_date, due_date=due, currency=cur,
                items=items, subtotal=subtotal, discount=discount,
                discount_pct=discount_pct, tax_rate=tax_rate, tax_total=tax,
                total=total, amount_paid=amount_paid, balance=balance,
                tags=sorted(tags), difficulty=difficulty, style=style, date_fmt=fmt,
                rounding_adj=rounding_adj, discrepancy=discrepancy, tip=tip,
                accent=rng.choice(ACCENTS), serif=rng.random() < 0.3,
                address=rng.choice(STREETS),
                account=f"{rng.randrange(10**9, 10**10)}" if "long_numbers" in tags
                        else f"{rng.randrange(1000, 9999)}")
    return spec

def print_date(d, fmt, labelled=False):
    if fmt == "DMY": return d.strftime("%d/%m/%Y") + (" (DD/MM/YYYY)" if labelled else "")
    if fmt == "MDY": return d.strftime("%m/%d/%Y") + (" (MM/DD/YYYY)" if labelled else "")
    if fmt == "ISO": return d.isoformat()
    if fmt == "TEXT": return d.strftime("%d %b %Y")
    return d.strftime("%B %d, %Y")

def money(spec, v, symbol=True):
    return fmt_money(v, spec["currency"], spec["style"], symbol)

# ---------------------------------------------------------------- drawing
def text_w(draw, s, f): return draw.textlength(s, font=f)
def right(draw, x, y, s, f, fill):
    draw.text((x - text_w(draw, s, f), y), s, font=f, fill=fill)
def wrap(draw, s, f, max_w):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if text_w(draw, t, f) <= max_w or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def totals_rows(spec):
    cur = spec["currency"]
    rows = [("Subtotal", money(spec, spec["subtotal"]))]
    if spec["discount"] is not None:
        rows.append((f"Discount ({spec['discount_pct']}%)", "-" + money(spec, spec["discount"])))
    rows.append((f"{TAX_LABEL[cur]} ({spec['tax_rate']}%)", money(spec, spec["tax_total"])))
    if spec["rounding_adj"] != 0:
        rows.append(("Rounding adjustment", money(spec, spec["rounding_adj"])))
    rows.append((f"Total ({cur})", money(spec, spec["total"])))
    return rows

def draw_signature(img, x, y, rng, w=300):
    """Procedural ink-stroke signature (not a sine scribble)."""
    ov = Image.new("RGBA", (w, 110), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ink = (30, 42, 130, 225)
    # name-like stroke: capital flourish + humps + underline sweep
    pts = []
    cx = 12
    pts.append((cx, 78)); pts.append((cx + 14, 22)); pts.append((cx + 30, 70))
    cx += 44
    for k in range(rng.randint(4, 7)):
        h = rng.randint(26, 52)
        pts += [(cx + 10, 78 - h), (cx + 24, 78), (cx + 34, 66)]
        cx += rng.randint(30, 44)
        if cx > w - 60: break
    pts.append((min(cx + 26, w - 8), 58))
    # smooth via Catmull-Rom sampling
    sm = []
    P = [pts[0]] + pts + [pts[-1]]
    for a, b, c, e in zip(P, P[1:], P[2:], P[3:]):
        for t in [j / 12 for j in range(12)]:
            t2, t3 = t * t, t * t * t
            sm.append((0.5 * ((2 * b[0]) + (-a[0] + c[0]) * t +
                              (2 * a[0] - 5 * b[0] + 4 * c[0] - e[0]) * t2 +
                              (-a[0] + 3 * b[0] - 3 * c[0] + e[0]) * t3),
                       0.5 * ((2 * b[1]) + (-a[1] + c[1]) * t +
                              (2 * a[1] - 5 * b[1] + 4 * c[1] - e[1]) * t2 +
                              (-a[1] + 3 * b[1] - 3 * c[1] + e[1]) * t3)))
    d.line(sm, fill=ink, width=3, joint="curve")
    d.line([(10, 92), (w * 0.55, 86), (w - 18, 94)], fill=ink, width=2)
    ov = ov.rotate(rng.uniform(-3, 3), expand=True, resample=Image.BICUBIC)
    img.paste(ov, (int(x), int(y)), ov)

def handwrite(img, x, y, text, rng, size=40):
    f = ft("serif_i", size)
    tmp = Image.new("RGBA", (10, 10)); d0 = ImageDraw.Draw(tmp)
    w = int(d0.textlength(text, font=f)) + 24
    ov = Image.new("RGBA", (w, size + 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.text((8, 8), text, font=f, fill=(28, 40, 135, 235))
    ov = ov.rotate(rng.uniform(-2.5, 2.5), expand=True, resample=Image.BICUBIC)
    img.paste(ov, (int(x), int(y)), ov)
    return ov.size

def stamp(img, cx, cy, text, rng, color=(178, 34, 34)):
    f = ft("sans_b", 54)
    tmp = Image.new("RGBA", (10, 10)); d0 = ImageDraw.Draw(tmp)
    w = int(d0.textlength(text, font=f)) + 56
    ov = Image.new("RGBA", (w, 104), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    d.rounded_rectangle([4, 4, w - 5, 99], radius=14, outline=color + (115,), width=5)
    d.text(((w - d0.textlength(text, font=f)) / 2, 22), text, font=f, fill=color + (105,))
    ov = ov.rotate(rng.uniform(-16, -8), expand=True, resample=Image.BICUBIC)
    img.paste(ov, (int(cx - ov.width / 2), int(cy - ov.height / 2)), ov)

def render_invoice_bill(spec, rng):
    W, H = 1240, 1754
    img = Image.new("RGB", (W, H), (253, 252, 248))
    d = ImageDraw.Draw(img)
    ink, grey, accent = (28, 28, 34), (105, 105, 112), spec["accent"]
    fam = (("dserif" if spec["currency"] == "INR" else "serif") if spec["serif"]
           else ("dsans" if spec["currency"] == "INR" else "sans"))
    f_title, f_b, f_n, f_s = ft(fam + "_b", 52), ft(fam + "_b", 30), ft(fam, 29), ft(fam, 25)
    f_small = ft(fam, 23)
    M = 84
    title = {"invoice": "INVOICE", "bill": "STATEMENT / BILL"}[spec["category"]]
    d.rectangle([0, 0, W, 18], fill=accent)
    # vendor block + title
    for j, line in enumerate(wrap(d, spec["vendor"], f_b, 620)):
        d.text((M, 64 + j * 38), line, font=f_b, fill=ink)
    vy = 64 + 38 * len(wrap(d, spec["vendor"], f_b, 620))
    d.text((M, vy), spec["address"], font=f_small, fill=grey)
    d.text((M, vy + 32), f"Account ref: {spec['account']}", font=f_small, fill=grey)
    right(d, W - M, 58, title, f_title, accent)
    meta = [(f"{'Invoice' if spec['category']=='invoice' else 'Bill'} no:", spec["doc_number"]),
            ("Date:", print_date(spec["date"], spec["date_fmt"], labelled=True)),
            ("Due date:", print_date(spec["due_date"], spec["date_fmt"])),
            ("Currency:", spec["currency"])]
    my = 140
    for k, v in meta:
        right(d, W - M - 330, my, k, f_small, grey)
        d.text((W - M - 314, my), v, font=f_small, fill=ink)
        my += 34
    # customer
    y = max(vy + 96, my + 26)
    d.text((M, y), "Billed to:" if spec["category"] == "invoice" else "Account holder:",
           font=f_small, fill=grey)
    d.text((M, y + 34), spec["customer"] or "", font=f_b, fill=ink)
    if spec["category"] == "bill":
        # amount-due callout
        bx0, by0, bx1, by1 = W - M - 430, y - 6, W - M, y + 104
        d.rounded_rectangle([bx0, by0, bx1, by1], radius=12, outline=accent, width=3)
        d.text((bx0 + 24, by0 + 14), "AMOUNT DUE", font=f_small, fill=grey)
        d.text((bx0 + 24, by0 + 46), money(spec, spec["balance"]), font=ft(fam + "_b", 40), fill=accent)
    y += 128
    # table
    cols = [M, M + 560, M + 700, M + 880, W - M]  # desc | qty | unit | amount(right)
    def table_header(y):
        d.rectangle([M, y, W - M, y + 48], fill=accent)
        for x, s, al in [(cols[0] + 14, "Description", "l"), (cols[2] - 14, "Qty", "r"),
                         (cols[3] - 14, f"Unit price", "r"), (cols[4] - 14, "Amount", "r")]:
            if al == "l": d.text((x, y + 9), s, font=f_small, fill=(255, 255, 255))
            else: right(d, x, y + 9, s, f_small, (255, 255, 255))
        return y + 48
    y = table_header(y)
    items = spec["items"]
    split_at = (len(items) + 1) // 2 if "split_table" in spec["tags"] else None
    for idx, it in enumerate(items):
        if split_at is not None and idx == split_at:
            y += 26
            d.text((M, y), "— items continued —", font=ft("serif_i" if fam in ("serif", "dserif") else "sans_i", 25), fill=grey)
            y += 44
            y = table_header(y)
        lines = wrap(d, it["description"], f_n, 530)
        rh = max(46, 36 * len(lines) + 12)
        if idx % 2 == 1:
            d.rectangle([M, y, W - M, y + rh], fill=(242, 242, 240))
        for j, line in enumerate(lines):
            d.text((cols[0] + 14, y + 8 + j * 36), line, font=f_n, fill=ink)
        for x_edge, val, max_w in [(cols[2] - 14, fmt_qty(it["qty"]), 120),
                                   (cols[3] - 14, money(spec, it["unit_price"], symbol=False), 165),
                                   (cols[4] - 14, money(spec, it["amount"], symbol=False), 255)]:
            size = 29
            while size > 19 and text_w(d, val, ft(fam, size)) > max_w:
                size -= 2
            right(d, x_edge, y + 8, val, ft(fam, size), ink)
        y += rh
    d.line([M, y + 6, W - M, y + 6], fill=grey, width=2)
    y += 30
    if "split_table" in spec["tags"]:
        y += 54  # subtotal block separated from items
    # totals right block
    tx0 = W - M - 520
    total_y = None
    for label, val in totals_rows(spec):
        is_total = label.startswith("Total")
        f = ft(fam + "_b", 33) if is_total else f_n
        if is_total:
            d.line([tx0, y - 6, W - M, y - 6], fill=accent, width=3)
            total_y = y
        d.text((tx0, y), label, font=f, fill=accent if is_total else ink)
        right(d, W - M, y, val, f, accent if is_total else ink)
        y += 48 if is_total else 42
    paid_rows = [("Amount paid", money(spec, spec["amount_paid"])),
                 ("Balance due", money(spec, spec["balance"]))]
    for label, val in paid_rows:
        d.text((tx0, y), label, font=f_n, fill=grey)
        right(d, W - M, y, val, f_n, ink)
        y += 42
    # footer notes + signature area
    fy = max(y + 60, H - 330)
    notes = ["Payment by bank transfer; please quote the document number.",
             "Thank you for your business."] if spec["category"] == "invoice" else \
            ["Please pay by the due date to avoid a late fee.",
             "Queries: quote your account reference."]
    for j, note in enumerate(notes):
        d.text((M, fy + j * 34), note, font=f_small, fill=grey)
    anchors = {"total_center": (W - M - 190, (total_y or y) + 20),
               "note_pos": (M, fy + 84), "sig_pos": (M, fy + 120)}
    if "handwritten_signature" in spec["tags"]:
        d.text((M, fy + 196), "Signed:", font=f_small, fill=grey)
        d.line([M + 110, fy + 222, M + 470, fy + 222], fill=grey, width=2)
    return img, anchors

def render_receipt(spec, rng):
    W = 820
    items = spec["items"]
    split = "split_table" in spec["tags"]
    H = 640 + 44 * len(items) + (90 if split else 0) + 60 * len(totals_rows(spec)) + 430
    img = Image.new("RGB", (W, H), (254, 253, 249))
    d = ImageDraw.Draw(img)
    ink, grey = (30, 30, 32), (110, 110, 112)
    f_b, f_n, f_s = ft("mono_b", 34), ft("mono", 28), ft("mono", 24)
    M = 56
    def center(y, s, f, fill=ink):
        d.text(((W - text_w(d, s, f)) / 2, y), s, font=f, fill=fill)
    def dashed(y):
        x = M
        while x < W - M:
            d.line([x, y, min(x + 14, W - M), y], fill=grey, width=2); x += 24
    y = 48
    for line in wrap(d, spec["vendor"].upper(), f_b, W - 2 * M):
        center(y, line, f_b); y += 42
    center(y, spec["address"], f_s, grey); y += 36
    center(y, "*** RECEIPT ***", f_n); y += 48
    dashed(y); y += 18
    rows = [(f"Receipt no: {spec['doc_number']}", None),
            (f"Date: {print_date(spec['date'], spec['date_fmt'], labelled=True)}", None)]
    if spec["customer"]:
        rows.append((f"Customer: {spec['customer']}", None))
    rows.append((f"Currency: {spec['currency']}", None))
    for s, _ in rows:
        for line in wrap(d, s, f_s, W - 2 * M):
            d.text((M, y), line, font=f_s, fill=ink); y += 32
    dashed(y + 6); y += 26
    split_at = (len(items) + 1) // 2 if split else None
    for idx, it in enumerate(items):
        if split_at is not None and idx == split_at:
            center(y + 4, "- - continued - -", f_s, grey); y += 52
            dashed(y); y += 20
        amt = money(spec, it["amount"], symbol=False)
        desc_lines = wrap(d, it["description"], f_n, W - 2 * M - 190)
        for j, line in enumerate(desc_lines):
            d.text((M, y), line, font=f_n, fill=ink)
            if j == 0: right(d, W - M, y, amt, f_n, ink)
            y += 36
        if it["qty"] != 1:
            d.text((M + 24, y), f"{fmt_qty(it['qty'])} x {money(spec, it['unit_price'], symbol=False)}",
                   font=f_s, fill=grey); y += 32
        y += 8
    dashed(y + 4); y += 30
    if split: y += 40
    total_y = None
    for label, val in totals_rows(spec):
        is_total = label.startswith("Total")
        f = ft("mono_b", 34) if is_total else f_n
        if is_total: total_y = y
        d.text((M, y), label, font=f, fill=ink)
        right(d, W - M, y, val, f, ink)
        y += 48 if is_total else 40
    dashed(y + 2); y += 26
    if spec["tip"] is not None:
        d.text((M, y), "Paid:", font=f_n, fill=ink)
        d.line([M + 110, y + 34, W - M, y + 34], fill=grey, width=2)
        tip_anchor = (M + 130, y - 16)
        y += 56
    else:
        d.text((M, y), "Amount paid", font=f_n, fill=ink)
        right(d, W - M, y, money(spec, spec["amount_paid"]), f_n, ink); y += 40
        d.text((M, y), "Balance", font=f_n, fill=ink)
        right(d, W - M, y, money(spec, spec["balance"]), f_n, ink); y += 40
        tip_anchor = None
    y += 16
    center(y, "Thank you — please come again", f_s, grey); y += 40
    # simple barcode
    bx = W // 2 - 150; rng2 = rng
    while bx < W // 2 + 150:
        bw = rng2.choice([2, 3, 5, 8])
        d.rectangle([bx, y, bx + bw, y + 64], fill=ink); bx += bw + rng2.choice([2, 4, 6])
    anchors = {"total_center": (W - M - 150, (total_y or y) + 18),
               "note_pos": (M, y + 92), "sig_pos": (M, y + 150), "tip_pos": tip_anchor}
    return img, anchors

# ---------------------------------------------------------------- artifacts
def apply_overlays(img, spec, anchors, rng):
    tags = set(spec["tags"])
    if "handwritten_note" in tags:
        note = rng.choice(["Paid by card ending 4412", "Customer queried the tax",
                           "Deliver to side gate please", "Copy sent to accounts",
                           "Checked — amounts agree", "Original filed 12 Dec"])
        x, y = anchors["note_pos"]
        handwrite(img, x, y, note, rng, size=38 if spec["category"] != "receipt" else 34)
    if "handwritten_signature" in tags:
        x, y = anchors["sig_pos"]
        if spec["category"] == "receipt":
            d = ImageDraw.Draw(img)
            d.text((x, y + 40), "Signed:", font=ft("mono", 24), fill=(110, 110, 112))
            draw_signature(img, x + 150, y, rng, w=280)
        else:
            draw_signature(img, x + 120, y + 58, rng, w=320)
    if spec["tip"] is not None and anchors.get("tip_pos"):
        x, y = anchors["tip_pos"]
        handwrite(img, x, y,
                  f"Tip {money(spec, spec['tip'], symbol=False)}  total {money(spec, spec['amount_paid']).replace(chr(8377), 'Rs. ')}",
                  rng, size=36)
    if "stamp_overlapping_total" in tags:
        word = "PAID" if spec["balance"] == 0 else rng.choice(["OVERDUE", "RECEIVED", "COPY"])
        color = (30, 110, 60) if word == "PAID" else (178, 34, 34)
        cx, cy = anchors["total_center"]
        stamp(img, cx - 70, cy, word, rng, color=color)
    return img

def degrade(img, spec, rng):
    tags = set(spec["tags"])
    if "faded_thermal" in tags:
        img = Image.blend(img, Image.new("RGB", img.size, (255, 255, 252)), 0.48)
        # horizontal fade bands
        ov = Image.new("L", img.size, 0); od = ImageDraw.Draw(ov)
        for _ in range(5):
            yy = rng.randrange(0, img.height - 120)
            od.rectangle([0, yy, img.width, yy + rng.randint(50, 130)], fill=rng.randint(60, 120))
        ov = ov.filter(ImageFilter.GaussianBlur(18))
        img = Image.composite(Image.new("RGB", img.size, (255, 255, 252)), img, ov)
    if "low_contrast" in tags:
        img = Image.blend(img, Image.new("RGB", img.size, (246, 244, 238)), 0.38)
        img = ImageEnhance.Contrast(img).enhance(0.72)
    if "creases" in tags:
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for _ in range(rng.randint(1, 3)):
            x0 = rng.randrange(0, img.width); y0 = rng.randrange(0, img.height // 2)
            x1 = rng.randrange(0, img.width); y1 = rng.randrange(img.height // 2, img.height)
            od.line([x0, y0, x1, y1], fill=(255, 255, 255, 80), width=rng.randint(4, 9))
            od.line([x0 + 6, y0, x1 + 6, y1], fill=(90, 90, 90, 45), width=3)
        ov = ov.filter(ImageFilter.GaussianBlur(5))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    if "noise_blur_jpeg" in tags:
        noise = Image.effect_noise(img.size, rng.choice([18, 26, 36])).convert("RGB")
        img = Image.blend(img, noise, 0.10)
        img = img.filter(ImageFilter.GaussianBlur(rng.choice([0.7, 1.0, 1.4])))
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=rng.choice([38, 48, 58]))
        buf.seek(0); img = Image.open(buf).convert("RGB").copy()
    else:
        img = img.filter(ImageFilter.GaussianBlur(0.35))
    if "skew_rotation" in tags:
        angle = rng.choice([-5.5, -4.0, -2.8, 2.6, 3.8, 5.2])
        rot = img.rotate(angle, expand=True, resample=Image.BICUBIC,
                         fillcolor=(198, 198, 202))
        bg = Image.new("RGB", (rot.width + 70, rot.height + 70), (176, 176, 182))
        shadow = Image.new("RGB", rot.size, (120, 120, 128))
        bg.paste(shadow, (46, 48)); bg.paste(rot, (35, 35))
        img = bg
    return img

# ---------------------------------------------------------------- GT / main
def ground_truth(spec):
    math_ok = spec["discrepancy"] == 0
    return {
        "doc_id": spec["doc_id"], "category": spec["category"],
        "vendor": spec["vendor"], "customer": spec["customer"],
        "doc_number": spec["doc_number"], "date": spec["date"].isoformat(),
        "due_date": spec["due_date"].isoformat() if spec["due_date"] else None,
        "currency": spec["currency"],
        "line_items": [{"description": it["description"], "qty": float(it["qty"]),
                        "unit_price": float(it["unit_price"]),
                        "amount": float(it["amount"])} for it in spec["items"]],
        "subtotal": float(spec["subtotal"]),
        "discount": float(spec["discount"]) if spec["discount"] is not None else None,
        "tax_total": float(spec["tax_total"]), "total": float(spec["total"]),
        "amount_paid": float(spec["amount_paid"]), "balance": float(spec["balance"]),
        "edge_case_tags": spec["tags"], "difficulty": spec["difficulty"],
        "math_consistent": math_ok,
        # optional extras (printed values, where present)
        "tax_rate_percent": float(spec["tax_rate"]),
        "rounding_adjustment": float(spec["rounding_adj"]),
        "discrepancy_amount": float(spec["discrepancy"]),
        "handwritten_tip": float(spec["tip"]) if spec["tip"] is not None else None,
        "printed_date_format": {"DMY": "DD/MM/YYYY", "MDY": "MM/DD/YYYY",
                                "ISO": "YYYY-MM-DD", "TEXT": "DD Mon YYYY",
                                "LONG": "Month DD, YYYY"}[spec["date_fmt"]],
        "notes": ("Printed fields are truth. Printed total differs from "
                  "subtotal - discount + tax by discrepancy_amount."
                  if not math_ok else "Printed fields are truth."),
        "generation": {"synthetic": True, "generated": GENERATED, "seed": SEED,
                       "generator": f"generate_miniset.py v{VERSION}"},
    }

def validate_spec(spec):
    s = D(sum(it["amount"] for it in spec["items"]))
    assert s == spec["subtotal"], (spec["doc_id"], s, spec["subtotal"])
    for it in spec["items"]:
        assert D(it["qty"] * it["unit_price"]) == it["amount"], spec["doc_id"]
    computed = D(spec["subtotal"] - (spec["discount"] or 0) + spec["tax_total"]
                 + spec["rounding_adj"])
    assert D(spec["total"] - computed) == spec["discrepancy"], spec["doc_id"]
    assert spec["total"] > 0, spec["doc_id"]
    if spec["category"] == "receipt":
        assert spec["balance"] == 0
        assert spec["amount_paid"] == D(spec["total"] + (spec["tip"] or 0))
    else:
        assert spec["balance"] == D(spec["total"] - spec["amount_paid"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "data", "mini100"))
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    cats = ["invoice"] * 40 + ["bill"] * 30 + ["receipt"] * 30
    rng.shuffle(cats)
    tags_map, currency, clean = assign_tags(rng, cats)
    img_dir = os.path.join(args.out, "images")
    gt_dir = os.path.join(args.out, "ground_truth")
    os.makedirs(img_dir, exist_ok=True); os.makedirs(gt_dir, exist_ok=True)
    manifest = []
    for i, cat in enumerate(cats):
        spec = build_spec(rng, i, cat, tags_map[i], currency[i])
        validate_spec(spec)
        if cat == "receipt":
            img, anchors = render_receipt(spec, rng)
        else:
            img, anchors = render_invoice_bill(spec, rng)
        img = apply_overlays(img, spec, anchors, rng)
        img = degrade(img, spec, rng)
        img_path = os.path.join(img_dir, spec["doc_id"] + ".png")
        img.save(img_path, "PNG")
        gt = ground_truth(spec)
        with open(os.path.join(gt_dir, spec["doc_id"] + ".json"), "w") as fh:
            json.dump(gt, fh, indent=2, ensure_ascii=False)
        manifest.append({
            "doc_id": spec["doc_id"], "category": cat,
            "image": f"images/{spec['doc_id']}.png",
            "ground_truth": f"ground_truth/{spec['doc_id']}.json",
            "vendor": spec["vendor"], "currency": spec["currency"],
            "date": spec["date"].isoformat(), "total": float(spec["total"]),
            "difficulty": spec["difficulty"], "edge_case_tags": spec["tags"],
            "math_consistent": spec["discrepancy"] == 0,
            "width": img.width, "height": img.height})
    manifest_doc = {
        "dataset": "DocBench free mini-set (mini100)", "version": VERSION,
        "generated": GENERATED, "seed": args.seed, "count": len(manifest),
        "synthetic": True,
        "provenance": ("Synthetic documents generated 2026-12-25 with "
                       "generate_miniset.py. Not derived from any public dataset; "
                       "not published before release."),
        "documents": manifest}
    with open(os.path.join(args.out, "manifest.json"), "w") as fh:
        json.dump(manifest_doc, fh, indent=2, ensure_ascii=False)
    with open(os.path.join(args.out, "manifest.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["doc_id", "category", "image", "ground_truth", "vendor",
                    "currency", "date", "total", "difficulty", "edge_case_tags",
                    "math_consistent", "width", "height"])
        for m in manifest:
            w.writerow([m["doc_id"], m["category"], m["image"], m["ground_truth"],
                        m["vendor"], m["currency"], m["date"], m["total"],
                        m["difficulty"], ";".join(m["edge_case_tags"]),
                        m["math_consistent"], m["width"], m["height"]])
    from collections import Counter
    print("docs:", len(manifest), Counter(cats))
    print("tags:", dict(Counter(t for m in manifest for t in m["edge_case_tags"]).most_common()))
    print("currency:", Counter(m["currency"] for m in manifest))
    print("difficulty:", Counter(m["difficulty"] for m in manifest))
    print("clean docs:", sum(1 for m in manifest if not m["edge_case_tags"]))

if __name__ == "__main__":
    main()
