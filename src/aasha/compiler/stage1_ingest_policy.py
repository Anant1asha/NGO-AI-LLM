import hashlib
import json
import os
import sys
from pathlib import Path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _extract_pdf_tln(pdf_path: Path) -> list[dict]:
    try:
        import fitz  # PyMuPDF
    except ImportError:
        return [{"node_id": "tln-1", "title": pdf_path.stem, "text": ""}]

    nodes = []
    with fitz.open(str(pdf_path)) as doc:
        for idx, page in enumerate(doc):
            text = page.get_text("text").strip()
            nodes.append({
                "node_id": f"tln-{idx + 1}",
                "page": idx + 1,
                "title": f"Page {idx + 1}",
                "text": text[:2000],
            })
    return nodes or [{"node_id": "tln-1", "title": pdf_path.stem, "text": ""}]


def _load_policy_xlsx(xlsx_path: Path) -> dict:
    policy = {
        "release_status": "PENDING_REVIEW",
        "max_kpack_bytes": 15_728_640,
        "allow_cloud_api_fallback": False,
        "blocked_keywords": [],
    }
    if not xlsx_path.exists():
        return policy
    try:
        import openpyxl
        wb = openpyxl.load_workbook(str(xlsx_path), read_only=True, data_only=True)
        if "GuardrailPolicies" in wb.sheetnames:
            ws = wb["GuardrailPolicies"]
            rows = list(ws.iter_rows(values_only=True))
            policy["policy_rows"] = max(0, len(rows) - 1)
        wb.close()
    except Exception:
        pass
    return policy


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    pdf_raw = payload.get("pdfPath") or payload.get("pdf_path") or ""
    xlsx_raw = payload.get("policyPath") or payload.get("policy_path") or "policy_master.xlsx"

    pdf_path = Path(pdf_raw) if pdf_raw else None
    if pdf_path and pdf_path.exists():
        pdf_sha = _sha256_file(pdf_path)
        tln_nodes = payload.get("tlnNodes") or _extract_pdf_tln(pdf_path)
    else:
        pdf_sha = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        tln_nodes = payload.get("tlnNodes") or [{"node_id": "tln-1", "title": "Core Concept", "text": ""}]

    policy = _load_policy_xlsx(Path(xlsx_raw))
    out = {
        "ok": True,
        "input_pdf_sha256": pdf_sha,
        "tln_nodes": tln_nodes,
        "policy": policy,
    }
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
