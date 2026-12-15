"""Stage 3 Interactive Harvest for AASHA AIOS v6.0.0 Lean Builder.

Enforces:
- ALLOWED_LICENSES (MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, CC0, CC-BY-4.0)
- 90% registry.json reuse / 10% conditional CHIEF_RESEARCHER sandbox fallback
- Offline URL stripping (no remote http/https CDN dependencies)
- DOM verification on selected interactive payloads
"""

from __future__ import annotations

import json
import math
import re
import sys
from typing import Any

ALLOWED_LICENSES: frozenset[str] = frozenset(
    {
        "MIT",
        "Apache-2.0",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "CC0",
        "CC-BY-4.0",
    }
)

_REMOTE_URL_RE = re.compile(r"https?://[^\s\"'<>`]+", re.IGNORECASE)
_REMOTE_TAG_RE = re.compile(
    r"<(?:script|link|iframe|img)\b[^>]*(?:src|href)\s*=\s*[\"']https?://[^\"']+[\"'][^>]*>",
    re.IGNORECASE,
)


def _strip_remote_urls(value: Any) -> Any:
    """Recursively strip remote http/https URLs to enforce offline-first delivery."""
    if isinstance(value, str):
        cleaned = _REMOTE_TAG_RE.sub("", value)
        return _REMOTE_URL_RE.sub("", cleaned).strip()
    if isinstance(value, list):
        return [_strip_remote_urls(item) for item in value]
    if isinstance(value, dict):
        return {k: _strip_remote_urls(v) for k, v in value.items()}
    return value


_CERTIFIED_ID_RE = re.compile(
    r"^(?:AVR-P3(?:0[1-9]|1[0-9]|2[0-1])|F(?:0[1-9]|1[0-9]|2[0-7]))$"
)

def verify_candidate_offline_and_dom(item: dict[str, Any]) -> tuple[bool, str]:
    """Verify interactive payload has valid offline DOM markup or Web Component tag."""
    dom_html = str(item.get("dom_html") or item.get("html") or "").strip()
    component_tag = str(item.get("component_tag") or item.get("tag") or "aasha-sim").strip()

    if not component_tag or not re.match(r"^[a-z][a-z0-9-]*$", component_tag):
        return False, f"invalid_component_tag:{component_tag}"

    if dom_html:
        if _REMOTE_TAG_RE.search(dom_html) or _REMOTE_URL_RE.search(dom_html):
            return False, "remote_url_detected_in_dom"
        if "<" not in dom_html or ">" not in dom_html:
            return False, "malformed_dom_html"

    return True, "ok"


def _verify_dom_payload(item: dict[str, Any]) -> tuple[bool, str]:
    """Backward-compatible alias for verify_candidate_offline_and_dom."""
    return verify_candidate_offline_and_dom(item)


def _match_registry_entry(node: dict[str, Any], registry_entries: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Find best matching license-compliant entry in registry.json."""
    node_topic = str(node.get("topic") or node.get("title") or "").lower()
    node_subject = str(node.get("subject") or "").lower()
    node_tags = {str(t).lower() for t in (node.get("tags") or [])}

    best_entry: dict[str, Any] | None = None
    best_score = 0

    for entry in registry_entries:
        lic = str(entry.get("license") or "").strip()
        if lic not in ALLOWED_LICENSES:
            continue

        score = 0
        entry_subject = str(entry.get("subject") or "").lower()
        entry_tags = {str(t).lower() for t in (entry.get("tags") or [])}
        entry_title = str(entry.get("title") or entry.get("id") or "").lower()

        if node_subject and entry_subject == node_subject:
            score += 2
        if node_tags and entry_tags:
            score += len(node_tags & entry_tags) * 3
        if node_topic and (node_topic in entry_title or entry_title in node_topic):
            score += 3
        if _CERTIFIED_ID_RE.match(str(entry.get("id") or "")):
            score += 1

        if score > best_score:
            best_score = score
            best_entry = entry

    return best_entry


def _chief_researcher_sandbox_scout(node: dict[str, Any]) -> dict[str, Any]:
    """Conditional 10% CHIEF_RESEARCHER sandbox fallback generating an offline MIT Web Component."""
    node_id = str(node.get("id") or "node-0")
    topic = str(node.get("title") or node.get("topic") or "Interactive Concept")
    safe_topic = re.sub(r"[<>\"'&]", "", topic)
    return {
        "id": f"scout-{node_id}",
        "source": "CHIEF_RESEARCHER_SANDBOX",
        "license": "MIT",
        "component_tag": "aasha-sim",
        "dom_html": f'<aasha-sim data-node="{node_id}" data-topic="{safe_topic}" role="region" aria-label="{safe_topic}"></aasha-sim>',
        "offline_verified": True,
    }


def promote_to_registry(
    candidate: dict[str, Any],
    registry: dict[str, Any] | list[dict[str, Any]],
) -> dict[str, Any]:
    """Validate, strip remote URLs, and promote a verified candidate into registry."""
    lic = str(candidate.get("license") or "").strip()
    if lic not in ALLOWED_LICENSES:
        return {"promoted": False, "reason": f"disallowed_license:{lic}"}

    cleaned = _strip_remote_urls(dict(candidate))
    dom_ok, dom_reason = verify_candidate_offline_and_dom(cleaned)
    if not dom_ok:
        return {"promoted": False, "reason": dom_reason}

    cleaned["offline_verified"] = True
    entries = registry.get("entries") if isinstance(registry, dict) else registry
    if isinstance(entries, list):
        cand_id = cleaned.get("id")
        if not any(e.get("id") == cand_id for e in entries):
            entries.append(cleaned)

    return {"promoted": True, "entry": cleaned}


def select_or_scout_interactives(
    tln_nodes: list[dict[str, Any]],
    registry: dict[str, Any] | list[dict[str, Any]],
    allow_fallback: bool = True,
) -> dict[str, Any]:
    """Select interactives from registry (90% target) with conditional 10% sandbox fallback."""
    registry_entries = (
        registry.get("entries", []) if isinstance(registry, dict) else list(registry or [])
    )

    selected: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    registry_reused = 0
    scouted_fallback = 0

    total_nodes = len(tln_nodes)
    max_fallback = max(1, math.floor(total_nodes * 0.10)) if total_nodes > 0 else 0

    for node in tln_nodes:
        match = _match_registry_entry(node, registry_entries)
        if match is not None:
            cleaned = _strip_remote_urls(dict(match))
            dom_ok, dom_reason = _verify_dom_payload(cleaned)
            if dom_ok:
                cleaned["source"] = "REGISTRY_REUSE"
                cleaned["node_id"] = node.get("id")
                selected.append(cleaned)
                registry_reused += 1
                continue
            rejected.append({"node_id": node.get("id"), "id": match.get("id"), "reason": dom_reason})

        if allow_fallback and scouted_fallback < max_fallback:
            scouted = _strip_remote_urls(_chief_researcher_sandbox_scout(node))
            dom_ok, dom_reason = _verify_dom_payload(scouted)
            if dom_ok and scouted.get("license") in ALLOWED_LICENSES:
                scouted["node_id"] = node.get("id")
                selected.append(scouted)
                scouted_fallback += 1
            else:
                rejected.append({"node_id": node.get("id"), "reason": dom_reason})
        else:
            rejected.append({"node_id": node.get("id"), "reason": "no_compliant_registry_match_and_fallback_cap_reached"})

    reuse_ratio = (registry_reused / total_nodes) if total_nodes > 0 else 1.0
    return {
        "selected": selected,
        "rejected": rejected,
        "stats": {
            "total_nodes": total_nodes,
            "registry_reused": registry_reused,
            "scouted_fallback": scouted_fallback,
            "reuse_ratio": round(reuse_ratio, 4),
            "allowed_licenses": sorted(ALLOWED_LICENSES),
        },
    }


if __name__ == "__main__":
    raw = sys.stdin.read().strip()
    payload = json.loads(raw) if raw else {}
    result = select_or_scout_interactives(
        payload.get("tln_nodes", []),
        payload.get("registry", []),
        allow_fallback=bool(payload.get("allow_fallback", True)),
    )
    print(json.dumps(result, ensure_ascii=False))
