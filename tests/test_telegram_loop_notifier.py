import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts.telegram_loop_notifier import (
    notify_build_cycle,
    parse_superadmin_command,
    poll_telegram_commands,
    send_telegram_message,
)


class TestTelegramLoopNotifier(unittest.TestCase):
    def test_missing_credentials_graceful_noop(self):
        with patch.dict(os.environ, {}, clear=True):
            res = send_telegram_message("hello")
            self.assertFalse(res["sent"])
            self.assertEqual(res["reason"], "MISSING_TELEGRAM_CREDENTIALS")

    def test_notify_build_cycle_sends_payload(self):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({"ok": True, "result": {"message_id": 42}}).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        mock_resp.__exit__.return_value = False

        with patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "123456:TEST_TOKEN_DO_NOT_LEAK",
                "AASHA_SUPERADMIN_TELEGRAM_CHAT_ID": "99887766",
            },
            clear=False,
        ), patch("urllib.request.urlopen", return_value=mock_resp) as mock_open:
            res = notify_build_cycle(
                plane="COLAB_KAGGLE_3PLANE",
                objective_id="FULL_SYSTEM_VERIFY",
                status="PASS",
                commit_sha="93471c5",
                summary="21/21 suites PASSED",
            )
            self.assertTrue(res["sent"])
            req = mock_open.call_args[0][0]
            body = json.loads(req.data.decode("utf-8"))
            self.assertEqual(body["chat_id"], "99887766")
            self.assertIn("FULL_SYSTEM_VERIFY", body["text"])
            self.assertNotIn("TEST_TOKEN_DO_NOT_LEAK", body["text"])

    def test_parse_and_poll_superadmin_allowlist(self):
        denied = parse_superadmin_command("/build all", 111111, "99887766")
        self.assertFalse(denied["accepted"])
        self.assertEqual(denied["reason"], "UNAUTHORIZED_CHAT")

        updates_payload = {
            "ok": True,
            "result": [
                {"update_id": 100, "message": {"chat": {"id": 111111}, "text": "/build hacker"}},
                {"update_id": 101, "message": {"chat": {"id": 99887766}, "text": "/build full-platform"}},
                {"update_id": 102, "message": {"chat": {"id": 99887766}, "text": "/deploy docker"}},
            ],
        }
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(updates_payload).encode("utf-8")
        mock_resp.__enter__.return_value = mock_resp
        mock_resp.__exit__.return_value = False

        with tempfile.TemporaryDirectory() as tmp:
            qdir = Path(tmp) / "colab_queue"
            with patch.dict(
                os.environ,
                {
                    "TELEGRAM_BOT_TOKEN": "123456:TEST_TOKEN_DO_NOT_LEAK",
                    "AASHA_SUPERADMIN_TELEGRAM_CHAT_ID": "99887766",
                },
                clear=False,
            ), patch("urllib.request.urlopen", return_value=mock_resp):
                polled = poll_telegram_commands(qdir)
                self.assertTrue(polled["polled"])
                self.assertEqual(polled["next_offset"], 103)
                self.assertEqual(len(polled["queued_jobs"]), 2)
                jobs = sorted(qdir.glob("job_*.json"))
                self.assertEqual(len(jobs), 2)
                types = sorted(json.loads(j.read_text(encoding="utf-8"))["job_type"] for j in jobs)
                self.assertEqual(types, ["build", "deploy"])

    def test_n8n_full_system_workflow_has_allowlist(self):
        wf_path = Path("automation/n8n/aasha_full_system_build_deploy_hitl.json")
        self.assertTrue(wf_path.exists())
        raw = wf_path.read_text(encoding="utf-8")
        self.assertIn("AASHA_SUPERADMIN_TELEGRAM_CHAT_ID", raw)
        self.assertIn("Parse Full-System Command", raw)
        self.assertIn("Answer Callback Query", raw)
        parsed = json.loads(raw)
        self.assertGreaterEqual(len(parsed.get("nodes", [])), 10)


if __name__ == "__main__":
    unittest.main()
