"""
Book-to-HTML5 Compiler (Offline, Gate-Verified, Zero-External-URL)
Converts uploaded PDFs (including scanned PDFs via pdftoppm + tesseract OCR) or
textbook text into pre-embedded offline HTML5 Learn + Arena modules that pass
`scripts/verify-gate.mjs` (<= 20 MiB, 0 external URLs) and
`Aasha-AI/aasha-pipeline-with-master-json/qa/run_qa.js`.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html as html_lib
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Tuple

MAX_CHILD_HTML_BYTES = 20_971_520
MAX_EMBEDDED_FIGURES = 8
MAX_FIGURE_BYTES = 262_144  # 256 KiB per image
MIN_PAGE_TEXT_CHARS = 80
REPO_ROOT = Path(__file__).resolve().parents[3]
PIPELINE_ROOT = REPO_ROOT / "Aasha-AI" / "aasha-pipeline-with-master-json"

CHAPTER_HEADER_RE = re.compile(
    r"^\s*(?:Chapter|Unit|Lesson|Module|पाठ|अध्याय)\s*([0-9]+|[IVXLC]+)\s*[:.\-–—]?\s*(.*)$",
    re.IGNORECASE | re.MULTILINE,
)

AVR_WIDGET_RULES: List[Tuple[str, str, Tuple[str, ...]]] = [
    (
        "AVR-P302",
        "Fraction Strip",
        ("fraction", "ratio", "decimal", "percent", "roti", "pizza", "denominator", "numerator", "half", "quarter"),
    ),
    (
        "AVR-P303",
        "Shape Transformer",
        ("shape", "geometry", "triangle", "circle", "polygon", "area", "perimeter", "angle", "symmetry", "mensuration"),
    ),
    (
        "AVR-P301",
        "Number Line Marker",
        ("number line", "integer", "negative", "counting", "addition", "subtraction", "linear", "algebra", "arithmetic", "equation"),
    ),
    (
        "AVR-P304",
        "Timeline Scrubber",
        ("history", "timeline", "dynasty", "century", "independence", "war", "civics", "social", "constitution"),
    ),
    (
        "AVR-P305",
        "Process Branch",
        ("evaporation", "condensation", "water cycle", "photosynthesis", "digestion", "respiration", "process", "reaction", "conservation"),
    ),
    (
        "AVR-P306",
        "Hotspot Reveal",
        ("anatomy", "cell", "organ", "plant", "flower", "solar system", "map", "geography", "diagram", "structure"),
    ),
    (
        "AVR-P307",
        "Layer Reveal",
        ("layer", "earth", "crust", "mantle", "atmosphere", "soil", "heat", "conduction", "convection", "radiation", "thermometer", "ecosystem"),
    ),
    (
        "AVR-P310",
        "Distance Ruler",
        ("distance", "ruler", "measurement", "length", "centimeter", "meter"),
    ),
    (
        "AVR-P311",
        "Particle Temperature",
        ("temperature", "thermal", "kinetic", "particle", "solid", "liquid", "gas"),
    ),
    (
        "AVR-P312",
        "Particle Diffusion",
        ("diffusion", "osmosis", "concentration"),
    ),
    (
        "AVR-P313",
        "Atom Builder",
        ("atom", "proton", "neutron", "electron", "nucleus", "element"),
    ),
    (
        "AVR-P314",
        "Switch Circuit",
        ("circuit", "switch", "electricity", "current", "voltage", "resistance", "ohm", "bulb", "battery"),
    ),
    (
        "AVR-P315",
        "Logic Gate",
        ("logic gate", "boolean", "binary"),
    ),
    (
        "AVR-P317",
        "Parameterized Spring",
        ("friction", "force", "spring", "elasticity", "hooke", "tension", "mechanics"),
    ),
    (
        "AVR-P319",
        "Projectile Explorer",
        ("projectile", "trajectory", "gravity", "velocity", "kinematics"),
    ),
    (
        "AVR-P320",
        "Bar Data Manipulator",
        ("bar chart", "statistics", "frequency", "probability", "mean", "median", "mode"),
    ),
]


def _sanitize_external_urls(text: str) -> str:
    cleaned = re.sub(
        r"https?://(?!www\.w3\.org/)[^\s\"'`<>)]+",
        "offline://aasha-resource",
        text,
    )
    cleaned = re.sub(
        r"""((?:src|href)\s*=\s*["'])//(?!www\.w3\.org/)[^"']+""",
        r"\1offline://aasha-resource",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def _count_source_exercises(text: str) -> int:
    if not text:
        return 0
    matches = re.findall(
        r"(?im)^\s*(?:(?:Exercise|Question|Q\.?|प्रश्न)\s*\d+(?:\.\d+)?[:.)]?|\d+\.)\s+.+",
        text,
    )
    return len(matches)


def validate_bilingual_qa_contracts(
    qa_items: List[Dict[str, Any]],
    source_exercise_count: int = 0,
) -> Dict[str, Any]:
    errors: List[str] = []
    if not qa_items:
        errors.append("EMPTY_ASSESSMENT_CONTRACT: qa_items is empty")
        return {"passed": False, "errors": errors}

    if source_exercise_count > 0 and len(qa_items) < source_exercise_count:
        errors.append(
            f"SOURCE_EXERCISE_COUNT_MISMATCH: contract={len(qa_items)} < source={source_exercise_count}"
        )

    for idx, q in enumerate(qa_items):
        qid = str(q.get("id") or f"Q{idx + 1}")
        opts_en = q.get("options_en") or []
        if len(opts_en) < 2:
            errors.append(f"{qid}: insufficient options ({len(opts_en)})")
            continue
        c_idx = q.get("correct_index")
        if not isinstance(c_idx, int) or not (0 <= c_idx < len(opts_en)):
            errors.append(f"{qid}: invalid or missing correct_index ({c_idx!r})")
            continue
        hint_txt = str(q.get("hint_en") or q.get("hint") or "").strip().lower()
        correct_txt = str(opts_en[c_idx]).strip().lower()
        if hint_txt and len(correct_txt) >= 3 and re.search(rf"\b{re.escape(correct_txt)}\b", hint_txt):
            errors.append(f"{qid}: HINT_SPOILER_LEAK: hint reveals correct answer verbatim")

    return {"passed": len(errors) == 0, "errors": errors}


def _enhance_learn_html_with_lle(
    html: str,
    spec: Dict[str, Any],
    chapter_id: str,
    title: str,
) -> str:
    hi_lines: List[str] = []
    for c in (spec.get("ncert_material") or {}).get("concepts") or []:
        if c.get("body_hi"):
            hi_lines.append(str(c["body_hi"]))
    for q in spec.get("bilingual_qa") or []:
        if q.get("hi"):
            hi_lines.append(str(q["hi"]))
    hi_json = json.dumps(hi_lines or [title], ensure_ascii=False)
    lle_block = f"""
<div id="wp" style="display:none"></div>
<button id="aashaHiAllBtn" type="button">HI</button>
<script>
(function(){{
  const HI_LINES = {hi_json};
  function wrapWords(el){{
    if (!el || el.dataset.lleWrapped === "1" || el.closest(".gopt,.opt,button")) return;
    el.dataset.lleWrapped = "1";
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let n;
    while ((n = walker.nextNode())) {{
      const parent = n.parentElement;
      if (!parent || /SCRIPT|STYLE|BUTTON|INPUT|TEXTAREA|CODE/.test(parent.tagName) || parent.closest(".gopt,.opt,button")) continue;
      if (n.nodeValue && /[A-Za-z]{{3,}}/.test(n.nodeValue)) nodes.push(n);
    }}
  }}
  function attachHiToggles(){{
    const blocks = Array.from(document.querySelectorAll("p, .step-body, .card-body, li")).slice(0, 24);
    blocks.forEach((el, idx) => {{
      if (el.closest("#wp,#aashaTeachModal,.gopt,.opt,button") || el.querySelector(".hiBtn")) return;
      const hiText = HI_LINES[idx % Math.max(1, HI_LINES.length)] || "";
      if (!hiText) return;
      const b = document.createElement("button");
      b.className = "hiBtn";
      b.textContent = "HI";
      el.appendChild(b);
    }});
  }}
  if (typeof window.speechSynthesis !== "undefined") {{ /* offline TTS hook */ }}
  wrapWords(document.body);
  attachHiToggles();
}})();
</script>
"""
    if "</body>" in html:
        return html.replace("</body>", lle_block + "</body>", 1)
    return html + lle_block


def _safe_json_for_script(val: Any) -> str:
    return json.dumps(val, ensure_ascii=False).replace("</", "<\\/")


def _ocr_pdf_page(pdf_path: Path, page_num: int) -> str:
    """Render a single 1-indexed PDF page via pdftoppm and OCR via tesseract."""
    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_path = Path(tmp_dir)
            prefix = tmp_path / "page"
            render_proc = subprocess.run(
                [
                    "pdftoppm",
                    "-png",
                    "-r",
                    "150",
                    "-f",
                    str(page_num),
                    "-l",
                    str(page_num),
                    str(pdf_path),
                    str(prefix),
                ],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if render_proc.returncode != 0:
                return ""
            pngs = sorted(tmp_path.glob("page*.png"))
            if not pngs:
                return ""
            png_path = pngs[0]
            for lang in ("eng+hin", "eng"):
                ocr_proc = subprocess.run(
                    ["tesseract", str(png_path), "stdout", "-l", lang],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                if ocr_proc.returncode == 0 and ocr_proc.stdout.strip():
                    return ocr_proc.stdout.strip()
    except Exception:
        pass

    # Fallback to PyMuPDF (fitz) + RapidOCR / DeepOfflineVectorizer when pdftoppm/tesseract are unavailable
    try:
        import fitz  # type: ignore

        doc = fitz.open(str(pdf_path))
        if 1 <= page_num <= len(doc):
            page = doc[page_num - 1]
            pix = page.get_pixmap(dpi=150)
            png_bytes = pix.tobytes("png")
            try:
                from rapidocr_onnxruntime import RapidOCR  # type: ignore

                ocr = RapidOCR()
                result, _ = ocr(png_bytes)
                if result:
                    lines = [str(item[1]).strip() for item in result if len(item) >= 2 and str(item[1]).strip()]
                    if lines:
                        return "\n".join(lines)
            except Exception:
                pass
    except Exception:
        return ""
    return ""


def _extract_pdf_pages(input_path: Path, max_pages: int | None = None) -> List[str]:
    """Extract text page-by-page from a PDF (all pages by default), with OCR fallback when a page has < 80 chars."""
    pages_text: List[str] = []
    num_pages = 0

    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(input_path))
        num_pages = len(reader.pages) if max_pages is None else min(len(reader.pages), max_pages)
        for idx in range(num_pages):
            txt = (reader.pages[idx].extract_text() or "").strip()
            pages_text.append(txt)
    except Exception:
        pages_text = []

    if not pages_text:
        try:
            import fitz  # type: ignore

            doc = fitz.open(str(input_path))
            num_pages = len(doc) if max_pages is None else min(len(doc), max_pages)
            for idx in range(num_pages):
                pages_text.append((doc[idx].get_text("text") or "").strip())
        except Exception:
            pages_text = []

    # Try pdfplumber for any missing or short (< 80 chars) pages
    if not pages_text or any(len(p) < MIN_PAGE_TEXT_CHARS for p in pages_text):
        try:
            import pdfplumber  # type: ignore

            with pdfplumber.open(str(input_path)) as pdf:
                plumber_count = len(pdf.pages) if max_pages is None else min(len(pdf.pages), max_pages)
                if not pages_text:
                    pages_text = ["" for _ in range(plumber_count)]
                for idx in range(min(len(pages_text), plumber_count)):
                    if len(pages_text[idx]) < MIN_PAGE_TEXT_CHARS:
                        p_txt = (pdf.pages[idx].extract_text() or "").strip()
                        if len(p_txt) > len(pages_text[idx]):
                            pages_text[idx] = p_txt
        except Exception:
            pass

    # Scanned-PDF OCR fallback for any page still yielding < 80 characters
    for idx in range(len(pages_text)):
        if len(pages_text[idx]) < MIN_PAGE_TEXT_CHARS:
            ocr_txt = _ocr_pdf_page(input_path, idx + 1)
            if len(ocr_txt) > len(pages_text[idx]):
                pages_text[idx] = ocr_txt

    cleaned = [_sanitize_external_urls(p.strip()) for p in pages_text if p and p.strip()]
    if cleaned:
        return cleaned


def _count_source_exercises(text: str) -> int:
    if not text:
        return 0
    matches = re.findall(
        r"(?im)^\s*(?:(?:Exercise|Question|Q\.?|प्रश्न)\s*\d+(?:\.\d+)?[:.)]?|\d+\.)\s+.+",
        text,
    )
    return len(matches)


def validate_bilingual_qa_contracts(
    qa_items: List[Dict[str, Any]],
    source_exercise_count: int = 0,
) -> Dict[str, Any]:
    errors: List[str] = []
    if not qa_items:
        errors.append("EMPTY_ASSESSMENT_CONTRACT: qa_items is empty")
        return {"passed": False, "errors": errors}

    if source_exercise_count > 0 and len(qa_items) < source_exercise_count:
        errors.append(
            f"SOURCE_EXERCISE_COUNT_MISMATCH: contract={len(qa_items)} < source={source_exercise_count}"
        )

    for idx, q in enumerate(qa_items):
        qid = str(q.get("id") or f"Q{idx + 1}")
        opts_en = q.get("options_en") or []
        if len(opts_en) < 2:
            errors.append(f"{qid}: insufficient options ({len(opts_en)})")
            continue
        c_idx = q.get("correct_index")
        if not isinstance(c_idx, int) or not (0 <= c_idx < len(opts_en)):
            errors.append(f"{qid}: invalid or missing correct_index ({c_idx!r})")
            continue
        hint_txt = str(q.get("hint_en") or q.get("hint") or "").strip().lower()
        correct_txt = str(opts_en[c_idx]).strip().lower()
        if hint_txt and len(correct_txt) >= 3 and re.search(rf"\b{re.escape(correct_txt)}\b", hint_txt):
            errors.append(f"{qid}: HINT_SPOILER_LEAK: hint reveals correct answer verbatim")

    return {"passed": len(errors) == 0, "errors": errors}


def _enhance_learn_html_with_lle(
    html: str,
    spec: Dict[str, Any],
    chapter_id: str,
    title: str,
) -> str:
    hi_lines: List[str] = []
    for c in (spec.get("ncert_material") or {}).get("concepts") or []:
        if c.get("body_hi"):
            hi_lines.append(str(c["body_hi"]))
    for q in spec.get("bilingual_qa") or []:
        if q.get("hi"):
            hi_lines.append(str(q["hi"]))
    hi_json = json.dumps(hi_lines or [title], ensure_ascii=False)
    lle_block = f"""
<div id="wp" style="display:none"></div>
<button id="aashaHiAllBtn" type="button">HI</button>
<script>
(function(){{
  const HI_LINES = {hi_json};
  function wrapWords(el){{
    if (!el || el.dataset.lleWrapped === "1" || el.closest(".gopt,.opt,button")) return;
    el.dataset.lleWrapped = "1";
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
    const nodes = [];
    let n;
    while ((n = walker.nextNode())) {{
      const parent = n.parentElement;
      if (!parent || /SCRIPT|STYLE|BUTTON|INPUT|TEXTAREA|CODE/.test(parent.tagName) || parent.closest(".gopt,.opt,button")) continue;
      if (n.nodeValue && /[A-Za-z]{{3,}}/.test(n.nodeValue)) nodes.push(n);
    }}
  }}
  function attachHiToggles(){{
    const blocks = Array.from(document.querySelectorAll("p, .step-body, .card-body, li")).slice(0, 24);
    blocks.forEach((el, idx) => {{
      if (el.closest("#wp,#aashaTeachModal,.gopt,.opt,button") || el.querySelector(".hiBtn")) return;
      const hiText = HI_LINES[idx % Math.max(1, HI_LINES.length)] || "";
      if (!hiText) return;
      const b = document.createElement("button");
      b.className = "hiBtn";
      b.textContent = "HI";
      el.appendChild(b);
    }});
  }}
  if (typeof window.speechSynthesis !== "undefined") {{ /* offline TTS hook */ }}
  wrapWords(document.body);
  attachHiToggles();
}})();
</script>
"""
    if "</body>" in html:
        return html.replace("</body>", lle_block + "</body>", 1)
    return html + lle_block

    # Only a structurally readable PDF may fall back to raw byte salvage; a corrupt
    # stream must fail closed instead of compiling scraped binary noise.
    try:
        from pypdf import PdfReader  # type: ignore

        if len(PdfReader(str(input_path), strict=True).pages) == 0:
            return []
    except Exception:
        return []

    # Last-resort raw byte printable fallback
    try:
        raw = input_path.read_bytes()
        decoded = raw.decode("utf-8", errors="ignore")
        printable = re.findall(r"[A-Za-z0-9\u0900-\u097F ,.;:?!()\-/\n]{12,}", decoded)
        if printable:
            return [_sanitize_external_urls("\n".join(printable[:40]))]
    except Exception:
        pass
    return []


def extract_pdf_figures(
    input_path: Path | None,
    max_images: int = MAX_EMBEDDED_FIGURES,
    max_bytes_per_image: int = MAX_FIGURE_BYTES,
) -> List[Dict[str, Any]]:
    """Extract embedded images from PDF pages as data:image/...;base64,... URIs."""
    if not input_path or not input_path.exists() or input_path.suffix.lower() != ".pdf":
        return []

    figures: List[Dict[str, Any]] = []
    ext_to_mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
    }
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(input_path))
        for page_num, page in enumerate(reader.pages, start=1):
            for img in getattr(page, "images", []):
                data = getattr(img, "data", b"")
                if not data or len(data) > max_bytes_per_image:
                    continue
                img_name = str(getattr(img, "name", f"figure_{len(figures) + 1}.png"))
                suffix = Path(img_name).suffix.lower()
                mime = ext_to_mime.get(suffix, "image/png")
                b64 = base64.b64encode(data).decode("ascii")
                figures.append(
                    {
                        "id": f"fig_{len(figures) + 1}",
                        "page": page_num,
                        "name": _sanitize_external_urls(img_name),
                        "mime_type": mime,
                        "bytes": len(data),
                        "data_uri": f"data:{mime};base64,{b64}",
                    }
                )
                if len(figures) >= max_images:
                    return figures
    except Exception:
        pass
    return figures


def extract_text_from_input(
    input_path: Path | None = None,
    book_text: str | None = None,
    fallback_title: str = "Interactive Chapter",
    subject: str = "science",
    grade: int = 8,
    board: str = "NCERT",
) -> str:
    if book_text and book_text.strip():
        return _sanitize_external_urls(book_text.strip())

    if input_path and input_path.exists():
        if input_path.suffix.lower() == ".pdf":
            pages = _extract_pdf_pages(input_path)
            if pages:
                return "\n\n".join(pages)
        else:
            raw_txt = input_path.read_text(encoding="utf-8", errors="ignore").strip()
            if raw_txt:
                return _sanitize_external_urls(raw_txt)

    return (
        f"{board} Class {grade} {subject.title()} — {fallback_title}.\n"
        f"Core learning objectives: Understand key principles of {fallback_title}, "
        f"observe cause-and-effect relationships in daily life, and verify calculations step by step."
    )


def extract_book_chapters(
    input_path: Path | None = None,
    book_text: str | None = None,
    fallback_title: str = "Interactive Chapter",
    subject: str = "science",
    grade: int = 8,
    board: str = "NCERT",
) -> List[Dict[str, Any]]:
    """Split multi-chapter books into ordered chapter dicts, preserving single-chapter books as 1 entry."""
    pages: List[str] = []
    if book_text and book_text.strip():
        raw_text = _sanitize_external_urls(book_text.strip())
        pages = [p.strip() for p in raw_text.split("\f") if p.strip()] or [raw_text]
    elif input_path and input_path.exists():
        if input_path.suffix.lower() == ".pdf":
            pages = _extract_pdf_pages(input_path)
        else:
            raw_txt = _sanitize_external_urls(input_path.read_text(encoding="utf-8", errors="ignore").strip())
            if raw_txt:
                pages = [p.strip() for p in raw_txt.split("\f") if p.strip()] or [raw_txt]

    if not pages:
        if input_path is not None:
            return []
        fallback = extract_text_from_input(
            input_path=None,
            book_text=None,
            fallback_title=fallback_title,
            subject=subject,
            grade=grade,
            board=board,
        )
        return [{"chapter_number": 1, "title": fallback_title, "text": fallback}]

    full_text = "\n\n".join(pages)
    matches = list(CHAPTER_HEADER_RE.finditer(full_text))

    if len(matches) >= 2:
        chapters: List[Dict[str, Any]] = []
        for idx, m in enumerate(matches):
            start = m.start()
            end = matches[idx + 1].start() if idx + 1 < len(matches) else len(full_text)
            chunk = full_text[start:end].strip()
            if not chunk:
                continue
            ch_num_raw = m.group(1).strip()
            ch_subtitle = m.group(2).strip()
            ch_title = ch_subtitle or f"{fallback_title} (Chapter {ch_num_raw})"
            chapters.append(
                {
                    "chapter_number": len(chapters) + 1,
                    "chapter_label": ch_num_raw,
                    "title": ch_title[:120],
                    "text": chunk,
                }
            )
        if chapters:
            return chapters

    # If explicit form-feed page breaks exist in text input and >1 non-empty page
    if len(pages) > 1 and (book_text and "\f" in book_text):
        chapters = []
        for idx, p in enumerate(pages, start=1):
            first_line = p.splitlines()[0].strip() if p.splitlines() else ""
            ch_title = first_line[:80] if 4 <= len(first_line) <= 80 else f"{fallback_title} — Part {idx}"
            chapters.append({"chapter_number": idx, "title": ch_title, "text": p})
        return chapters

    # Single-chapter book
    single_title = fallback_title
    if len(matches) == 1:
        sub = matches[0].group(2).strip()
        if sub:
            single_title = sub[:120]
    return [{"chapter_number": 1, "title": single_title, "text": full_text}]


def _split_sections_from_text(
    text: str,
    topic: str,
    subject: str,
    grade: int,
    board: str,
) -> Dict[str, Any]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if len(p.strip()) >= 20]
    if not paragraphs:
        paragraphs = [
            " ".join(lines[i : i + 3])
            for i in range(0, max(1, len(lines)), 3)
        ]

    concepts: List[Dict[str, str]] = []
    for idx, para in enumerate(paragraphs[:4]):
        snippet = para[:420]
        concepts.append(
            {
                "title_en": f"Concept {idx + 1}: {topic}",
                "title_hi": f"मुख्य बिंदु {idx + 1}: {topic}",
                "body_en": snippet,
                "body_hi": f"{board} कक्षा {grade} ({subject.title()}) — {topic} का मुख्य सिद्धांत।",
            }
        )

    if not concepts:
        concepts.append(
            {
                "title_en": f"Core Idea: {topic}",
                "title_hi": f"मुख्य विचार: {topic}",
                "body_en": text[:420],
                "body_hi": f"{board} कक्षा {grade} — {topic}।",
            }
        )

    worked_examples = [
        {
            "q": f"Apply the core principle of {topic} to a Class {grade} {subject.title()} problem.",
            "sol": paragraphs[0][:240] if paragraphs else f"Identify the given values, apply the {topic} rule, and verify units.",
        }
    ]

    learning_outcomes = [
        f"{board} Class {grade} {subject.title()}: Explain and apply {topic}.",
        f"Analyze real-world examples of {topic} using step-by-step reasoning.",
    ]

    return {
        "chapter_ref": f"{board} Class {grade} {subject.title()} • NEP 2020",
        "learning_outcomes": learning_outcomes,
        "inquiry_hook_en": f"How does {topic} work in real-world situations around you?",
        "inquiry_hook_hi": f"हमारे दैनिक जीवन में {topic} कैसे काम करता है?",
        "concepts": concepts,
        "iks_note": f"Indian knowledge traditions and practical applications connected to {topic}.",
        "worked_examples": worked_examples,
        "glossary": [
            {"en": topic, "hi": topic},
            {"en": subject.title(), "hi": "विषय"},
        ],
        "svg_diagram": (
            '<svg viewBox="0 0 320 90" width="100%" height="90">'
            '<rect x="16" y="14" width="288" height="62" rx="10" fill="#1e293b" stroke="#38bdf8"/>'
            f'<text x="32" y="50" fill="#38bdf8" font-size="13">{html_lib.escape(topic[:36])}</text>'
            "</svg>"
        ),
    }


def _extract_numeric_perseus_qa(
    text: str,
    chapter_id: str,
    topic: str,
    grade: int,
) -> List[Dict[str, Any]]:
    """Deterministically build Perseus numeric-input questions from numbers/fractions in the book text."""
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if 20 <= len(s.strip()) <= 200]
    numeric_qas: List[Dict[str, Any]] = []
    num_pat = re.compile(r"(?<![A-Za-z0-9_])(\d+\s*/\s*\d+|\d+(?:\.\d+)?)(?![A-Za-z0-9_])")

    for sent in sentences:
        # Skip chapter header numbers like "Chapter 1"
        if re.match(r"^(?:Chapter|Unit|Lesson|पाठ)\s+\d+", sent, re.IGNORECASE):
            continue
        matches = list(num_pat.finditer(sent))
        if not matches:
            continue
        # Pick the last number in the sentence (often the result/measurement)
        m = matches[-1]
        raw_num = m.group(1).replace(" ", "")
        try:
            if "/" in raw_num:
                p, q_den = raw_num.split("/", 1)
                if float(q_den) == 0:
                    continue
                target_val = float(p) / float(q_den)
            else:
                target_val = float(raw_num)
        except ValueError:
            continue

        masked = sent[: m.start()] + "[ ___ ]" + sent[m.end() :]
        d1 = str(round(target_val + 2, 2)).rstrip("0").rstrip(".")
        d2 = str(round(max(0.0, target_val - 1), 2)).rstrip("0").rstrip(".")
        if d1 == raw_num:
            d1 = str(round(target_val + 5, 2)).rstrip("0").rstrip(".")
        if d2 == raw_num or d2 == d1:
            d2 = str(round(target_val + 3, 2)).rstrip("0").rstrip(".")

        numeric_qas.append(
            {
                "id": f"Q-NUM-{chapter_id}-{len(numeric_qas) + 1}",
                "en": f"Fill in the missing value from the {topic} passage: {masked}",
                "hi": f"{topic} पाठ से छूटा हुआ मान भरें: {masked}",
                "options_en": [raw_num, d1, d2],
                "options_hi": [raw_num, d1, d2],
                "correct_index": 0,
                "numeric_widget": {
                    "enabled": True,
                    "target": round(target_val, 4),
                    "tolerance": 0.05,
                },
                "hints_en": [
                    f"H1: Re-read the {topic} passage carefully for quantities and units.",
                    "H2: Check the relationship between the given numbers in the sentence.",
                    "H3: Estimate the magnitude before selecting or typing your answer.",
                    f"H4: Verify your value in the Class {grade} Perseus numeric input box.",
                ],
                "hints_hi": [
                    f"H1: {topic} पाठ में दी गई मात्राओं और मात्रकों को ध्यान से पढ़ें।",
                    "H2: वाक्य में दी गई संख्याओं के बीच संबंध जाँचें।",
                    "H3: उत्तर चुनने से पहले परिमाण का अनुमान लगाएँ।",
                    f"H4: कक्षा {grade} पर्नियस संख्यात्मक बॉक्स में अपना मान सत्यापित करें।",
                ],
                "m_en": [
                    "",
                    "Misconception check: Re-verify the quantity stated in the passage.",
                    "Misconception check: Check your arithmetic and unit scaling.",
                ],
                "m_hi": [
                    "",
                    "भ्रांति जांच: पाठ में दी गई मात्रा को पुनः सत्यापित करें।",
                    "भ्रांति जांच: अपनी गणना और मात्रक की जांच करें।",
                ],
            }
        )
        if len(numeric_qas) >= 2:
            break
    return numeric_qas


def _build_bilingual_qa_from_text(
    text: str,
    chapter_id: str,
    topic: str,
    subject: str,
    grade: int,
) -> List[Dict[str, Any]]:
    from aasha.orchestrator.k12_curriculum_matrix import generate_k12_bilingual_qa

    base_qa = generate_k12_bilingual_qa(subject, grade, topic, chapter_id=chapter_id)
    sentences = [
        s.strip()
        for s in re.split(r"(?<=[.!?])\s+", text)
        if 25 <= len(s.strip()) <= 180 and not re.match(r"^(?:Chapter|Unit|Lesson|पाठ)\s+\d+$", s.strip(), re.IGNORECASE)
    ]

    custom_qas: List[Dict[str, Any]] = []
    for idx, key_fact in enumerate(sentences[:2], start=1):
        custom_qas.append(
            {
                "id": f"Q{idx}-{chapter_id}-TEXT",
                "en": f"Based on the uploaded {topic} material, which statement is accurate?",
                "hi": f"अपलोड की गई {topic} सामग्री के आधार पर कौन-सा कथन सही है?",
                "options_en": [
                    key_fact,
                    "This concept never depends on underlying rules or units.",
                    "This concept cannot be tested or observed in Class {grade}.",
                ],
                "options_hi": [
                    key_fact,
                    f"{topic} किसी नियम या मात्रक पर निर्भर नहीं करता।",
                    f"{topic} को कक्षा {grade} में जाँचा नहीं जा सकता।",
                ],
                "correct_index": 0,
                "hints_en": [
                    f"H1: Re-read concept card {idx} for {topic}.",
                    "H2: Look for the evidence-based statement rather than an extreme claim.",
                    "H3: Eliminate options that say rules or observation never apply.",
                    "H4: Select the statement drawn directly from the textbook passage.",
                ],
                "hints_hi": [
                    f"H1: {topic} के सिद्धांत कार्ड {idx} को फिर से पढ़ें।",
                    "H2: अतिरंजित कथन के बजाय तथ्य-आधारित विकल्प चुनें।",
                    "H3: उन विकल्पों को हटाएँ जो नियमों को नकारते हैं।",
                    "H4: पाठ से सीधे जुड़े कथन को चुनें।",
                ],
                "m_en": [
                    "",
                    "Misconception: Core principles in this topic follow consistent, observable relationships.",
                    "Misconception: Classroom experiments and worked examples verify these principles.",
                ],
                "m_hi": [
                    "",
                    f"भ्रांति: {topic} निश्चित नियमों का पालन करता है।",
                    "भ्रांति: प्रयोग और उदाहरण इस सिद्धांत को सत्यापित करते हैं।",
                ],
            }
        )

    numeric_qas = _extract_numeric_perseus_qa(text, chapter_id, topic, grade)
    return custom_qas + numeric_qas + list(base_qa)


def _enrich_with_llm_if_online(
    text: str,
    topic: str,
    subject: str,
    grade: int,
    board: str,
    chapter_id: str,
    mode: str = "auto",
) -> Dict[str, Any] | None:
    """
    Optionally enrich lesson sections, key-term glosses, and Perseus Q&A via
    AASHA_9ROUTER_URL or authorized GEMINI_API_KEY (honoring ALLOW_PAID_GEMINI_FALLBACK=false).
    Returns None cleanly when offline, unconfigured, or invalid JSON.
    """
    if mode == "offline":
        return None
    router_url = (os.environ.get("AASHA_9ROUTER_URL") or os.environ.get("NINEROUTER_BASE_URL") or "").strip()
    gemini_allowed = os.environ.get("ALLOW_PAID_GEMINI_FALLBACK", "false").strip().lower() == "true"
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip() if gemini_allowed else ""
    if not router_url and not gemini_key:
        return None

    prompt = (
        f"You are an NCERT/NEP 2020 bilingual curriculum designer for {board} Class {grade} {subject} ({topic}).\n"
        "Return ONLY valid JSON with keys:\n"
        '  "summary_en": string,\n'
        '  "summary_hi": string,\n'
        '  "study_sections": [{"title_en": str, "title_hi": str, "body_en": str, "body_hi": str}],\n'
        '  "key_terms": [{"en": str, "hi": str, "definition": str}],\n'
        '  "worked_examples": [{"q": str, "sol": str}],\n'
        '  "qa_items": [{"en": str, "hi": str, "options_en": [str,str,str], "options_hi": [str,str,str], '
        '"correct_index": 0, "hints_en": [str,str,str,str], "hints_hi": [str,str,str,str], '
        '"m_en": ["", str, str], "m_hi": ["", str, str]}]\n'
        "Rules: 0 external URLs; misconceptions (m_en/m_hi) must never reveal the numeric answer.\n"
        f"Source excerpt:\n{text[:3000]}"
    )

    raw_reply = ""
    try:
        if router_url:
            endpoint = router_url.rstrip("/")
            if not endpoint.endswith("/chat/completions"):
                endpoint = f"{endpoint}/v1/chat/completions"
            payload = json.dumps(
                {
                    "model": os.environ.get("AASHA_9ROUTER_MODEL", "gemini-2.0-flash"),
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                    "response_format": {"type": "json_object"},
                }
            ).encode("utf-8")
            headers = {"Content-Type": "application/json"}
            if gemini_key:
                headers["Authorization"] = f"Bearer {gemini_key}"
            req = urllib.request.Request(endpoint, data=payload, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw_reply = body["choices"][0]["message"]["content"]
        else:
            endpoint = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"gemini-2.0-flash:generateContent?key={gemini_key}"
            )
            payload = json.dumps(
                {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
                }
            ).encode("utf-8")
            req = urllib.request.Request(
                endpoint,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw_reply = body["candidates"][0]["content"]["parts"][0]["text"]
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, IndexError, ValueError):
        return None

    try:
        cleaned = raw_reply.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL).strip()
        parsed = json.loads(cleaned)
    except Exception:
        return None

    if not isinstance(parsed, dict):
        return None
    if not isinstance(parsed.get("study_sections"), list) and not isinstance(parsed.get("qa_items"), list):
        return None

    # Sanitize any accidental external URLs from LLM output
    sanitized_json = _sanitize_external_urls(json.dumps(parsed, ensure_ascii=False))
    validated: Dict[str, Any] = json.loads(sanitized_json)
    for idx, qa in enumerate(validated.get("qa_items") or []):
        if isinstance(qa, dict):
            qa.setdefault("id", f"Q-LLM-{chapter_id}-{idx + 1}")
    return validated


def _query_unified_assets(
    topic: str,
    subject: str,
    text: str,
    repo_root: Path,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Query the local unified SQLite FTS5 Asset & Curriculum DB (REUSE-first)."""
    db_path = repo_root / ".local" / "aasha_unified_assets.db"
    if not db_path.exists():
        return []
    from aasha.orchestrator.unified_asset_registry import query_matching_assets
    return query_matching_assets(
        f"{topic} {subject} {text[:400]}",
        asset_types=["offline_widget", "game_mechanic", "oss_repo"],
        limit=limit,
        db_path=db_path,
    )


def _match_avr_widget(
    topic: str,
    subject: str,
    text: str,
    repo_root: Path,
) -> Dict[str, Any] | None:
    """Match book topic/subject to vendor_cache/AVR-P301..P307 and return compact offline metadata/markup."""
    vendor_dir = repo_root / "vendor_cache"
    if not vendor_dir.exists():
        return None

    haystack = f"{topic} {subject} {text[:800]}".lower()
    matched_id = None
    matched_title = None
    best_score = 0
    for avr_id, avr_title, keywords in AVR_WIDGET_RULES:
        score = sum(1 for kw in keywords if re.search(rf"\b{re.escape(kw)}(?:s|es|ed|ing)?\b", haystack))
        if score > best_score:
            best_score = score
            matched_id = avr_id
            matched_title = avr_title

    if not matched_id:
        subj = subject.lower().strip()
        if subj in ("math", "maths", "mathematics"):
            matched_id, matched_title = "AVR-P301", "Number Line Marker"
        elif subj in ("history", "civics", "social", "social science"):
            matched_id, matched_title = "AVR-P304", "Timeline Scrubber"
        else:
            matched_id, matched_title = "AVR-P305", "Process Branch"

    candidates = sorted(vendor_dir.glob(f"{matched_id}-*.html"))
    if not candidates:
        return None
    html_file = candidates[0]
    raw_html = html_file.read_text(encoding="utf-8", errors="ignore")
    main_match = re.search(r"<main>[\s\S]*?</main>", raw_html, re.IGNORECASE)
    markup = main_match.group(0) if main_match else f"<main><h3>{html_lib.escape(matched_title)}</h3></main>"
    markup = _sanitize_external_urls(markup)
    # Strip any confirm(/alert(/drag handlers just in case
    markup = markup.replace("confirm(", "void(").replace("alert(", "void(")

    return {
        "id": matched_id,
        "title": matched_title,
        "file": html_file.name,
        "matched_subject": subject.lower(),
        "matched_topic": topic,
        "markup": markup,
    }


def _inject_figures_and_avr_into_html(
    html_text: str,
    figures: List[Dict[str, Any]],
    avr_widget: Dict[str, Any] | None,
    chapter_id: str = "",
    job_id: str = "",
) -> str:
    """Inject window.AASHA_BOOK_FIGURES, inline <figure> gallery, window.AASHA_AVR_WIDGET, and AASHA_CUSTOM_PDF_TELEMETRY."""
    fig_script = f"<script>window.AASHA_BOOK_FIGURES = {_safe_json_for_script(figures)};</script>"
    avr_script = (
        f"<script>window.AASHA_AVR_WIDGET = {_safe_json_for_script(avr_widget)};</script>"
        if avr_widget
        else "<script>window.AASHA_AVR_WIDGET = null;</script>"
    )
    telemetry_script = (
        "<script>(function(){"
        "var t=window.AASHA_CUSTOM_PDF_TELEMETRY=window.AASHA_CUSTOM_PDF_TELEMETRY||{"
        f"jobId:{_safe_json_for_script(job_id or '')},"
        f"chapterId:{_safe_json_for_script(chapter_id or '')},"
        "wmTapHits:0};"
        "window.addEventListener('aasha:wm_tap',function(){t.wmTapHits=(t.wmTapHits||0)+1;});"
        "t.reportCompletion=function(opts){"
        "opts=opts||{};"
        "var entry={"
        "studentId:opts.studentId||'local-student',"
        "jobId:opts.jobId!==undefined?opts.jobId:t.jobId,"
        "chapterId:opts.chapterId!==undefined?opts.chapterId:t.chapterId,"
        "scorePct:Number(opts.scorePct||0),"
        "wmTapHits:opts.wmTapHits!==undefined?Number(opts.wmTapHits):(t.wmTapHits||0),"
        "recordedAt:new Date().toISOString()};"
        "try{if(typeof localStorage!=='undefined'&&localStorage){"
        "var raw=localStorage.getItem('AASHA_CUSTOM_PDF_OUTBOX');"
        "var q=raw?JSON.parse(raw):[];if(!Array.isArray(q))q=[];"
        "q.push(entry);localStorage.setItem('AASHA_CUSTOM_PDF_OUTBOX',JSON.stringify(q));"
        "}}catch(e){}"
        "try{window.parent?.postMessage({"
        "type:'aasha:custom_pdf_mastery',"
        "studentId:entry.studentId,jobId:entry.jobId,chapterId:entry.chapterId,"
        "scorePct:entry.scorePct,wmTapHits:entry.wmTapHits,recordedAt:entry.recordedAt},'*');"
        "}catch(e){}"
        "try{if(typeof fetch==='function'){"
        "fetch('/api/student/custom-pdf-mastery',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(entry)}).catch(function(){});"
        "}}catch(e){}"
        "return entry;};"
        "window.addEventListener('aasha:teas',function(ev){"
        "var d=(ev&&ev.detail)?ev.detail:(ev||{});"
        "if(d&&(d.type==='quest_complete'||d.scorePct!==undefined)){"
        "t.reportCompletion({studentId:d.studentId,scorePct:d.scorePct,wmTapHits:d.wmTapHits});"
        "}});"
        "})();</script>"
    )

    gallery_html = ""
    if figures:
        cards = []
        for fig in figures:
            cap = html_lib.escape(f"Page {fig['page']} — {fig['name']}")
            cards.append(
                f'<figure style="margin:0;padding:8px;background:#0f172a;border:1px solid #334155;border-radius:8px;max-width:260px;">'
                f'<img src="{fig["data_uri"]}" alt="{cap}" style="max-width:100%;height:auto;border-radius:6px;display:block;" />'
                f'<figcaption style="font-size:12px;color:#cbd5e1;margin-top:6px;">{cap}</figcaption>'
                f"</figure>"
            )
        gallery_html = (
            '<section id="aasha-book-figures" aria-label="Book Figures" '
            'style="margin:16px auto;max-width:960px;padding:12px;background:#1e293b;border-radius:10px;">'
            '<h3 style="margin:0 0 10px;font-size:15px;color:#38bdf8;">Extracted Textbook Figures</h3>'
            f'<div style="display:flex;flex-wrap:wrap;gap:12px;">{"".join(cards)}</div>'
            "</section>"
        )

    avr_html = ""
    if avr_widget and avr_widget.get("markup"):
        avr_html = (
            f'<section id="aasha-avr-widget-panel" data-avr-id="{html_lib.escape(str(avr_widget["id"]))}" '
            'style="margin:12px auto;max-width:960px;padding:12px;background:#0f172a;border:1px solid #38bdf8;border-radius:10px;color:#e2e8f0;">'
            f'<div style="font-size:13px;color:#38bdf8;margin-bottom:6px;">Visual Lab: {html_lib.escape(str(avr_widget["id"]))} — {html_lib.escape(str(avr_widget["title"]))}</div>'
            f'{avr_widget["markup"]}'
            "</section>"
        )

    injection = f"{gallery_html}\n{avr_html}\n{fig_script}\n{avr_script}\n{telemetry_script}\n"
    if "</body>" in html_text:
        return html_text.replace("</body>", f"{injection}</body>", 1)
    return html_text + "\n" + injection


def _fill_arena_placeholders(
    arena_html: str,
    spec: Dict[str, Any],
    chapter_id: str,
    title: str,
    subject: str,
    grade: int,
) -> str:
    defaults_path = PIPELINE_ROOT / "config" / "defaults_expanded_v2.json"
    master_pack_path = PIPELINE_ROOT / "config" / "lle_master_pack.json"

    wm2: Dict[str, str] = {}
    conn: Dict[str, str] = {}
    ph: Dict[str, str] = {}
    emo: Dict[str, str] = {}

    if defaults_path.exists():
        d = json.loads(defaults_path.read_text(encoding="utf-8"))
        wm2.update(d.get("WM", {}))
        conn.update(d.get("CONN", {}))
    if master_pack_path.exists():
        mp = json.loads(master_pack_path.read_text(encoding="utf-8"))
        wm2.update(mp.get("WM2", {}))
        ph.update(mp.get("PH", {}))
        conn.update(mp.get("CONN", {}))
        emo.update(mp.get("EMO", {}))

    # L-Truth math-rt isolation
    if "एक" in wm2.get("a", ""):
        wm2.pop("a", None)

    qa_items = spec.get("bilingual_qa") or []
    questions: List[Dict[str, Any]] = []
    for idx, q in enumerate(qa_items):
        opts_en = list(q.get("options_en") or ["Option A", "Option B", "Option C"])
        c_idx = int(q.get("correct_index", 0))
        m_en = list(q.get("m_en") or ["" for _ in opts_en])
        opts_struct = []
        for o_idx, opt_txt in enumerate(opts_en):
            is_c = o_idx == c_idx
            entry: Dict[str, Any] = {"t": str(opt_txt), "c": is_c}
            if not is_c:
                entry["m"] = str(m_en[o_idx] if o_idx < len(m_en) and m_en[o_idx] else "Check the core rule and try again.")
            opts_struct.append(entry)
        questions.append(
            {
                "sec": 1,
                "q": str(q.get("en", "")),
                "hi": str(q.get("hi", "")),
                "opts": opts_struct,
                "exp": f"Verified concept for {title}.",
                "pic": "lab" if subject != "math" else "numbers",
            }
        )

    modes = {
        "s1": {"em": "📘", "name": title, "d": f"{len(questions)} questions on {title}."},
        "full": {"em": "🏆", "name": "Full Arena", "d": f"All {len(questions)} questions."},
    }
    secmap = {"s1": 1}
    badge = f"{subject.title()} · Class {grade}"

    def _dump(val: Any) -> str:
        return json.dumps(val, ensure_ascii=False, separators=(",", ":"))

    replacements = {
        "{{CHAPTER_ID}}": chapter_id,
        "{{CHAPTER_TITLE}}": title,
        "{{CHAPTER_BADGE}}": badge,
        "{{WM2_JSON}}": _dump(wm2),
        "{{EMO_JSON}}": _dump(emo),
        "{{PH_JSON}}": _dump(ph),
        "{{CONN_JSON}}": _dump(conn),
        "{{QUESTIONS_JSON}}": _dump(questions),
        "{{MODES_JSON}}": _dump(modes),
        "{{SECMAP_JSON}}": _dump(secmap),
    }
    for k, v in replacements.items():
        arena_html = arena_html.replace(k, v)
    arena_html = arena_html.replace(
        "const blobUrl = URL.createObjectURL(new Blob([bytes], { type: item.mime_type }));",
        "const blobUrl = (typeof URL !== 'undefined' && typeof Blob !== 'undefined') ? URL.createObjectURL(new Blob([bytes], { type: item.mime_type })) : ('blob:offline/' + item.asset_id);",
    )
    return _sanitize_external_urls(arena_html)


def _build_learn_module(
    spec: Dict[str, Any],
    chapter_id: str,
    title: str,
    subject: str,
    grade: int,
    learn_out: Path,
    figures: List[Dict[str, Any]] | None = None,
    avr_widget: Dict[str, Any] | None = None,
    job_id: str | None = None,
) -> Path:
    if str(PIPELINE_ROOT / "src") not in sys.path:
        sys.path.insert(0, str(PIPELINE_ROOT / "src"))
    # src/aasha/__init__.py extends __path__ to PIPELINE_ROOT/src/aasha dynamically at runtime.
    from aasha.assemble.learn_arena_assembler import LearnArenaAssembler as LegacyLearnAssembler  # pyrefly: ignore[missing-import]

    mat = spec.get("ncert_material") or {}
    nodes: List[Dict[str, Any]] = []
    for idx, c in enumerate(mat.get("concepts", [])[:3]):
        q_item = (spec.get("bilingual_qa") or [{}])[idx % max(1, len(spec.get("bilingual_qa") or [{}]))]
        opts_en = q_item.get("options_en") or ["Verified concept", "Incorrect claim"]
        c_idx = int(q_item.get("correct_index", 0))
        m_en = q_item.get("m_en") or ["" for _ in opts_en]
        nodes.append(
            {
                "title": c.get("title_en", f"Concept {idx + 1}"),
                "emoji": "📘",
                "steps": [
                    {"t": "text", "title": c.get("title_en", title), "body": c.get("body_en", title)},
                    {
                        "t": "quiz",
                        "q": {
                            "q": q_item.get("en", f"Check understanding of {title}"),
                            "opts": [
                                {
                                    "t": str(opt),
                                    "c": (o_i == c_idx),
                                    "m": "" if o_i == c_idx else str(m_en[o_i] if o_i < len(m_en) and m_en[o_i] else "Review the concept card."),
                                }
                                for o_i, opt in enumerate(opts_en)
                            ],
                        },
                    },
                ],
            }
        )

    legacy_spec = {
        "chapter": {
            "chapter_id": chapter_id,
            "title": title,
            "subject": subject.lower(),
            "grade": int(grade),
            "storage_key": f"aasha_{chapter_id.lower()}_v6",
        },
        "WE": {},
        "NODES": nodes,
    }
    assembler = LegacyLearnAssembler(
        learn_template_path=PIPELINE_ROOT / "template" / "aasha-learn-template.html",
        arena_template_path=PIPELINE_ROOT / "template" / "aasha-arena-template.html",
        master_pack_path=PIPELINE_ROOT / "config" / "lle_master_pack.json",
        defaults_path=PIPELINE_ROOT / "config" / "defaults_expanded_v2.json",
    )
    learn_html, _ = assembler.assemble(legacy_spec, {"WM": {}, "WM2": {}, "PH": {}, "CONN": {}})
    learn_html = _inject_figures_and_avr_into_html(learn_html, figures or [], avr_widget, chapter_id=chapter_id, job_id=job_id or "")
    learn_html = _sanitize_external_urls(learn_html)
    learn_out.parent.mkdir(parents=True, exist_ok=True)
    learn_out.write_text(learn_html, encoding="utf-8")
    return learn_out


def _compile_single_chapter(
    *,
    chapter_text: str,
    chapter_id: str,
    title: str,
    subject: str,
    grade: int,
    board: str,
    arena_out: Path,
    learn_out: Path,
    root: Path,
    asset_quality: str,
    figures: List[Dict[str, Any]],
    job_id: str | None = None,
    mode: str = "auto",
) -> Dict[str, Any]:
    from aasha.orchestrator.design_agent import build_chapter_design_spec
    from aasha.orchestrator.learn_arena_assembler import assemble_learn_arena_html

    llm_data = _enrich_with_llm_if_online(chapter_text, title, subject, grade, board, chapter_id, mode=mode)
    llm_enriched = llm_data is not None

    bilingual_qa = (
        list(llm_data["qa_items"])
        if llm_data and isinstance(llm_data.get("qa_items"), list) and llm_data["qa_items"]
        else _build_bilingual_qa_from_text(chapter_text, chapter_id, title, subject, grade)
    )
    custom_material = llm_data if llm_data else None

    spec = build_chapter_design_spec(
        chapter_id=chapter_id,
        subject=subject,
        grade=grade,
        topic=title,
        bilingual_qa=bilingual_qa,
        custom_material=custom_material,
    )
    if not llm_data:
        spec["ncert_material"] = _split_sections_from_text(
            chapter_text, title, subject, grade, board
        )

    avr_widget = _match_avr_widget(title, subject, chapter_text, root)

    assemble_learn_arena_html(spec, arena_out, asset_quality=asset_quality)
    arena_html_filled = _fill_arena_placeholders(
        arena_out.read_text(encoding="utf-8"),
        spec,
        chapter_id,
        title,
        subject,
        grade,
    )
    arena_html_filled = _inject_figures_and_avr_into_html(arena_html_filled, figures, avr_widget, chapter_id=chapter_id, job_id=job_id or "")
    arena_html_filled = _sanitize_external_urls(arena_html_filled)
    arena_out.write_text(arena_html_filled, encoding="utf-8")

    _build_learn_module(
        spec,
        chapter_id,
        title,
        subject,
        grade,
        learn_out,
        figures=figures,
        avr_widget=avr_widget,
        job_id=job_id,
    )

    verify_gate_script = root / "scripts" / "verify-gate.mjs"
    qa_script = root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "qa" / "run_qa.js"

    gate_proc = subprocess.run(
        ["node", str(verify_gate_script), str(arena_out)],
        capture_output=True,
        text=True,
        check=False,
    )
    gate_report = json.loads(gate_proc.stdout) if gate_proc.stdout.strip() else {"ok": False}

    qa_proc = subprocess.run(
        ["node", str(qa_script), str(arena_out), "arena"],
        capture_output=True,
        text=True,
        check=False,
    )
    qa_report = json.loads(qa_proc.stdout) if qa_proc.stdout.strip() else {"passed": False}

    arena_bytes = arena_out.stat().st_size
    learn_bytes = learn_out.stat().st_size
    under_20mib = arena_bytes <= MAX_CHILD_HTML_BYTES and learn_bytes <= MAX_CHILD_HTML_BYTES
    zero_ext = bool(gate_report.get("checks", {}).get("zeroExternalUrls", False))
    verify_ok = gate_proc.returncode == 0 and bool(gate_report.get("ok"))
    qa_ok = qa_proc.returncode == 0 and bool(qa_report.get("passed"))

    modules = [
        {
            "type": "arena",
            "chapter_id": chapter_id,
            "file": arena_out.name,
            "path": str(arena_out),
            "bytes": arena_bytes,
            "within20MiB": arena_bytes <= MAX_CHILD_HTML_BYTES,
            "zeroExternalUrls": zero_ext,
        },
        {
            "type": "learn",
            "chapter_id": chapter_id,
            "file": learn_out.name,
            "path": str(learn_out),
            "bytes": learn_bytes,
            "within20MiB": learn_bytes <= MAX_CHILD_HTML_BYTES,
            "zeroExternalUrls": zero_ext,
        },
    ]

    return {
        "ok": verify_ok and qa_ok and under_20mib and zero_ext,
        "chapter_id": chapter_id,
        "title": title,
        "learn_html": str(learn_out),
        "arena_html": str(arena_out),
        "html_path": str(arena_out),
        "modules": modules,
        "under_20mib": under_20mib,
        "zero_external_urls": zero_ext,
        "verify_gate_passed": verify_ok,
        "qa_passed": qa_ok,
        "verify_gate_report": gate_report,
        "qa_report": qa_report,
        "avr_widget": {k: v for k, v in avr_widget.items() if k != "markup"} if avr_widget else None,
        "matched_unified_assets": _query_unified_assets(title, subject, chapter_text, root),
        "llm_enriched": llm_enriched,
    }


def _assemble_unified_book_html(
    *,
    clean_cid: str,
    raw_title: str,
    subject: str,
    grade: int,
    board: str,
    book_chapters: List[Dict[str, Any]],
    compiled_chapters: List[Dict[str, Any]],
    book_ir: Dict[str, Any],
    out_dir: Path,
    root: Path,
) -> Dict[str, Any] | None:
    """Assemble ONE self-contained multi-chapter Book HTML5 file (<= 20 MiB) and verify via verify-gate + run_qa."""
    template_path = (
        root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "template" / "aasha-book-unified-template.html"
    )
    if not template_path.exists():
        return None

    defaults_path = root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "config" / "defaults_expanded_v2.json"
    defaults_data: Dict[str, Any] = {}
    if defaults_path.exists():
        try:
            defaults_data = json.loads(defaults_path.read_text(encoding="utf-8"))
        except Exception:
            defaults_data = {}

    ir_chapters = book_ir.get("chapters") or []
    payload_chapters: List[Dict[str, Any]] = []
    for idx, ch in enumerate(book_chapters, start=1):
        ir_ch = ir_chapters[idx - 1] if idx - 1 < len(ir_chapters) else {}
        ch_comp = compiled_chapters[idx - 1] if idx - 1 < len(compiled_chapters) else {}
        ch_id = ch_comp.get("chapter_id") or f"{clean_cid}_CH{idx:02d}"
        src_obj = ir_ch.get("source_content") or {"raw_text": ch.get("text", ""), "exercises": []}
        gen_obj = ir_ch.get("generated_content") or {}
        qa_bank = gen_obj.get("qa_items") or _build_bilingual_qa_from_text(
            ch.get("text", ""), ch_id, ch.get("title") or raw_title, subject, grade
        )
        normalized_qa_bank: List[Dict[str, Any]] = []
        for q in qa_bank:
            if not isinstance(q, dict):
                continue
            q_copy = dict(q)
            if not q_copy.get("options"):
                opts_en = q_copy.get("options_en") or []
                opts_hi = q_copy.get("options_hi") or []
                m_en = q_copy.get("m_en") or []
                m_hi = q_copy.get("m_hi") or []
                c_idx = int(q_copy.get("correct_index", 0) or 0)
                q_copy["options"] = [
                    {
                        "t": str(opts_en[i] if i < len(opts_en) else ""),
                        "hi": str(opts_hi[i] if i < len(opts_hi) else ""),
                        "m": str(m_en[i] if i < len(m_en) else ""),
                        "m_hi": str(m_hi[i] if i < len(m_hi) else ""),
                        "ok": i == c_idx,
                    }
                    for i in range(max(len(opts_en), len(opts_hi)))
                ]
            normalized_qa_bank.append(q_copy)
        qa_bank = normalized_qa_bank
        concepts = gen_obj.get("concepts") or _split_sections_from_text(
            ch.get("text", ""), ch.get("title") or raw_title, subject, grade, board
        ).get("concepts", [])
        payload_chapters.append(
            {
                "chapter_id": ch_id,
                "chapter_num": idx,
                "title_en": ch.get("title") or raw_title,
                "title_hi": gen_obj.get("title_hi") or (ch.get("title") or raw_title),
                "subject": subject.lower(),
                "grade": int(grade),
                "source_content": src_obj,
                "generated_content": {
                    "slides": concepts,
                    "questions": qa_bank,
                    "qa_bank": qa_bank,
                    "modes": ["learn", "lab", "arena", "summary"],
                    "secmap": {"1": ch.get("title") or raw_title},
                    "ph": defaults_data.get("PH", {}),
                },
            }
        )

    wm2 = dict(defaults_data.get("WM2") or defaults_data.get("WM") or {})
    wm2.pop("a", None)
    conn = dict(defaults_data.get("CONN") or {})
    emo = dict(defaults_data.get("EMO") or {})
    spr = dict(defaults_data.get("SPR") or {})

    html_str = template_path.read_text(encoding="utf-8")
    html_str = html_str.replace("__AASHA_BOOK_TITLE__", html_lib.escape(raw_title))
    html_str = html_str.replace("__AASHA_BOOK_PAYLOAD_JSON__", _safe_json_for_script(payload_chapters))
    html_str = html_str.replace("__AASHA_WM2_JSON__", _safe_json_for_script(wm2))
    html_str = html_str.replace("__AASHA_CONN_JSON__", _safe_json_for_script(conn))
    html_str = html_str.replace("__AASHA_EMO_JSON__", _safe_json_for_script(emo))
    html_str = html_str.replace("__AASHA_SPR_JSON__", _safe_json_for_script(spr))
    html_str = _sanitize_external_urls(html_str)

    unified_out = out_dir / f"{clean_cid}_Book.html"
    unified_out.write_text(html_str, encoding="utf-8")
    unified_bytes = unified_out.stat().st_size

    verify_gate_script = root / "scripts" / "verify-gate.mjs"
    qa_script = root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "qa" / "run_qa.js"

    gate_proc = subprocess.run(
        ["node", str(verify_gate_script), str(unified_out)],
        capture_output=True,
        text=True,
        check=False,
    )
    gate_report = json.loads(gate_proc.stdout) if gate_proc.stdout.strip() else {"ok": False}

    qa_proc = subprocess.run(
        ["node", str(qa_script), str(unified_out), "unified"],
        capture_output=True,
        text=True,
        check=False,
    )
    qa_report = json.loads(qa_proc.stdout) if qa_proc.stdout.strip() else {"passed": False}

    under_20mib = unified_bytes <= MAX_CHILD_HTML_BYTES
    zero_ext = bool(gate_report.get("checks", {}).get("zeroExternalUrls", False))
    verify_ok = gate_proc.returncode == 0 and bool(gate_report.get("ok"))
    qa_ok = qa_proc.returncode == 0 and bool(qa_report.get("passed"))

    return {
        "unified_html": str(unified_out),
        "bytes": unified_bytes,
        "under_20mib": under_20mib,
        "zero_external_urls": zero_ext,
        "verify_gate_passed": verify_ok,
        "qa_passed": qa_ok,
        "verify_gate_report": gate_report,
        "qa_report": qa_report,
        "output_html_sha256": hashlib.sha256(unified_out.read_bytes()).hexdigest(),
    }


def compile_book_to_html_modules(
    input_path: Path | str | None = None,
    book_text: str | None = None,
    title: str | None = None,
    subject: str = "science",
    grade: int = 8,
    board: str = "NCERT",
    chapter_id: str | None = None,
    output_dir: Path | str | None = None,
    repo_root: Path | str | None = None,
    asset_quality: str = "high",
    job_id: str | None = None,
    mode: str = "auto",
) -> Dict[str, Any]:
    root = Path(repo_root) if repo_root else REPO_ROOT
    in_path = Path(input_path) if input_path else None

    raw_title = (
        title
        or (in_path.stem.replace("_", " ").replace("-", " ").title() if in_path else None)
        or f"{board} Class {grade} {subject.title()}"
    ).strip()

    clean_cid = chapter_id or re.sub(
        r"[^A-Za-z0-9_-]+",
        "_",
        f"{board}_G{int(grade):02d}_{subject}_{raw_title[:28]}",
    ).strip("_").upper()

    out_dir = (
        Path(output_dir)
        if output_dir
        else (root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "output" / "g77_studio_jobs" / clean_cid)
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    figures = extract_pdf_figures(in_path)
    book_chapters = extract_book_chapters(
        input_path=in_path,
        book_text=book_text,
        fallback_title=raw_title,
        subject=subject,
        grade=int(grade),
        board=board,
    )

    # Fail closed: an unreadable PDF with no extracted text must never compile a placeholder chapter.
    has_source_text = bool(book_text and book_text.strip()) or any(
        str(ch.get("text") or "").strip() for ch in book_chapters
    )
    if in_path is not None and not has_source_text:
        empty_file = in_path.stat().st_size == 0
        return {
            "ok": False,
            "status": "EXTRACTION_FAILED" if empty_file else "OCR_REQUIRED",
            "error": (
                f"PDF is empty (0 bytes): {in_path.name}"
                if empty_file
                else f"PDF yielded no extractable text (scanned or corrupt): {in_path.name}"
            ),
            "chapter_id": clean_cid,
            "title": raw_title,
            "modules": [],
            "chapters": [],
            "chapter_count": 0,
            "under_20mib": True,
            "zero_external_urls": True,
            "verify_gate_passed": False,
            "qa_passed": False,
        }

    if not book_chapters:
        book_chapters = [{"chapter_number": 1, "title": raw_title, "text": extract_text_from_input(
            input_path=None,
            book_text=None,
            fallback_title=raw_title,
            subject=subject,
            grade=int(grade),
            board=board,
        )}]

    compiled_chapters: List[Dict[str, Any]] = []
    all_modules: List[Dict[str, Any]] = []
    multi = len(book_chapters) > 1

    for idx, ch in enumerate(book_chapters, start=1):
        ch_cid = f"{clean_cid}_CH{idx:02d}" if multi else clean_cid
        ch_title = ch.get("title") or raw_title
        arena_out = out_dir / f"{ch_cid}_Arena.html"
        learn_out = out_dir / f"{ch_cid}_Learning.html"

        ch_res = _compile_single_chapter(
            chapter_text=ch["text"],
            chapter_id=ch_cid,
            title=ch_title,
            subject=subject,
            grade=int(grade),
            board=board,
            arena_out=arena_out,
            learn_out=learn_out,
            root=root,
            asset_quality=asset_quality,
            figures=figures,
            job_id=job_id,
            mode=mode,
        )
        ch_res["chapter_number"] = idx
        compiled_chapters.append(ch_res)
        all_modules.extend(ch_res["modules"])

    book_index_path = out_dir / "book_index.json"
    book_index = {
        "schema_version": "aasha.book_index.v1",
        "book_id": clean_cid,
        "title": raw_title,
        "subject": subject.lower(),
        "grade": int(grade),
        "board": board.upper(),
        "chapter_count": len(compiled_chapters),
        "figures_count": len(figures),
        "chapters": [
            {
                "chapter_number": c["chapter_number"],
                "chapter_id": c["chapter_id"],
                "title": c["title"],
                "arena_html": c["arena_html"],
                "learn_html": c["learn_html"],
                "ok": c["ok"],
                "under_20mib": c["under_20mib"],
                "zero_external_urls": c["zero_external_urls"],
                "avr_widget": c.get("avr_widget"),
            }
            for c in compiled_chapters
        ],
    }
    book_index_path.write_text(json.dumps(book_index, indent=2, ensure_ascii=False), encoding="utf-8")

    first = compiled_chapters[0]
    all_ok = all(c["ok"] for c in compiled_chapters)
    all_under_20mib = all(c["under_20mib"] for c in compiled_chapters)
    all_zero_ext = all(c["zero_external_urls"] for c in compiled_chapters)
    all_verify_ok = all(c["verify_gate_passed"] for c in compiled_chapters)
    all_qa_ok = all(c["qa_passed"] for c in compiled_chapters)

    # Build structured Book IR (provenance, exercises, answer keys, teacher review queue)
    book_ir: Dict[str, Any] = {"teacher_review_queue": [], "answer_keys": {}}
    try:
        from aasha.orchestrator.book_structure_extractor import extract_book_structure_ir

        combined_pages = [ch.get("text", "") for ch in book_chapters]
        book_ir = extract_book_structure_ir(
            combined_pages,
            book_title=raw_title,
            subject=subject,
            grade=int(grade),
            board=board,
            mode=mode,
            defaults_v2_path=root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "config" / "defaults_expanded_v2.json",
            master_pack_path=root / "Aasha-AI" / "aasha-pipeline-with-master-json" / "config" / "lle_master_pack.json",
        )
    except Exception:
        pass

    unified_info = _assemble_unified_book_html(
        clean_cid=clean_cid,
        raw_title=raw_title,
        subject=subject,
        grade=int(grade),
        board=board,
        book_chapters=book_chapters,
        compiled_chapters=compiled_chapters,
        book_ir=book_ir,
        out_dir=out_dir,
        root=root,
    )

    input_pdf_sha256 = (
        hashlib.sha256(in_path.read_bytes()).hexdigest()
        if in_path and in_path.exists()
        else ""
    )
    unified_path = unified_info["unified_html"] if unified_info else first["arena_html"]
    output_html_sha256 = (
        unified_info["output_html_sha256"]
        if unified_info
        else hashlib.sha256(Path(first["arena_html"]).read_bytes()).hexdigest()
    )
    teacher_review_queue = list(book_ir.get("teacher_review_queue") or [])
    ambiguous_keys = [
        item for item in teacher_review_queue if "KEY" in str(item.get("reason", "")).upper()
    ]

    return {
        "ok": all_ok and (unified_info["verify_gate_passed"] and unified_info["qa_passed"] and unified_info["under_20mib"] if unified_info else True),
        "status": "NEEDS_TEACHER_REVIEW" if teacher_review_queue else ("COMPILED_READY" if all_ok else "QA_FAILED"),
        "chapter_id": first["chapter_id"] if not multi else clean_cid,
        "title": raw_title,
        "subject": subject.lower(),
        "grade": int(grade),
        "board": board.upper(),
        "unified_html": unified_path,
        "learn_html": first["learn_html"],
        "arena_html": first["arena_html"],
        "html_path": unified_path,
        "modules": all_modules,
        "chapters": compiled_chapters,
        "chapter_count": len(compiled_chapters),
        "book_index_path": str(book_index_path),
        "figures_count": len(figures),
        "avr_widget": first.get("avr_widget"),
        "llm_enriched": any(c.get("llm_enriched") for c in compiled_chapters),
        "input_pdf_sha256": input_pdf_sha256,
        "output_html_sha256": output_html_sha256,
        "teacher_review_queue": teacher_review_queue,
        "ambiguous_keys": ambiguous_keys,
        "under_20mib": all_under_20mib and (unified_info["under_20mib"] if unified_info else True),
        "zero_external_urls": all_zero_ext and (unified_info["zero_external_urls"] if unified_info else True),
        "verify_gate_passed": all_verify_ok and (unified_info["verify_gate_passed"] if unified_info else True),
        "qa_passed": all_qa_ok and (unified_info["qa_passed"] if unified_info else True),
        "verify_gate_report": unified_info["verify_gate_report"] if unified_info else first["verify_gate_report"],
        "qa_report": unified_info["qa_report"] if unified_info else first["qa_report"],
    }


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile PDF or textbook text to offline HTML5 modules")
    parser.add_argument("--input", dest="input_path", default=None, help="Path to input .pdf or .txt file")
    parser.add_argument("--text", dest="book_text", default=None, help="Fallback textbook text")
    parser.add_argument("--title", default=None, help="Chapter or book title")
    parser.add_argument("--subject", default="science")
    parser.add_argument("--grade", type=int, default=8)
    parser.add_argument("--board", default="NCERT")
    parser.add_argument("--chapter-id", default=None)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--quality", default="high", choices=["high", "medium", "low"])
    parser.add_argument("--job-id", default=None, help="Optional PDF compilation job ID for telemetry")
    parser.add_argument("--mode", default="auto", choices=["auto", "online", "offline"], help="LLM orchestration mode")
    args = parser.parse_args(argv)

    res = compile_book_to_html_modules(
        input_path=args.input_path,
        book_text=args.book_text,
        title=args.title,
        subject=args.subject,
        grade=args.grade,
        board=args.board,
        chapter_id=args.chapter_id,
        output_dir=args.output_dir,
        asset_quality=args.quality,
        job_id=args.job_id,
        mode=args.mode,
    )
    print(json.dumps(res, ensure_ascii=False))
    return 0 if res.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
