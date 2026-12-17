import json
import sqlite3
import sys
from pathlib import Path

MAX_KPACK_BYTES = 15_728_640


def _build_sqlite_kpack(kpack_path: Path, payload: dict) -> int:
    kpack_path.parent.mkdir(parents=True, exist_ok=True)
    if kpack_path.exists():
        kpack_path.unlink()

    stage1 = payload.get("stage1", {})
    stage2 = payload.get("stage2", {})
    stage3 = payload.get("stage3", {})
    chapter_id = payload.get("chapterId") or "chapter_v6"
    helpline = payload.get("adminHelplineSms") or "+919999999999"

    conn = sqlite3.connect(str(kpack_path))
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE TABLE chapter_meta (
            chapter_id TEXT PRIMARY KEY,
            release_status TEXT NOT NULL,
            default_lang_mode TEXT NOT NULL,
            admin_helpline_sms TEXT NOT NULL,
            similarity_threshold REAL NOT NULL
        );
        CREATE TABLE learning_blocks (
            block_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content_en TEXT NOT NULL,
            content_hi TEXT NOT NULL
        );
        CREATE TABLE interactive_labs (
            lab_id TEXT PRIMARY KEY,
            html_payload TEXT NOT NULL
        );
        CREATE TABLE kb_vectors (
            vec_id TEXT PRIMARY KEY,
            embedding_json TEXT NOT NULL
        );
        """
    )

    cur.execute(
        "INSERT INTO chapter_meta VALUES (?, ?, ?, ?, ?)",
        (chapter_id, "PENDING_REVIEW", "HINGLISH", helpline, 0.68),
    )

    for blk in stage2.get("learning_blocks", []):
        cur.execute(
            "INSERT INTO learning_blocks VALUES (?, ?, ?, ?)",
            (blk["block_id"], blk["title"], blk["content_en"], blk["content_hi"]),
        )

    labs = stage3.get("selected_labs") or [
        {"id": "AVR-P301", "html": '<div data-tap-select="true">Interactive Lab 1</div>'},
        {"id": "F01", "html": '<div data-tap-select="true">Interactive Lab 2</div>'},
    ]
    for idx, lab in enumerate(labs[:4]):
        lab_id = str(lab.get("id") or f"lab-{idx + 1}")
        html = lab.get("html") or f'<div data-tap-select="true">{lab_id}</div>'
        cur.execute("INSERT INTO interactive_labs VALUES (?, ?)", (lab_id, html))

    cur.execute("INSERT INTO kb_vectors VALUES (?, ?)", ("vec-1", json.dumps([0] * 16)))
    conn.commit()
    conn.close()
    return kpack_path.stat().st_size


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    kpack_path = Path(payload.get("kpackPath") or payload.get("output_path") or "HITL_REVIEW_QUEUE/output.kpack")
    size_bytes = _build_sqlite_kpack(kpack_path, payload)
    out = {
        "ok": 0 < size_bytes <= MAX_KPACK_BYTES,
        "kpackPath": str(kpack_path),
        "sizeBytes": size_bytes,
        "release_status": "PENDING_REVIEW",
    }
    sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
