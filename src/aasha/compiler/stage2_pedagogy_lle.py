import json
import os
import re
import sys
import urllib.request
import urllib.error


def _insulate_math(text: str) -> tuple[str, dict]:
    tokens = {}
    def _repl(match: re.Match) -> str:
        key = f"__AASHA_MATH_{len(tokens)}__"
        tokens[key] = match.group(0)
        return key
    insulated = re.sub(r"\$\$[^$]+\$\$|\$[^$]+\$", _repl, text)
    return insulated, tokens


def _call_local_vllm(prompt: str) -> str | None:
    if os.environ.get("ALLOW_CLOUD_API_FALLBACK", "false").lower() == "true":
        pass  # Local-first endpoint is still primary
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


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    stage1 = payload.get("stage1", {})
    tln_nodes = stage1.get("tln_nodes") or [{"node_id": "tln-1", "title": "Core Concept", "text": ""}]

    blocks = []
    for idx, node in enumerate(tln_nodes[:10]):
        title = node.get("title") or f"Block {idx + 1}"
        raw_en = node.get("text") or f"Explore {title} step by step."
        insulated_en, math_tokens = _insulate_math(raw_en)
        summary_hi = f"{title} का मुख्य सिद्धांत समझें।"
        blocks.append({
            "block_id": f"blk-{idx + 1}",
            "title": title,
            "content_en": insulated_en,
            "content_hi": summary_hi,
            "math_tokens": math_tokens,
            "hints": ["H1: Identify the given values.", "H2: Recall the core rule.", "H3: Apply step-by-step.", "H4: Verify your result."],
        })

    out = {
        "ok": True,
        "lle_language_ratio": "60% EN / 40% HI",
        "learning_blocks": blocks,
    }
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
