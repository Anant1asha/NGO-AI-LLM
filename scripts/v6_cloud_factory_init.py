#!/usr/bin/env python3
"""Initialize AASHA AIOS v6 Cloud Factory sync queues."""
import json
import os
from pathlib import Path

SYNC_DIRS = [
    "colab_queue",
    "colab_done",
    "colab_failed",
    "HITL_REVIEW_QUEUE",
    "source_pdfs",
    "datasets",
]

def main() -> None:
    sync_root = Path(os.environ.get("AASHA_AIOS_SYNC", r"G:\My Drive\AASHA_AIOS_SYNC"))
    if not sync_root.exists():
        sync_root = Path("AASHA_AIOS_SYNC")
    created = []
    for d in SYNC_DIRS:
        p = sync_root / d
        p.mkdir(parents=True, exist_ok=True)
        created.append(str(p))
    print(json.dumps({"ok": True, "sync_root": str(sync_root), "queues": created}, indent=2))

if __name__ == "__main__":
    main()
