#!/usr/bin/env python3
"""OCRia-nano (via LiteParse) benchmark runner.

Run with the OCRia venv python:
    .venv-ocria/bin/python src/run_ocria.py <manifest.json> <output_dir>

<output_dir> is the results root: raw output goes to
<output_dir>/raw/ocria/<doc_id>.md (+ .json structured) and timings to
<output_dir>/timings_ocria.json  [{doc_id, page, seconds, status, error, warmup}]

Manifest: {"documents": [{"doc_id": ..., "pages": ["file.png", ...]}, ...]}
(or a bare list of such docs; a doc may instead have "path"/"file").
Page paths may be absolute, relative to the manifest, relative to
<manifest_dir>/documents/, or bare filenames under data/documents/.

Design: docs/pages are processed sequentially in a persistent worker
subprocess (this script re-executed with --worker) so the model stays warm
between pages while the parent can enforce a hard per-page timeout by
killing and respawning the worker. The first doc is run once as warmup
(timing flagged warmup=true, output discarded), then all docs including
the first are run for real. Page timing is perf_counter around the
worker request/response, so model load is never counted in a page time.
"""
import argparse
import json
import select
import subprocess
import sys
import time
from pathlib import Path

MODEL = "ocria"


# ---------------------------------------------------------------- worker ---
def worker_main(args):
    """Load LiteParse/OCRia once, then serve one JSON request per stdin line."""
    t0 = time.perf_counter()
    from liteparse import LiteParse

    parser = LiteParse(
        ocr_enabled=True,
        ocr_backend="ocria-nano",
        output_format="markdown",
        quiet=True,
        num_workers=args.num_workers,
    )
    print(json.dumps({"ready": True, "load_seconds": time.perf_counter() - t0}),
          flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        t0 = time.perf_counter()
        try:
            result = parser.parse(req["path"])
            pages = []
            for pg in result.pages:
                items = []
                for it in pg.text_items:
                    items.append({
                        "text": it.text, "x": it.x, "y": it.y,
                        "width": it.width, "height": it.height,
                        "confidence": it.confidence,
                        "words": [{"text": w.text, "x": w.x, "y": w.y,
                                   "width": w.width, "height": w.height,
                                   "confidence": w.confidence}
                                  for w in (it.words or [])],
                    })
                pages.append({"page": pg.page_num, "width": pg.width,
                              "height": pg.height, "text": pg.text,
                              "markdown": pg.markdown, "text_items": items})
            resp = {"status": "ok", "error": None,
                    "markdown": "\n\n".join(p["markdown"] or p["text"]
                                            for p in pages),
                    "structured": {"total_pages": result.total_pages,
                                   "pages": pages},
                    "worker_seconds": time.perf_counter() - t0}
        except Exception as e:  # noqa: BLE001 - report, keep worker alive
            resp = {"status": "error", "error": f"{type(e).__name__}: {e}",
                    "markdown": "", "structured": None,
                    "worker_seconds": time.perf_counter() - t0}
        print(json.dumps(resp), flush=True)


class Worker:
    def __init__(self, args):
        self.args = args
        self.proc = None
        self.load_seconds = None
        self.start()

    def start(self):
        cmd = [sys.executable, str(Path(__file__).resolve()), "--worker"]
        if self.args.num_workers is not None:
            cmd += ["--num-workers", str(self.args.num_workers)]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True)
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("worker exited during model load "
                               f"(rc={self.proc.poll()})")
        self.load_seconds = json.loads(line).get("load_seconds")
        print(f"[{MODEL}] worker ready, load {self.load_seconds:.2f}s",
              file=sys.stderr)

    def run_page(self, path, timeout):
        """Return (response_dict, elapsed_seconds). Kills/respawns on timeout."""
        self.proc.stdin.write(json.dumps({"path": str(path)}) + "\n")
        self.proc.stdin.flush()
        t0 = time.perf_counter()
        deadline = t0 + timeout
        buf = ""
        while "\n" not in buf:
            remaining = deadline - time.perf_counter()
            if remaining <= 0:
                elapsed = time.perf_counter() - t0
                self.proc.kill()
                self.proc.wait()
                print(f"[{MODEL}] timeout after {elapsed:.1f}s on {path}; "
                      "respawning worker", file=sys.stderr)
                self.start()
                return ({"status": "timeout",
                         "error": f"exceeded {timeout}s/page",
                         "markdown": "", "structured": None}, elapsed)
            r, _, _ = select.select([self.proc.stdout], [], [], remaining)
            if not r:
                continue
            chunk = self.proc.stdout.readline()
            if not chunk:  # worker died
                elapsed = time.perf_counter() - t0
                rc = self.proc.poll()
                self.start()
                return ({"status": "error",
                         "error": f"worker died (rc={rc})",
                         "markdown": "", "structured": None}, elapsed)
            buf += chunk
        elapsed = time.perf_counter() - t0
        return json.loads(buf), elapsed


# ---------------------------------------------------------------- parent ---
def load_manifest(manifest_path):
    data = json.loads(Path(manifest_path).read_text())
    docs = data["documents"] if isinstance(data, dict) else data
    manifest_dir = Path(manifest_path).resolve().parent
    out = []
    for d in docs:
        doc_id = d.get("doc_id") or d.get("id")
        pages = d.get("pages") or [d.get("path") or d.get("file")]
        resolved = []
        for p in pages:
            if isinstance(p, dict):
                p = p.get("path") or p.get("file")
            cand = [Path(p), manifest_dir / p, manifest_dir / "documents" / p,
                    manifest_dir.parent / "data" / "documents" / Path(p).name]
            hit = next((c for c in cand if c.is_absolute() and c.exists()),
                       None) or next((c for c in cand if c.exists()), cand[0])
            resolved.append(hit)
        out.append({"doc_id": doc_id, "pages": resolved})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", nargs="?")
    ap.add_argument("output_dir", nargs="?",
                    help="results root (raw/ocria/ + timings_ocria.json)")
    ap.add_argument("--timeout", type=float, default=120.0,
                    help="per-page timeout seconds (default 120)")
    ap.add_argument("--num-workers", type=int, default=None,
                    help="LiteParse num_workers (default: library default)")
    ap.add_argument("--no-warmup", action="store_true")
    ap.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.worker:
        worker_main(args)
        return
    if not args.manifest or not args.output_dir:
        ap.error("manifest and output_dir are required")

    docs = load_manifest(args.manifest)
    out_root = Path(args.output_dir)
    raw_dir = out_root / "raw" / MODEL
    raw_dir.mkdir(parents=True, exist_ok=True)

    worker = Worker(args)
    timings = []

    def run_doc(doc, warmup):
        md_parts, structured_pages = [], []
        for i, page_path in enumerate(doc["pages"]):
            if not Path(page_path).exists():
                resp, elapsed = ({"status": "error",
                                  "error": f"missing file: {page_path}",
                                  "markdown": "", "structured": None}, 0.0)
            else:
                resp, elapsed = worker.run_page(page_path, args.timeout)
            # A multi-page file (e.g. PDF) returns >1 page: split its time
            # evenly so timings stay one entry per output page.
            n = len(resp["structured"]["pages"]) if resp.get("structured") else 1
            for k in range(max(n, 1)):
                timings.append({
                    "doc_id": doc["doc_id"], "page": i + k,
                    "seconds": round(elapsed / max(n, 1), 4),
                    "status": resp["status"], "error": resp["error"],
                    "warmup": warmup})
            print(f"[{MODEL}] {doc['doc_id']} p{i} {resp['status']} "
                  f"{elapsed:.2f}s{' (warmup)' if warmup else ''}",
                  file=sys.stderr)
            if resp["markdown"]:
                md_parts.append(resp["markdown"])
            if resp.get("structured"):
                structured_pages.extend(resp["structured"]["pages"])
        return "\n\n".join(md_parts), structured_pages

    if docs and not args.no_warmup:
        run_doc(docs[0], warmup=True)  # discarded; model/JIT warm
    for doc in docs:
        md, structured = run_doc(doc, warmup=False)
        (raw_dir / f"{doc['doc_id']}.md").write_text(md)
        (raw_dir / f"{doc['doc_id']}.json").write_text(json.dumps(
            {"doc_id": doc["doc_id"], "model": MODEL, "pages": structured},
            indent=2))
        # Write timings incrementally so a crash keeps completed work.
        (out_root / f"timings_{MODEL}.json").write_text(
            json.dumps(timings, indent=2))
    ok = sum(1 for t in timings if t["status"] == "ok" and not t["warmup"])
    print(f"[{MODEL}] done: {len(docs)} docs, {ok} ok pages, "
          f"timings -> {out_root / f'timings_{MODEL}.json'}", file=sys.stderr)


if __name__ == "__main__":
    main()
