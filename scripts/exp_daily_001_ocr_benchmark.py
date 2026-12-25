#!/usr/bin/env python3
"""EXP-DAILY-001: PyMuPDF vs Docling Table & Exercise Extraction Benchmark.

Compares extraction latency, text length, table count, and exercise recall
across both engines on any real textbook/reference PDF. Intended to run on
bejm109.pdf & fegp101.pdf on Kaggle T4 GPU, and verified locally on real PDFs.

Output: manifests/EXP_DAILY_001_RECEIPT.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]
RECEIPT_PATH = REPO_ROOT / "manifests" / "EXP_DAILY_001_RECEIPT.json"

EXERCISE_RE = re.compile(
    r"(?im)^\s*(?:(?:Exercise|Question|Q\.?|प्रश्न)\s*\d+(?:\.\d+)?[:.)]?|\d+\.)\s+.+"
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_pymupdf(pdf_path: Path, max_pages: int) -> Dict[str, Any]:
    import pymupdf

    t0 = time.perf_counter()
    doc = pymupdf.open(str(pdf_path))
    pages = min(len(doc), max_pages) if max_pages > 0 else len(doc)
    texts: List[str] = []
    table_count = 0
    for i in range(pages):
        page = doc[i]
        texts.append(page.get_text("text") or "")
        try:
            tabs = page.find_tables()
            table_count += len(tabs.tables) if tabs else 0
        except Exception:
            pass
    doc.close()
    full_text = "\n".join(texts)
    return {
        "engine": "pymupdf",
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "pages_processed": pages,
        "char_count": len(full_text),
        "table_count": table_count,
        "exercise_count": len(EXERCISE_RE.findall(full_text)),
        "devanagari_chars": len(re.findall(r"[\u0900-\u097F]", full_text)),
    }


def run_docling(pdf_path: Path, max_pages: int) -> Dict[str, Any]:
    t0 = time.perf_counter()
    try:
        from docling.document_converter import DocumentConverter
        from docling.datamodel.base_models import InputFormat
        from docling.document_converter import PdfFormatOption
        from docling.datamodel.pipeline_options import PdfPipelineOptions

        opts = PdfPipelineOptions()
        opts.do_ocr = False
        opts.do_table_structure = True
        conv = DocumentConverter(
            format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}
        )
        res = conv.convert(
            str(pdf_path),
            page_range=(1, max_pages) if max_pages > 0 else (1, 9999),
        )
        md = res.document.export_to_markdown()
        table_count = len(getattr(res.document, "tables", []) or [])
        return {
            "engine": "docling",
            "status": "ok",
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "pages_processed": len(getattr(res.document, "pages", {}) or {}),
            "char_count": len(md),
            "table_count": table_count,
            "exercise_count": len(EXERCISE_RE.findall(md)),
            "devanagari_chars": len(re.findall(r"[\u0900-\u097F]", md)),
        }
    except Exception as exc:
        return {
            "engine": "docling",
            "status": "error",
            "elapsed_s": round(time.perf_counter() - t0, 3),
            "error": str(exc)[:300],
        }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf", action="append", required=True, help="Path to PDF (repeatable)")
    ap.add_argument("--max-pages", type=int, default=4, help="Max pages per PDF for benchmark (0=all)")
    ap.add_argument("--skip-docling", action="store_true", help="Run PyMuPDF only")
    args = ap.parse_args()

    results: List[Dict[str, Any]] = []
    for raw_p in args.pdf:
        p = Path(raw_p).resolve()
        if not p.exists():
            results.append({"pdf": raw_p, "status": "missing"})
            continue
        entry: Dict[str, Any] = {
            "pdf": p.name,
            "bytes": p.stat().st_size,
            "sha256_16": _sha256_file(p)[:16],
            "max_pages": args.max_pages,
            "pymupdf": run_pymupdf(p, args.max_pages),
        }
        if not args.skip_docling:
            entry["docling"] = run_docling(p, args.max_pages)
        results.append(entry)

    receipt = {
        "schema_version": "aasha.exp_daily_001.v1",
        "experiment_id": "EXP-DAILY-001",
        "ran_at_utc": datetime.now(timezone.utc).isoformat(),
        "note": "bejm109.pdf & fegp101.pdf live in Kaggle mounted datasets; run this exact script there for full textbook benchmark.",
        "results": results,
    }
    RECEIPT_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_PATH.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
