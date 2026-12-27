#!/usr/bin/env python3
"""Run DocBench mini100 through ValidOps gateway combo model 'agentic' ONLY.
Custom prompt JSON extractor, stream:false, retries on timeout/5xx.
Records served model, latency, failures. Resumable: skips existing predictions
unless --force. Usage: run_agentic.py [doc_id ...]  (default all 100)
"""
import base64, json, os, sys, time, concurrent.futures, urllib.request, urllib.error
# OpenAI-compatible gateway via env: GATEWAY_BASE_URL (e.g. https://host/v1),
# GATEWAY_API_KEY. Model is fixed to the 'agentic' combo used for the row.
def call(method, path, body=None, timeout=180):
    base = os.environ["GATEWAY_BASE_URL"].rstrip("/")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base+path, data=data, method=method,
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + os.environ.get("GATEWAY_API_KEY", "")})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")[:3000]

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(BASE)
OUT = os.path.join(BASE, "predictions", "agentic")
RAW = os.path.join(BASE, "raw", "agentic")
os.makedirs(OUT, exist_ok=True); os.makedirs(RAW, exist_ok=True)

PROMPT = """Extract this invoice/bill/receipt image into JSON. Return ONLY a JSON object, no markdown fences, no commentary.
Schema exactly:
{"vendor": string, "customer": string|null, "doc_number": string, "date": "YYYY-MM-DD", "due_date": "YYYY-MM-DD"|null, "currency": "USD"|"EUR"|"GBP"|"INR", "line_items": [{"description": string, "qty": number, "unit_price": number, "amount": number}], "subtotal": number, "discount": number|null, "tax_total": number, "total": number, "amount_paid": number, "balance": number}
Rules:
- Transcribe printed values exactly as printed. NEVER recompute or "fix" totals, even if subtotal - discount + tax does not equal the printed total.
- Dates: convert to ISO YYYY-MM-DD. Slash dates are labelled on the document (DD/MM/YYYY or MM/DD/YYYY) - obey the label.
- Numbers as plain numbers (no currency symbols, no thousands separators). European format 1.234,56 means 1234.56. Indian grouping 1,23,456.78 means 123456.78.
- customer/due_date/discount: null when not printed. Do not guess.
- Include EVERY line item row, including duplicate-looking rows and negative credit lines (negative unit_price/amount).
- Handwritten tip on a receipt: total stays the printed total; amount_paid is the handwritten total including tip if written.
- amount_paid/balance: as printed (0 if printed as 0 / fully paid with zero balance)."""

def extract(doc_id):
    pred_path = os.path.join(OUT, doc_id + ".json")
    if os.path.exists(pred_path) and "--force" not in sys.argv:
        return {"doc_id": doc_id, "status": "skipped_existing"}
    img = os.path.join(ROOT, "data/mini100/images", doc_id + ".png")
    b64 = base64.b64encode(open(img, "rb").read()).decode()
    body = {"model": "agentic", "stream": False, "temperature": 0,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": PROMPT},
                {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]}]}
    last = None
    for attempt in range(1, 4):
        t0 = time.time()
        try:
            status, resp = call("POST", "/chat/completions", body, timeout=180)
        except Exception as e:
            last = {"doc_id": doc_id, "status": "error", "attempt": attempt, "error": repr(e)[:300], "latency_s": round(time.time()-t0,2)}
            time.sleep(3*attempt); continue
        lat = round(time.time()-t0, 2)
        if status != 200 or not isinstance(resp, dict):
            last = {"doc_id": doc_id, "status": "http_error", "attempt": attempt, "http": status, "body": str(resp)[:500], "latency_s": lat}
            time.sleep(3*attempt); continue
        served = resp.get("model")
        try:
            content = resp["choices"][0]["message"]["content"]
        except Exception:
            last = {"doc_id": doc_id, "status": "bad_shape", "attempt": attempt, "served_model": served, "body": str(resp)[:500], "latency_s": lat}
            time.sleep(3*attempt); continue
        json.dump({"served_model": served, "usage": resp.get("usage"), "content": content, "latency_s": lat, "attempt": attempt},
                  open(os.path.join(RAW, doc_id + ".json"), "w"), indent=1)
        txt = content.strip()
        if txt.startswith("```"):
            txt = txt.strip("`"); txt = txt[4:] if txt.lower().startswith("json") else txt
        s, e = txt.find("{"), txt.rfind("}")
        try:
            pred = json.loads(txt[s:e+1])
        except Exception as ex:
            last = {"doc_id": doc_id, "status": "parse_error", "attempt": attempt, "served_model": served, "error": repr(ex)[:200], "latency_s": lat}
            time.sleep(2); continue
        pred["doc_id"] = doc_id
        json.dump(pred, open(pred_path, "w"), indent=1)
        return {"doc_id": doc_id, "status": "ok", "attempt": attempt, "served_model": served, "latency_s": lat, "usage": resp.get("usage")}
    return last or {"doc_id": doc_id, "status": "failed"}

if __name__ == "__main__":
    ids = [a for a in sys.argv[1:] if a.startswith("db-")] or [f"db-{i:03d}" for i in range(1, 101)]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(extract, ids):
            print(json.dumps(r), flush=True); results.append(r)
    # merge into timings file
    tpath = os.path.join(BASE, "timings_agentic.json")
    prev = {}
    if os.path.exists(tpath):
        try: prev = {r["doc_id"]: r for r in json.load(open(tpath))}
        except Exception: prev = {}
    for r in results:
        if r["status"] != "skipped_existing": prev[r["doc_id"]] = r
    json.dump([prev[k] for k in sorted(prev)], open(tpath, "w"), indent=1)
    ok = sum(1 for r in results if r["status"] in ("ok", "skipped_existing"))
    print(f"DONE ok_or_existing={ok}/{len(ids)}")
