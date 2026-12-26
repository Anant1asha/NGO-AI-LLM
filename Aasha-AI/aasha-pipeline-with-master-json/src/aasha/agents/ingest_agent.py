"""IngestAgent — Stage 1: PDF Ingestion.

Extracts structured text, images, and page-level layout from a PDF using PyMuPDF.
Output: raw_extract.json
"""

from __future__ import annotations

import base64
import io
import logging
import re
from pathlib import Path
from typing import Any

from .base import BaseAgent

logger = logging.getLogger(__name__)

# Shared NCERT/CBSE exercise & primary activity heading pattern (mirrors book_to_html_compiler._count_source_exercises)
_EXERCISE_ITEM_RE = re.compile(
    r"(?im)^\s*(?:"
    r"(?:(?:Exercise|Question|Q\.?|प्रश्न)\s*\d+(?:\.\d+)?[:.)]?|\d+\.)\s+.+"
    r"|(?:Let\s+us\s+Do|Let['’]s\s+Do|Project\s+Work|Try\s+These|Practice\s+Time|अभ्यास)\s*[:.]?\s*$"
    r"|Match\s+the\s+.{5,}"
    r")"
)
_EXERCISE_HEADING_RE = re.compile(
    r"(?im)^\s*((?:Exercise|प्रश्नावली)\s+[\d.]+|(?:Let\s+us\s+Do|Let['’]s\s+Do|Project\s+Work|Try\s+These|Practice\s+Time|अभ्यास)\s*[:.]?\s*$|Match\s+the\s+.{5,})"
)


class IngestAgent(BaseAgent):
    """Extracts structured text from a PDF textbook."""

    def __init__(self):
        super().__init__(name="IngestAgent", stage="ingest", llm=None)

    @property
    def requires_llm(self) -> bool:
        return False


    def _extract_pdf_fallback(self, pdf_path: Path) -> dict[str, Any]:
        """Deterministic PDF extraction using pypdf, pdfplumber tables, and pypdfium2+pytesseract OCR fallback."""
        import hashlib

        source_sha256 = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        pages_meta: list[dict[str, Any]] = []
        try:
            import pypdf
            reader = pypdf.PdfReader(str(pdf_path))
            for i, pg in enumerate(reader.pages):
                txt = (pg.extract_text() or "").strip()
                method = "pypdf"
                if len(txt) < 20:
                    try:
                        import pypdfium2 as pdfium
                        import pytesseract
                        pdf_doc = pdfium.PdfDocument(str(pdf_path))
                        bmp = pdf_doc[i].render(scale=2.0)
                        pil_img = bmp.to_pil()
                        ocr_txt = (pytesseract.image_to_string(pil_img) or "").strip()
                        if ocr_txt:
                            txt = ocr_txt
                            method = "ocr_pytesseract"
                        pdf_doc.close()
                    except Exception:
                        pass
                pages_meta.append({"text": txt, "extraction_method": method, "tables": []})
        except Exception:
            raw = pdf_path.read_bytes().decode("latin-1", errors="ignore")
            chunks = re.findall(r"\(([^()]{3,})\)", raw)
            cleaned = [re.sub(r"\\(.)", r"\1", c).strip() for c in chunks]
            pages_meta = [{"text": "\n".join(c for c in cleaned if any(ch.isalpha() for ch in c)), "extraction_method": "raw_stream", "tables": []}]

        # Deterministic table extraction: pdfplumber first, PyMuPDF find_tables fallback
        try:
            import pdfplumber
            with pdfplumber.open(str(pdf_path)) as plumb:
                for i, p_obj in enumerate(plumb.pages):
                    if i < len(pages_meta):
                        tbls = p_obj.extract_tables() or []
                        if tbls:
                            pages_meta[i]["tables"] = tbls
        except Exception:
            pass

        if any(not m["tables"] for m in pages_meta):
            try:
                import pymupdf
                doc = pymupdf.open(str(pdf_path))
                for i, pg in enumerate(doc):
                    if i < len(pages_meta) and not pages_meta[i]["tables"]:
                        found = pg.find_tables()
                        extracted = [t.extract() for t in (found.tables or [])]
                        if extracted:
                            pages_meta[i]["tables"] = extracted
                doc.close()
            except Exception:
                pass

        pages = []
        headings = []
        exercises = []
        source_exercise_count = 0
        for idx, meta in enumerate(pages_meta, 1):
            text = meta["text"]
            lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
            blocks = []
            for ln in lines:
                btype = "heading" if (len(ln) < 80 and (ln.istitle() or ln.isupper() or re.match(r"^(?:Chapter|Section|Exercise|\d+\.\d+)\b", ln, re.I))) else "text"
                if btype == "heading":
                    headings.append({"text": ln, "page": idx, "level": 1})
                blocks.append({"x0": 0.0, "y0": 0.0, "x1": 600.0, "y1": 20.0, "text": ln, "type": btype})
            ex_matches = [m.strip() for m in _EXERCISE_ITEM_RE.findall(text)]
            if ex_matches:
                source_exercise_count += len(ex_matches)
                exercises.append({"page": idx, "heading": f"Exercises p.{idx}", "questions": ex_matches[:50]})
            pages.append({
                "page_num": idx,
                "text": text,
                "extraction_method": meta["extraction_method"],
                "tables": meta["tables"],
                "blocks": blocks,
                "images": [],
            })
        table_count = sum(len(pg["tables"]) for pg in pages)
        return {
            "source_file": pdf_path.name,
            "source_sha256": source_sha256,
            "page_count": len(pages),
            "source_exercise_count": source_exercise_count,
            "table_count": table_count,
            "pages": pages,
            "headings": headings,
            "exercises": exercises,
            "figures": [],
        }

    def run(self, work_dir: Path, context: dict[str, Any]) -> dict[str, Any]:
        pdf_path = Path(context.get("pdf_path", work_dir / "source.pdf"))
        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF not found: {pdf_path}")

        self.log(f"Opening PDF: {pdf_path.name}")

        try:
            import pymupdf as fitz  # PyMuPDF (modern API)
        except ImportError:
            self.log("PyMuPDF (fitz) unavailable; using fallback PDF extractor")
            raw_extract = self._extract_pdf_fallback(pdf_path)
            output_path = self._write_json(work_dir, "raw_extract.json", raw_extract)
            return {
                "output_file": str(output_path),
                "page_count": raw_extract["page_count"],
                "heading_count": len(raw_extract["headings"]),
                "figure_count": 0,
            }

        import hashlib
        source_sha256 = hashlib.sha256(pdf_path.read_bytes()).hexdigest()
        doc = fitz.open(str(pdf_path))
        page_count = len(doc)

        pages = []
        headings = []
        exercises = []
        figures = []

        # Collect font sizes for heading detection
        all_sizes = []
        for page in doc:
            blocks = page.get_text("dict")["blocks"]
            for block in blocks:
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line["spans"]:
                            all_sizes.append(span["size"])
        median_size = sorted(all_sizes)[len(all_sizes) // 2] if all_sizes else 12.0

        source_exercise_count = 0
        for page_num, page in enumerate(doc, 1):
            text = page.get_text("text")
            extraction_method = "pymupdf"
            if len(text.strip()) < 20:
                try:
                    import io
                    import pytesseract
                    from PIL import Image
                    pix_ocr = page.get_pixmap(dpi=200)
                    img_ocr = Image.open(io.BytesIO(pix_ocr.tobytes("png")))
                    ocr_txt = pytesseract.image_to_string(img_ocr) or ""
                    if ocr_txt.strip():
                        text = ocr_txt
                        extraction_method = "ocr_pytesseract"
                except Exception as e:
                    logger.warning(f"OCR fallback failed on page {page_num}: {e}")
            page_tables = []
            try:
                found = page.find_tables()
                page_tables = [t.extract() for t in (found.tables or [])]
            except Exception:
                pass
            blocks_raw = page.get_text("dict")["blocks"]

            # Sort blocks by position (column then vertical)
            page_blocks = []
            for block in blocks_raw:
                if "lines" in block:
                    block_text = " ".join(
                        span["text"]
                        for line in block["lines"]
                        for span in line["spans"]
                    ).strip()
                    if block_text:
                        block_type = "text"
                        max_size = max(
                            (span["size"] for line in block["lines"] for span in line["spans"]),
                            default=12.0,
                        )
                        if max_size > median_size * 1.2 and len(block_text) < 100:
                            block_type = "heading"
                            headings.append({
                                "text": block_text,
                                "page": page_num,
                                "level": 1 if max_size > median_size * 1.5 else 2,
                            })
                        page_blocks.append({
                            "x0": block["bbox"][0],
                            "y0": block["bbox"][1],
                            "x1": block["bbox"][2],
                            "y1": block["bbox"][3],
                            "text": block_text,
                            "type": block_type,
                        })

            # Extract images
            page_images = []
            for img_idx, img in enumerate(page.get_images(full=True)):
                try:
                    xref = img[0]
                    pix = fitz.Pixmap(doc, xref)
                    if pix.width > 800:
                        ratio = 800 / pix.width
                        pix = fitz.Pixmap(doc, xref)
                        # Downsample
                        new_w = int(pix.width * ratio)
                        new_h = int(pix.height * ratio)
                        pix = fitz.Pixmap(pix, 0) if pix.colorspace.n >= 4 else pix

                    img_bytes = pix.tobytes("png")
                    b64 = base64.b64encode(img_bytes).decode("ascii")
                    ref = f"img_p{page_num}_{img_idx}"
                    page_images.append({
                        "ref": ref,
                        "width": pix.width,
                        "height": pix.height,
                        "b64": b64,
                    })
                    figures.append({
                        "page": page_num,
                        "caption": "",
                        "image_ref": ref,
                    })
                except Exception as e:
                    logger.warning(f"Image extraction failed on page {page_num}: {e}")

            # Detect exercises (numbered questions and NCERT primary activity headings)
            ex_matches = [m.strip() for m in _EXERCISE_ITEM_RE.findall(text)]
            if ex_matches:
                source_exercise_count += len(ex_matches)
                # Find exercise or primary activity heading
                ex_heading_match = _EXERCISE_HEADING_RE.search(text)
                exercises.append({
                    "page": page_num,
                    "heading": ex_heading_match.group(1).strip() if ex_heading_match else f"Exercises p.{page_num}",
                    "questions": ex_matches[:50],
                })

            pages.append({
                "page_num": page_num,
                "text": text,
                "extraction_method": extraction_method,
                "tables": page_tables,
                "blocks": page_blocks,
                "images": page_images,
            })

        doc.close()

        table_count = sum(len(pg["tables"]) for pg in pages)
        raw_extract = {
            "source_file": pdf_path.name,
            "source_sha256": source_sha256,
            "page_count": page_count,
            "source_exercise_count": source_exercise_count,
            "table_count": table_count,
            "pages": pages,
            "headings": headings,
            "exercises": exercises,
            "figures": figures,
        }

        output_path = self._write_json(work_dir, "raw_extract.json", raw_extract)
        self.log(
            f"Extracted {page_count} pages, {len(headings)} headings, "
            f"{len(figures)} figures, {len(exercises)} exercise sections"
        )

        return {
            "output_file": str(output_path),
            "page_count": page_count,
            "heading_count": len(headings),
            "figure_count": len(figures),
        }
