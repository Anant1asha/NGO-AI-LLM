#!/usr/bin/env python3
"""
Fetch Board Textbook PDFs from:
1. Local source_pdfs / Aasha-AI/content/pdfs
2. Shared Google Drive folder (default: 1MLTXRMSxMdnODuNwbZ0TVZzmnwGV13it) via gdown
3. Free official NCERT/CBSE textbook PDFs (ncert.nic.in) when local/Drive PDFs are missing.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

DEFAULT_DRIVE_FOLDER_ID = "1MLTXRMSxMdnODuNwbZ0TVZzmnwGV13it"
USER_AGENT = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"

# Verified official NCERT textbook chapter PDF codes (https://ncert.nic.in/textbook/pdf/<code>.pdf)
FREE_NCERT_CATALOG: List[Dict[str, Any]] = [
    {"chapter_id": "NCERT-G06-MATH-CH07", "board": "NCERT", "grade": 6, "subject": "math", "title": "Fractions", "code": "femh107"},
    {"chapter_id": "NCERT-G07-SCI-CH04", "board": "NCERT", "grade": 7, "subject": "science", "title": "Heat", "code": "gesc104"},
    {"chapter_id": "NCERT-G08-MATH-CH01", "board": "NCERT", "grade": 8, "subject": "math", "title": "Rational Numbers", "code": "hemh101"},
    {"chapter_id": "NCERT-G08-SCI-CH08", "board": "NCERT", "grade": 8, "subject": "science", "title": "Force and Pressure", "code": "hesc108"},
    {"chapter_id": "NCERT-G08-SCI-CH09", "board": "NCERT", "grade": 8, "subject": "science", "title": "Friction", "code": "hesc109"},
    {"chapter_id": "NCERT-G09-SCI-CH08", "board": "NCERT", "grade": 9, "subject": "science", "title": "Motion", "code": "iesc108"},
    {"chapter_id": "NCERT-G10-MATH-CH02", "board": "NCERT", "grade": 10, "subject": "math", "title": "Polynomials", "code": "jemh102"},
    {"chapter_id": "NCERT-G10-SCI-CH11", "board": "NCERT", "grade": 10, "subject": "science", "title": "Electricity", "code": "jesc111"},
]


def is_valid_pdf_bytes(data: bytes) -> bool:
    return isinstance(data, (bytes, bytearray)) and data.lstrip()[:5] == b"%PDF-"


def _safe_extract_pdf_zip(zip_path: Path, extract_root: Path) -> None:
    import zipfile
    extract_root.mkdir(parents=True, exist_ok=True)
    root_resolved = extract_root.resolve()
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                target = (extract_root / member.filename).resolve()
                if target != root_resolved and not str(target).startswith(str(root_resolved) + "/"):
                    raise ValueError(f"Blocked ZipSlip path: {member.filename}")
                if member.filename.lower().endswith(".pdf") and not member.is_dir():
                    flat_name = Path(member.filename).name
                    if not flat_name:
                        continue
                    out_file = (extract_root / flat_name).resolve()
                    if not str(out_file).startswith(str(root_resolved) + "/"):
                        raise ValueError(f"Blocked ZipSlip filename: {member.filename}")
                    with zf.open(member, "r") as src, out_file.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
    except (zipfile.BadZipFile, OSError):
        pass


def download_from_drive_folder(
    dest_dir: Path,
    folder_id: str = DEFAULT_DRIVE_FOLDER_ID,
) -> List[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    gdown_bin = shutil.which("gdown") or str(Path.home() / ".local" / "bin" / "gdown")
    if not Path(gdown_bin).exists():
        try:
            subprocess.run([sys.executable, "-m", "pip", "install", "--user", "-q", "gdown"], check=False)
        except Exception:
            pass
    url = f"https://drive.google.com/drive/folders/{folder_id}"
    try:
        subprocess.run(
            [gdown_bin, "--folder", url, "-O", str(dest_dir)],
            check=False,
            timeout=180,
        )
    except Exception:
        pass
    for zp in sorted(dest_dir.rglob("*.zip")):
        _safe_extract_pdf_zip(zp, dest_dir / zp.stem)
    return sorted(p for p in dest_dir.rglob("*.pdf") if p.is_file())


def fetch_ncert_pdf(
    entry: Dict[str, Any],
    dest_dir: Path,
    opener: Optional[Any] = None,
) -> Optional[Dict[str, Any]]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    code = str(entry["code"]).strip()
    url = f"https://ncert.nic.in/textbook/pdf/{code}.pdf"
    out_path = dest_dir / f"{entry['chapter_id']}_{code}.pdf"
    if out_path.exists() and is_valid_pdf_bytes(out_path.read_bytes()[:16]):
        data = out_path.read_bytes()
        return {
            "chapter_id": entry["chapter_id"],
            "pdf_path": str(out_path),
            "source_url": url,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "cached": True,
        }
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        resp_ctx = opener(req, timeout=20) if opener else urllib.request.urlopen(req, timeout=20)
        with resp_ctx as resp:
            data = resp.read()
        if not is_valid_pdf_bytes(data):
            return None
        out_path.write_bytes(data)
        return {
            "chapter_id": entry["chapter_id"],
            "pdf_path": str(out_path),
            "source_url": url,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "cached": False,
        }
    except Exception:
        return None


def resolve_or_fetch_pdfs(
    source_dirs: List[Path],
    dest_dir: Path,
    drive_folder_id: str = DEFAULT_DRIVE_FOLDER_ID,
    enable_drive: bool = True,
    enable_ncert_fallback: bool = True,
    max_ncert_fetch: int = 3,
    opener: Optional[Any] = None,
) -> Dict[str, Any]:
    found: List[Path] = []
    for d in source_dirs:
        if d.exists():
            found.extend(sorted(p for p in d.rglob("*.pdf") if p.is_file()))

    drive_fetched: List[str] = []
    if not found and enable_drive:
        drive_pdfs = download_from_drive_folder(dest_dir, folder_id=drive_folder_id)
        found.extend(drive_pdfs)
        drive_fetched = [str(p) for p in drive_pdfs]

    ncert_fetched: List[Dict[str, Any]] = []
    if not found and enable_ncert_fallback:
        for entry in FREE_NCERT_CATALOG[:max_ncert_fetch]:
            res = fetch_ncert_pdf(entry, dest_dir, opener=opener)
            if res:
                ncert_fetched.append(res)
                found.append(Path(res["pdf_path"]))

    return {
        "ok": True,
        "pdf_count": len(found),
        "pdfs": [str(p) for p in found],
        "drive_fetched": drive_fetched,
        "ncert_fetched": ncert_fetched,
    }


if __name__ == "__main__":
    out_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("source_pdfs")
    summary = resolve_or_fetch_pdfs([out_dir], out_dir)
    print(json.dumps(summary, indent=2))
