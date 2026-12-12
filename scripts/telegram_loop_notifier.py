#!/usr/bin/env python3
"""
AASHA AIOS Full-System Telegram Notifier & Direct Command Poller.

Used by Colab, Kaggle Dual T4, and CI/verify_ecosystem.mjs when the local PC
or n8n instance is offline. Reads TELEGRAM_BOT_TOKEN and
AASHA_SUPERADMIN_TELEGRAM_CHAT_ID strictly from runtime environment variables
(zero hardcoded secrets; SEC-001 compliant).
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SUPPORTED_COMMANDS = {"/build", "/verify", "/deploy", "/harvest", "/gpubuild", "/status"}


def get_telegram_credentials() -> tuple[str, str]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("AASHA_SUPERADMIN_TELEGRAM_CHAT_ID", "").strip()
    return token, chat_id


def send_telegram_message(
    text: str,
    reply_markup: dict[str, Any] | None = None,
    timeout_sec: int = 10,
) -> dict[str, Any]:
    token, chat_id = get_telegram_credentials()
    if not token or not chat_id:
        return {"sent": False, "reason": "MISSING_TELEGRAM_CREDENTIALS"}

    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": str(text)[:4000],
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return {"sent": bool(body.get("ok")), "result": body.get("result", {})}
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"sent": False, "reason": type(exc).__name__}


def notify_build_cycle(
    plane: str,
    objective_id: str,
    status: str,
    commit_sha: str = "HEAD",
    summary: str = "",
    extras: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%SZ")
    lines = [
        f"[AASHA AIOS | {plane}] {status}: {objective_id}",
        f"Branch: aios/v2-bootstrap | Commit: {commit_sha} | UTC: {ts}",
    ]
    if summary:
        lines.append(summary)
    if extras:
        for k, v in extras.items():
            lines.append(f"- {k}: {v}")
    return send_telegram_message("\n".join(lines))


def parse_superadmin_command(text: str, chat_id: str | int, allowed_chat_id: str) -> dict[str, Any]:
    if not allowed_chat_id or str(chat_id) != str(allowed_chat_id):
        return {"accepted": False, "reason": "UNAUTHORIZED_CHAT"}
    clean = str(text or "").strip()
    if not clean.startswith("/"):
        return {"accepted": False, "reason": "NOT_A_COMMAND"}
    cmd = clean.split()[0].split("@")[0].lower()
    if cmd not in SUPPORTED_COMMANDS:
        return {"accepted": False, "reason": "UNSUPPORTED_COMMAND", "command": cmd}
    args = clean[len(clean.split()[0]):].strip()
    return {
        "accepted": True,
        "command": cmd,
        "args": args,
        "chat_id": str(chat_id),
        "queued_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def poll_telegram_commands(
    queue_dir: Path,
    offset: int | None = None,
    timeout_sec: int = 10,
) -> dict[str, Any]:
    token, allowed_chat_id = get_telegram_credentials()
    if not token or not allowed_chat_id:
        return {"polled": False, "reason": "MISSING_TELEGRAM_CREDENTIALS", "queued_jobs": []}

    url = f"https://api.telegram.org/bot{token}/getUpdates"
    if offset is not None:
        url += f"?offset={int(offset)}&timeout=0"

    try:
        with urllib.request.urlopen(url, timeout=timeout_sec) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return {"polled": False, "reason": type(exc).__name__, "queued_jobs": []}

    queue_dir.mkdir(parents=True, exist_ok=True)
    queued_jobs: list[str] = []
    max_update_id = offset

    for upd in data.get("result", []):
        upd_id = upd.get("update_id")
        if isinstance(upd_id, int):
            max_update_id = upd_id + 1 if max_update_id is None else max(max_update_id, upd_id + 1)
        msg = upd.get("message") or {}
        chat_id = (msg.get("chat") or {}).get("id")
        parsed = parse_superadmin_command(msg.get("text", ""), chat_id, allowed_chat_id)
        if not parsed.get("accepted"):
            continue
        job_id = f"tg_{int(time.time() * 1000)}_{upd_id or 0}"
        job_payload = {
            "job_id": job_id,
            "job_type": parsed["command"].lstrip("/"),
            "args": parsed["args"],
            "requested_by_chat_id": parsed["chat_id"],
            "queued_at_utc": parsed["queued_at_utc"],
        }
        job_path = queue_dir / f"job_{job_id}.json"
        tmp_path = job_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(job_payload, indent=2), encoding="utf-8")
        tmp_path.replace(job_path)
        queued_jobs.append(job_path.name)

    return {"polled": True, "next_offset": max_update_id, "queued_jobs": queued_jobs}

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="AASHA AIOS Full-System Telegram Notifier")
    parser.add_argument("--plane", default="COLAB_KAGGLE_3PLANE")
    parser.add_argument("--objective", default="FULL_SYSTEM_VERIFY")
    parser.add_argument("--status", default="PASS")
    parser.add_argument("--commit", default="HEAD")
    parser.add_argument("--summary", default="")
    args = parser.parse_args()
    res = notify_build_cycle(
        plane=args.plane,
        objective_id=args.objective,
        status=args.status,
        commit_sha=args.commit,
        summary=args.summary,
    )
    print(json.dumps(res))
