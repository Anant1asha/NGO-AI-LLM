import json
import re
import sqlite3
import sys
from pathlib import Path

URL_RE = re.compile(r"https?://[^\s\"'<>)]+", re.IGNORECASE)


def _strip_urls(text: str) -> str:
    return URL_RE.sub("", text)


def main() -> None:
    payload = json.loads(sys.stdin.read() or "{}")
    kpack_raw = str(payload.get("kpackPath") or "").strip()
    kpack_path = Path(kpack_raw) if kpack_raw else None
    attempt = int(payload.get("attempt") or 1)
    healed = False

    if kpack_path and kpack_path.is_file():
        conn = sqlite3.connect(str(kpack_path))
        cur = conn.cursor()
        for table, col in [("interactive_labs", "html_payload"), ("learning_blocks", "content_en")]:
            try:
                rows = cur.execute(f"SELECT rowid, {col} FROM {table}").fetchall()
                for rowid, val in rows:
                    if isinstance(val, str) and URL_RE.search(val):
                        cur.execute(f"UPDATE {table} SET {col} = ? WHERE rowid = ?", (_strip_urls(val), rowid))
                        healed = True
            except sqlite3.OperationalError:
                pass
        conn.commit()
        conn.close()

    sys.stdout.write(json.dumps({"ok": True, "healed": healed, "attempt": attempt}))


if __name__ == "__main__":
    main()
