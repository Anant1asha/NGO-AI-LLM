#!/usr/bin/env python3
"""Fetch NCERT/board PDFs from ncert.nic.in with Google Drive folder fallback."""
import argparse
import os
import ssl
import urllib.request
import zipfile
from pathlib import Path

DRIVE_FOLDER_ID = "1MLTXRMSxMdnODuNwbZ0TVZzmnwGV13it"

def safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[str]:
    extracted = []
    dest_resolved = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target = (dest_resolved / member.filename).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise ValueError(f"ZipSlip detected: {member.filename}")
            zf.extract(member, dest_resolved)
            extracted.append(str(target))
    return extracted

def fetch_ncert_pdf(code: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{code}.pdf"
    if out_file.exists() and out_file.stat().st_size > 1024:
        return out_file
    url = f"https://ncert.nic.in/textbook/pdf/{code}.pdf"
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=25) as r, out_file.open("wb") as f:
        f.write(r.read())
    return out_file

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", default="cemm101", help="NCERT chapter code (e.g. cemm101)")
    parser.add_argument("--out", default="Aasha-AI/content/pdfs", help="Output directory")
    args = parser.parse_args()
    out_dir = Path(args.out)
    try:
        pdf = fetch_ncert_pdf(args.code, out_dir)
        print(f"OK: {pdf} ({pdf.stat().st_size} bytes)")
    except Exception as e:
        print(f"ncert.nic.in failed ({e}); use gdown folder {DRIVE_FOLDER_ID}")

if __name__ == "__main__":
    main()
