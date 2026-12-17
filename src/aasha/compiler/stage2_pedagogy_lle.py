import csv
import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path


def _insulate_math(text: str) -> tuple[str, dict]:
    tokens = {}

    def _repl(match: re.Match) -> str:
        key = f"__AASHA_MATH_{len(tokens)}__"
        tokens[key] = match.group(0)
        return key

    insulated = re.sub(r"\$\$[^$]+\$\$|\$[^$]+\$", _repl, text)
    return insulated, tokens


def _call_local_vllm(prompt: str) -> str | None:
    base_url = os.environ.get("AASHA_LLM_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/")
    model = os.environ.get("AASHA_LLM_MODEL", "ncert-tutor-lora")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 512,
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
        return None


def _load_gurukul_diagnostics(subject_hint: str = "", limit: int = 5) -> list[dict]:
    repo_root = Path(__file__).resolve().parents[3]
    csv_candidates = [
        repo_root / "gurukul_dataset.csv",
        repo_root / "data" / "gurukul_dataset.csv",
        repo_root / "Aasha-AI" / "data" / "gurukul_dataset.csv",
    ]
    zip_candidates = [
        repo_root / "gurukul_2_v1.zip",
        repo_root / "data" / "gurukul_2_v1.zip",
        repo_root / "Aasha-AI" / "data" / "gurukul_2_v1.zip",
    ]

    rows: list[dict] = []
    hint = subject_hint.lower().strip()

    def _consume_reader(reader: csv.DictReader) -> None:
        for row in reader:
            q = (row.get("question") or row.get("Question") or row.get("prompt") or "").strip()
            a = (row.get("answer") or row.get("Answer") or row.get("response") or "").strip()
            if not q:
                continue
            if hint and hint not in (q + " " + str(row.get("subject", ""))).lower():
                continue
            rows.append({"question": q, "answer": a, "source": "gurukul_dataset"})
            if len(rows) >= limit:
                break

    for c in csv_candidates:
        if c.exists():
            with c.open("r", encoding="utf-8", errors="ignore") as f:
                _consume_reader(csv.DictReader(f))
            return rows

    for z in zip_candidates:
        if z.exists():
            try:
                with zipfile.ZipFile(z, "r") as zf:
                    for name in zf.namelist():
                        if name.endswith(".csv"):
                            with zf.open(name) as raw:
                                _consume_reader(csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", errors="ignore")))
                            return rows
            except Exception:
                pass
    return rows


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    stage1 = payload.get("stage1", {})
    tln_nodes = stage1.get("tln_nodes") or [{"node_id": "tln-1", "title": "Core Concept", "text": ""}]
    subject_hint = str(payload.get("subject") or "")

    blocks = []
    for idx, node in enumerate(tln_nodes[:10]):
        title = node.get("title") or f"Block {idx + 1}"
        raw_en = node.get("text") or f"Explore {title} step by step."
        insulated_en, math_tokens = _insulate_math(raw_en)

        llm_hi = _call_local_vllm(
            f"Explain this NCERT concept in simple Hindi (keep __AASHA_MATH_*__ tokens intact): {insulated_en[:600]}"
        )
        summary_hi = llm_hi.strip() if llm_hi else f"{title} का मुख्य सिद्धांत समझें।"
        for tok, orig in math_tokens.items():
            insulated_en = insulated_en.replace(tok, orig)
            summary_hi = summary_hi.replace(tok, orig)

        blocks.append({
            "block_id": f"blk-{idx + 1}",
            "title": title,
            "content_en": insulated_en,
            "content_hi": summary_hi,
            "math_tokens": math_tokens,
            "llm_enriched": bool(llm_hi),
        })

    diagnostic_bank = _load_gurukul_diagnostics(subject_hint, limit=5)

    sys.stdout.write(json.dumps({
        "ok": True,
        "learning_blocks": blocks,
        "diagnostic_bank": diagnostic_bank,
    }))


if __name__ == "__main__":
    main()
