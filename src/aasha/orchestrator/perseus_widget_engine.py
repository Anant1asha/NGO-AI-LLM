"""
Perseus-Compatible Widget, Importer, Linter & Offline Math Engine
Adapts open-source Khan/perseus widget schemas (`radio`, `numeric-input`,
`interactive-graph`, `expression`), `ariabuckles/perseus-exercises` JSON
import (`exercises.json` / `questions.json`), `perseus-linter` checks,
and KaTeX-compatible synchronous offline math typesetting (zero CDN fonts).
"""
from __future__ import annotations

import html
import re
from typing import Any, Dict, List


SUPPORTED_PERSEUS_WIDGETS = ("radio", "numeric-input", "interactive-graph", "expression", "matcher", "live-editor")


def render_offline_math_html(latex_expr: str) -> str:
    """Synchronous, zero-dependency KaTeX-compatible HTML formatter for offline bundles."""
    s = html.escape(str(latex_expr or ""))
    s = re.sub(
        r"\\frac\{([^{}]+)\}\{([^{}]+)\}",
        r'<span class="aasha-frac"><span class="num">\1</span><span class="den">\2</span></span>',
        s,
    )
    s = re.sub(r"\^\{([^{}]+)\}", r"<sup>\1</sup>", s)
    s = re.sub(r"\^([A-Za-z0-9])", r"<sup>\1</sup>", s)
    s = re.sub(r"_\{([^{}]+)\}", r"<sub>\1</sub>", s)
    replacements = {
        "\\times": "×",
        "\\div": "÷",
        "\\pi": "π",
        "\\theta": "θ",
        "\\Phi": "Φ",
        "\\varepsilon_0": "ε₀",
        "\\le": "≤",
        "\\ge": "≥",
        "\\pm": "±",
        "\\sqrt": "√",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    return f'<span class="aasha-math" data-tex="{html.escape(str(latex_expr or ""))}">{s}</span>'


def lint_perseus_item(item: Dict[str, Any]) -> List[str]:
    """Perseus-linter style validation for question content, widgets, and progressive hints."""
    errors: List[str] = []
    q = item.get("question") or {}
    content = str(q.get("content") or "")
    widgets = q.get("widgets") or {}
    hints = item.get("hints") or []

    if not content.strip():
        errors.append("EMPTY_QUESTION_CONTENT")
    for placeholder in re.findall(r"\[\[☃\s+([a-zA-Z0-9_-]+(?:\s+\d+)?)\]\]", content):
        if placeholder not in widgets:
            errors.append(f"MISSING_WIDGET_DEFINITION:{placeholder}")
    for w_id, w_def in widgets.items():
        w_type = str((w_def or {}).get("type") or "")
        if w_type and w_type not in SUPPORTED_PERSEUS_WIDGETS:
            errors.append(f"UNSUPPORTED_WIDGET_TYPE:{w_id}:{w_type}")
    if len(hints) == 0:
        errors.append("MISSING_HINTS")
    return errors


def import_perseus_question_json(item: Dict[str, Any], chapter_id: str = "PERSEUS-IMPORT") -> Dict[str, Any]:
    """Converts an `ariabuckles/perseus-exercises` question JSON item into AASHA bilingual QA + widget spec."""
    lint_errors = lint_perseus_item(item)
    q = item.get("question") or {}
    content = str(q.get("content") or "")
    widgets = q.get("widgets") or {}
    hints = [str(h.get("content") or "") for h in (item.get("hints") or []) if str(h.get("content") or "").strip()]
    while len(hints) < 4:
        hints.append(f"H{len(hints) + 1}: Check the step-by-step worked example in the lab.")

    options_en: List[str] = []
    correct_idx = 0
    numeric_answer: float | None = None
    numeric_tol: float = 0.01

    for w_def in widgets.values():
        w_type = (w_def or {}).get("type")
        opts = (w_def or {}).get("options") or {}
        if w_type == "radio" and not options_en:
            choices = opts.get("choices") or []
            for idx, ch in enumerate(choices):
                options_en.append(str(ch.get("content") or ""))
                if ch.get("correct"):
                    correct_idx = idx
        elif w_type == "numeric-input" and numeric_answer is None:
            answers = opts.get("answers") or []
            for ans in answers:
                if ans.get("status") == "correct":
                    numeric_answer = float(ans.get("value", 0))
                    numeric_tol = float(ans.get("maxError", 0.01))
                    break

    if not options_en:
        options_en = [str(numeric_answer) if numeric_answer is not None else "Verified Result", "0", "1"]

    return {
        "id": f"PERSEUS-{chapter_id}",
        "en": re.sub(r"\[\[☃\s+[^\]]+\]\]", "[Interactive Widget]", content).strip(),
        "hi": re.sub(r"\[\[☃\s+[^\]]+\]\]", "[इंटरैक्टिव विजेट]", content).strip(),
        "options_en": options_en,
        "options_hi": options_en,
        "correct_index": correct_idx,
        "numeric_widget": {
            "enabled": numeric_answer is not None,
            "target": numeric_answer,
            "tolerance": numeric_tol,
        },
        "hints_en": hints[:4],
        "hints_hi": hints[:4],
        "m_en": ["" if i == correct_idx else "Misconception check: Verify intermediate steps." for i in range(len(options_en))],
        "m_hi": ["" if i == correct_idx else "भ्रम जांच: मध्यवर्ती चरण सत्यापित करें।" for i in range(len(options_en))],
        "lint_errors": lint_errors,
    }
