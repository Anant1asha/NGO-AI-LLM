import hashlib
import json
import sys
from pathlib import Path


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_deep_vectorizer():
    repo_root = Path(__file__).resolve().parents[3]
    pipeline_src = repo_root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "src"
    if str(pipeline_src) not in sys.path:
        sys.path.insert(0, str(pipeline_src))
    try:
        from aasha.agents.deep_vectorizer import DeepOfflineVectorizer
        return DeepOfflineVectorizer
    except Exception:
        return None


def _extract_pdf_tln(pdf_path: Path, pdf_sha: str = "") -> tuple[list[dict], dict, str | None]:
    import re
    try:
        import pymupdf as fitz  # PyMuPDF
    except ImportError:
        try:
            import fitz
        except ImportError:
            return [], {}, "PYMUPDF_MISSING"

    vectorizer = _load_deep_vectorizer()
    nodes = []
    total_signal = 0
    total_figures = 0
    total_exercises = 0
    total_chars = 0
    ex_pattern = re.compile(r"(?im)(?:exercise\s*\d*(?:\.\d+)*|try\s+these|example\s+\d+|^\s*\d+\.\s+[A-Z].+)")

    with fitz.open(str(pdf_path)) as doc:
        for idx, page in enumerate(doc):
            text = page.get_text("text").strip()
            images = page.get_images(full=True)
            drawings = page.get_drawings()
            ex_matches = ex_pattern.findall(text)
            page_figures = len(images) if images else (1 if len(drawings) > 5 else 0)
            total_figures += page_figures
            total_exercises += len(ex_matches)

            node: dict = {
                "node_id": f"tln-{idx + 1}",
                "page": idx + 1,
                "title": f"Page {idx + 1}",
                "text": text,
                "figures_count": page_figures,
                "exercises": ex_matches[:10],
            }
            if (not text or len(drawings) > 5) and vectorizer is not None:
                vec = vectorizer.vectorize_page(page, idx + 1, pdf_sha)
                ocr_text = str(vec.get("ocr_text") or vec.get("text") or "").strip()
                svg = str(vec.get("svg") or "").strip()
                diagram_type = vec.get("diagram_type")
                if not node["text"] and ocr_text:
                    node["text"] = ocr_text
                if svg:
                    node["svg"] = svg
                if diagram_type:
                    node["diagram_type"] = diagram_type
                if ocr_text or svg or diagram_type:
                    node["vectorized"] = True
            total_chars += len(node["text"])
            total_signal += len(node["text"]) + (1 if node.get("svg") or page_figures > 0 else 0)
            nodes.append(node)

    if not nodes or total_signal == 0:
        return [], {}, "OCR_REQUIRED"

    metrics = {
        "source_page_count": len(nodes),
        "figures_count": total_figures,
        "source_exercise_count": total_exercises,
        "insulated_text_chars": total_chars,
        "extractor": "pymupdf",
    }
    return nodes, metrics, None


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
    if payload.get("tlnNodes"):
        pdf_sha = (
            _sha256_file(pdf_path)
            if (pdf_path and pdf_path.exists())
            else hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        )
        tln_nodes = payload["tlnNodes"]
        metrics = {
            "source_page_count": len(tln_nodes),
            "figures_count": sum(int(n.get("figures_count", 0)) for n in tln_nodes),
            "source_exercise_count": sum(len(n.get("exercises", [])) for n in tln_nodes),
            "insulated_text_chars": sum(len(str(n.get("text", ""))) for n in tln_nodes),
            "extractor": "payload",
        }
    elif pdf_path and pdf_path.exists():
        pdf_sha = _sha256_file(pdf_path)
        tln_nodes, metrics, err = _extract_pdf_tln(pdf_path, pdf_sha)
        if err:
            sys.stdout.write(
                json.dumps({
                    "ok": False,
                    "status": err,
                    "error": f"PDF extraction failed: {err}",
                    "input_pdf_sha256": pdf_sha,
                })
            )
            return
    else:
        sys.stdout.write(
            json.dumps({
                "ok": False,
                "status": "INPUT_MISSING",
                "error": f"Source PDF not found: {pdf_raw}",
            })
        )
        return

    policy = _load_policy_xlsx(Path(xlsx_raw))
    out = {
        "ok": True,
        "input_pdf_sha256": pdf_sha,
        "tln_nodes": tln_nodes,
        "metrics": metrics,
        "policy": policy,
    }
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
