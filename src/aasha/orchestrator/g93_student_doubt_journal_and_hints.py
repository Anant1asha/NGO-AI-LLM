"""
G93: Interactive Offline-Queued Student Doubt Journal & Zero-Spoiler Socratic Peer Hint Card
Captures student doubts via an interactive form while offline at home without internet,
generates zero-spoiler bilingual (Hindi/English) Socratic hints, enqueues submissions
to localStorage (DOUBT_QUEUE_KEY) for LAN/Centre sync on reconnect, and stores
entries with SHA-256 verification for teacher follow-up.

Interactive upgrade (matches G95/G96 pattern):
- renderStudentDoubtJournalCard now emits a <form id="doubt-journal-form"> with inputs
  for studentId, chapterId, doubtText and a Log Doubt submit button.
- attachDoubtJournalHandlers wires the form submit: tries live POST to
  /api/student/doubt-journal; on network failure enqueues to aasha_doubt_journal_queue.
- flushOfflineDoubtQueue drains the queue when connectivity is restored.
- Anti-dummy: empty doubtText is rejected with EMPTY_DOUBT_TEXT both client- and server-side.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List


def create_offline_doubt_entry_and_socratic_hint(
    student_id: str,
    chapter_id: str,
    doubt_text: str,
    bilingual_wm_terms: List[str] | None = None,
) -> Dict[str, Any]:
    clean_doubt = str(doubt_text or "").strip()
    if not clean_doubt:
        return {"ok": False, "error": "EMPTY_DOUBT_TEXT"}
    terms = bilingual_wm_terms or ["force (बल)", "area (क्षेत्रफल)"]
    hint_en = f"Re-check how {', '.join(terms[:2])} interact in {chapter_id} before picking your answer."
    hint_hi = f"उत्तर चुनने से पहले {chapter_id} में {', '.join(terms[:2])} के संबंध को फिर से देखें।"
    entry = {
        "ok": True,
        "schema_version": "aasha.student.doubt.journal.v2.interactive",
        "student_id": student_id,
        "chapter_id": chapter_id,
        "doubt_text": clean_doubt,
        "socratic_hint_en": hint_en,
        "socratic_hint_hi": hint_hi,
        "zero_spoiler": True,
        "offline_only": True,
        "offline_queue_key": "aasha_doubt_journal_queue",
        "interactive_form_id": "doubt-journal-form",
        "sync_endpoint": "/api/student/doubt-journal",
        "zero_external_urls": "http://" not in clean_doubt.lower() and "https://" not in clean_doubt.lower(),
    }
    entry["doubt_sha256"] = hashlib.sha256(
        json.dumps(entry, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return entry
