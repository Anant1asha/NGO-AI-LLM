"""TASK-PWA-E2E-03: Live Student PWA End-to-End Test in Headless Chromium 156.

Boots the real Fastify server (Aasha-AI/server/server.js) + SQLite DB, opens the real
Student PWA in Headless Chrome 156 via CDP, tests navigation, chapter launch, mid-chapter
session resume across page reload, TEAS mastery postMessage -> server sync, and 0 V8 errors.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

from tests.test_gap_v7_03_chromium_cdp_headless import CHROMIUM_BIN, SimpleCDPClient, _find_free_port

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestStudentPwaLiveE2EChromium(unittest.TestCase):
    def test_student_pwa_learn_resume_mastery_sync_e2e(self) -> None:
        if not CHROMIUM_BIN.exists():
            self.skipTest(f"{CHROMIUM_BIN} not present")

        tmp_dir = Path(tempfile.mkdtemp(prefix="aasha-pwa-e2e-"))
        db_path = tmp_dir / "e2e_aasha.db"
        server_port = _find_free_port()
        cdp_port = _find_free_port()
        user_data_dir = tmp_dir / "chrome-profile"
        user_data_dir.mkdir(parents=True, exist_ok=True)

        env = os.environ.copy()
        env["AASHA_DB_PATH"] = str(db_path)
        env["PORT"] = str(server_port)

        server_proc = subprocess.Popen(
            [
                "node",
                "-e",
                (
                    "import('./Aasha-AI/server/server.js').then(async ({ buildServer }) => {"
                    "  const app = buildServer();"
                    f"  await app.listen({{ port: {server_port}, host: '127.0.0.1' }});"
                    "  console.log('READY');"
                    "});"
                ),
            ],
            cwd=str(REPO_ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )

        chrome_proc = None
        cdp = None
        try:
            # Wait for Fastify server READY
            base_url = f"http://127.0.0.1:{server_port}"
            deadline = time.time() + 12.0
            ready = False
            while time.time() < deadline:
                try:
                    with urllib.request.urlopen(f"{base_url}/", timeout=1.0) as resp:
                        if resp.status == 200:
                            ready = True
                            break
                except Exception:
                    time.sleep(0.2)
            self.assertTrue(ready, "Fastify server did not become ready in time")

            chrome_proc = subprocess.Popen(
                [
                    str(CHROMIUM_BIN),
                    "--headless",
                    "--no-sandbox",
                    "--disable-gpu",
                    "--disable-dev-shm-usage",
                    "--host-resolver-rules=MAP aasha.local 127.0.0.1",
                    f"--remote-debugging-port={cdp_port}",
                    f"--user-data-dir={user_data_dir}",
                    "about:blank",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

            ws_url = None
            deadline = time.time() + 10.0
            while time.time() < deadline:
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json", timeout=1.0) as resp:
                        targets = json.loads(resp.read().decode("utf-8"))
                    page_targets = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                    if page_targets:
                        ws_url = page_targets[0]["webSocketDebuggerUrl"]
                        break
                except Exception:
                    time.sleep(0.2)
            self.assertIsNotNone(ws_url, "Chromium CDP target did not appear")

            cdp = SimpleCDPClient(ws_url)
            cdp.send_cmd("Page.enable")
            cdp.send_cmd("Runtime.enable")

            def eval_js(expr: str):
                res = cdp.send_cmd(
                    "Runtime.evaluate",
                    {"expression": expr, "returnByValue": True, "awaitPromise": True},
                )
                if "exceptionDetails" in res:
                    raise AssertionError(f"V8 exception in {expr[:80]}: {res['exceptionDetails']}")
                return res.get("result", {}).get("value")

            # 1. Navigate to real Student PWA
            cdp.send_cmd("Page.navigate", {"url": f"http://aasha.local:{server_port}/"})
            for _ in range(30):
                if eval_js("Boolean(document.getElementById('home-dashboard-view'))"):
                    break
                time.sleep(0.2)
            self.assertTrue(eval_js("Boolean(document.getElementById('home-dashboard-view'))"), "Home dashboard did not render")

            # Install runtime error tracker
            eval_js("""
                window.__e2eErrors = [];
                window.addEventListener('error', (e) => window.__e2eErrors.push(e.message));
                window.addEventListener('unhandledrejection', (e) => window.__e2eErrors.push(String(e.reason)));
            """)

            # 2. Switch to Learn tab & launch first chapter
            eval_js("document.querySelector('.nav-btn[data-tab=\"learn\"]').click()")
            for _ in range(20):
                if eval_js("Boolean(document.getElementById('learn-catalogue-view'))"):
                    break
                time.sleep(0.1)
            self.assertTrue(eval_js("Boolean(document.getElementById('learn-catalogue-view'))"))

            eval_js("document.querySelector('.btn-launch-chapter').click()")
            self.assertTrue(eval_js("Boolean(document.getElementById('chapter-player-modal'))"))
            launched_ch = eval_js("document.getElementById('chapter-player-modal').getAttribute('data-chapter-id')")
            self.assertTrue(launched_ch, "Chapter player modal must expose data-chapter-id")

            # 3. Simulate mid-chapter TEAS_SESSION_PROGRESS (Node 3, Step 2 -> nIdx=2, sIdx=1)
            eval_js(f"""
                window.postMessage({{
                    type: 'TEAS_SESSION_PROGRESS',
                    chapterId: {json.dumps(launched_ch)},
                    mode: 'learn',
                    nIdx: 2,
                    sIdx: 1
                }}, '*');
            """)
            time.sleep(0.2)
            eval_js("document.querySelector('[data-action=\"close-chapter-player\"]').click()")

            # 4. Reload entire Student PWA and verify session resume persists across reload
            cdp.send_cmd("Page.reload", {"ignoreCache": False})
            for _ in range(30):
                if eval_js("Boolean(document.getElementById('home-dashboard-view'))"):
                    break
                time.sleep(0.2)

            eval_js("window.__e2eErrors = []; window.addEventListener('error', e => window.__e2eErrors.push(e.message)); window.addEventListener('unhandledrejection', e => window.__e2eErrors.push(String(e.reason)));")
            home_text = eval_js("document.getElementById('home-dashboard-view').innerText")
            self.assertIn("Resume Node 3, Step 2", home_text)

            # Re-open chapter from Home Continue button -> verify #resume=2:1 on iframe
            eval_js("document.querySelector('#home-dashboard-view [data-action=\"launch-chapter\"]').click()")
            iframe_src = eval_js("document.getElementById('chapter-player-iframe').getAttribute('src')")
            self.assertIn("#resume=2:1", iframe_src)
            self.assertTrue(eval_js("Boolean(document.getElementById('chapter-resume-pill'))"))

            # 5. Emit TEAS_CHAPTER_MASTERY with valid answer key -> auto-sync to Fastify server
            eval_js(f"""
                window.postMessage({{
                    type: 'TEAS_CHAPTER_MASTERY',
                    chapterId: {json.dumps(launched_ch)},
                    nodeId: 'N_END',
                    questionId: 'q_e2e_1',
                    question: {{
                        options: [
                            {{ t: '3/4', c: true, m: '' }},
                            {{ t: '4/3', c: false, m: 'Swapped numerator and denominator' }}
                        ]
                    }},
                    selectedResponse: '3/4',
                    hintUsed: false,
                    timeSpent: 14,
                    score: 100
                }}, '*');
            """)

            # Wait for background syncNowWithServer to complete and update toast
            synced_ok = False
            for _ in range(30):
                toast_txt = eval_js("document.getElementById('toast-mount')?.innerText || ''")
                if "TEAS Server Certified" in toast_txt:
                    synced_ok = True
                    break
                time.sleep(0.2)
            last_toast = eval_js("document.getElementById('toast-mount')?.innerHTML || ''")
            ls = eval_js("localStorage.getItem('aasha_student_pwa_state_v2')")
            self.assertTrue(synced_ok, f"Live PWA auto-sync did not reach TEAS Server Certified state; toast={last_toast!r}; errs={eval_js('window.__e2eErrors')}; ls={ls[:300] if ls else None}")

            # Verify server DB recorded mastery & 4-dimension profile
            with urllib.request.urlopen(f"{base_url}/api/student/stu_local_01/teas-mastery", timeout=3.0) as resp:
                teas_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(teas_data["status"], "ok")
            self.assertGreaterEqual(len(teas_data["chapters"]), 1)
            self.assertEqual(teas_data["dimensions"]["engagement"]["attempts_count"], 1)
            self.assertEqual(teas_data["dimensions"]["understanding"]["independent_correct_count"], 1)
            self.assertEqual(teas_data["dimensions"]["mastery"]["sufficient_evidence"], False)

            # Navigate back to Home tab and verify 4-dimension TEAS card reflects TEAS_SERVER authority
            eval_js("""document.querySelector('[data-tab="home"]')?.click()""")
            time.sleep(0.3)
            dim_auth = eval_js("document.getElementById('teas-four-dimensions-card')?.dataset?.authority || ''")
            self.assertEqual(dim_auth, "TEAS_SERVER")
            self.assertTrue(eval_js("document.querySelectorAll('[data-teas-dim]').length === 4"))

            # Navigate to Store tab, redeem item_pencil_pack (50 coins) with Facilitator PIN 1080
            eval_js('''document.querySelector('[data-tab="store"]')?.click()''')
            time.sleep(0.2)
            eval_js('''document.querySelector('.btn-redeem[data-item-id="item_pencil_pack"]')?.click()''')
            time.sleep(0.2)
            eval_js('''(() => { const inp = document.getElementById('facilitator-pin-input'); if (inp) inp.value = '1080'; })()''')
            eval_js('''document.querySelector('[data-action="confirm-pin-modal"]')?.click()''')
            redeem_ok = False
            for _ in range(30):
                r_txt = eval_js("document.getElementById('store-redemption-toast')?.innerText || ''")
                if "Server Verified!" in r_txt:
                    redeem_ok = True
                    break
                time.sleep(0.2)
            diag = eval_js("""JSON.stringify({tab: document.querySelector('.store-view') ? 'store' : 'other', coins: document.querySelector('.coin-pill')?.innerText || '', modal: Boolean(document.getElementById('facilitator-pin-modal')), toast: document.getElementById('toast-mount')?.innerText || '', errs: window.__e2eErrors})""")
            self.assertTrue(redeem_ok, f"Store redemption failed: {diag}")

            with urllib.request.urlopen(f"{base_url}/api/teacher/cohort-summary", timeout=3.0) as resp:
                cohort_data = json.loads(resp.read().decode("utf-8"))
            self.assertGreaterEqual(len(cohort_data.get("recentRedemptions", [])), 1)
            self.assertEqual(cohort_data["recentRedemptions"][0]["item_id"], "item_pencil_pack")
            with urllib.request.urlopen(f"{base_url}/api/student/stu_local_01/tokens", timeout=3.0) as resp:
                tok_data = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(tok_data["balance"], 50)

            # Verify offline .kpack TEAS outbox replay via #btn-sync-outbox in live Chromium
            eval_js('''(() => {
                localStorage.setItem('aasha_kpack_teas_outbox', JSON.stringify([{
                    id: 'stu_local_01:NCERT_G08_SCI_CH11_KPACK:DIAG-1:offline',
                    chapter_id: 'NCERT_G08_SCI_CH11_KPACK',
                    atomic_node_id: 'NCERT_G08_SCI_CH11_KPACK:TLN-1',
                    tln_id: 'NCERT_G08_SCI_CH11_KPACK',
                    question_id: 'DIAG-1',
                    assessment_id: 'NCERT_G08_SCI_CH11_KPACK:kpack_diag',
                    selected_response: 'Pascal',
                    hint_used: false,
                    time_spent: 12,
                    question: {
                        id: 'DIAG-1',
                        options: [
                            { t: 'Pascal', c: true, m: '' },
                            { t: 'Newton', c: false, m: 'Newton is the unit of force, not pressure.' }
                        ]
                    }
                }]));
            })()''')
            eval_js('''document.querySelector('[data-tab="store"]')?.click()''')
            time.sleep(0.2)
            eval_js('''document.getElementById('btn-sync-outbox')?.click()''')
            kpack_flushed = False
            for _ in range(30):
                if eval_js("localStorage.getItem('aasha_kpack_teas_outbox')") is None:
                    kpack_flushed = True
                    break
                time.sleep(0.2)
            self.assertTrue(kpack_flushed, 'Offline .kpack TEAS outbox was not flushed by #btn-sync-outbox')
            with urllib.request.urlopen(f'{base_url}/api/student/stu_local_01/teas-mastery', timeout=3.0) as resp:
                teas_after = json.loads(resp.read().decode('utf-8'))
            ch_ids = [c.get('chapterId') for c in teas_after.get('chapters', [])]
            self.assertIn('NCERT_G08_SCI_CH11_KPACK', ch_ids, f'Replayed .kpack chapter missing from teas-mastery: {ch_ids}')
            e2e_errors = eval_js("window.__e2eErrors || []")
            self.assertEqual(e2e_errors, [], f"Unexpected browser runtime errors: {e2e_errors}")

        finally:
            if cdp:
                cdp.close()
            if chrome_proc:
                chrome_proc.terminate()
                try:
                    chrome_proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    chrome_proc.kill()
            if server_proc:
                server_proc.terminate()
                if server_proc.stdout: server_proc.stdout.close()
                if server_proc.stderr: server_proc.stderr.close()
                try:
                    server_proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    server_proc.kill()
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
