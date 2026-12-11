---
name: n8n-trigger
description: >-
  Orchestrates and queries n8n automation pipelines (curriculum PDF ingestion,
  webhook alerts, teacher feedback loops, and scheduled state backups).
---

# /n8n-trigger: Headless Automation Pipeline Orchestrator

Integrates the AASHA AIOS orchestrator with external workflows hosted on n8n (`https://airtribe.app.n8n.cloud/`).

## Headless Zero-Consent Architecture
To avoid repetitive, blocking browser OAuth consent redirects (`https://airtribe.app.n8n.cloud/oauth/consent`), all automation triggers execute **headlessly** via direct outbound HTTPS requests with persistent Bearer/API token authorization.

- **Zero Browser Popups**: Pipeline tasks, curriculum ingestion, and automated backups run autonomously without user prompt disruption.
- **Outbound Boundary Invariant**: All connections are outbound client requests over HTTPS (`443`). No local listening ports or tunnels (`ngrok`) are opened.

## Capabilities

* **Curriculum Ingestion**: Webhook triggers when new state syllabus PDFs are uploaded.
* **Teacher Feedback Ingress**: Receives educator reviews and passes them into the Chāṇakya governance loop.
* **Zero-Cost Scheduled Backups**: Triggers regular SQLite and episodic memory exports to local disk.

## CLI Usage
```bash
# Check connectivity headlessly (verifies 200 OK without browser prompts):
node scripts/n8n_headless_client.mjs --check

# Trigger a specific webhook workflow:
node scripts/n8n_headless_client.mjs trigger /webhook/curriculum-ingest
node scripts/n8n_headless_client.mjs trigger /webhook/state-backup
```

## Telegram Mentor Bot & Outbound Poller
* **Live Workflow**: `AASHA Telegram & Worker Bridge` (`bBpi3uibVFF4ukT0`)
  * Ingress: `POST /webhook/aasha-telegram-ingress`
  * Poll: `GET /webhook/aasha-worker/next-job` (treat empty 200 body as `{ empty: true }`)
  * Sync: `POST /webhook/aasha-worker/sync`
* **Data Tables**: `aasha_telegram_teachers` (`jgp2kmAee5sXjJO1`), `aasha_compile_jobs` (`877CgtIcqR852VJH`), `aasha_mentor_feedback` (`FiaTRv2dxWoSsOg9`)
* **Local Worker**: `npm run bot:worker` (`scripts/telegram_n8n_worker.mjs`) — polls outbound over HTTPS, keeps `TELEGRAM_BOT_TOKEN` in `Aasha-AI/.env` only.

## n8n Agent Anti-Bleed Guard
* Attaching a new OpenRouter credential in the n8n Agent UI can reset `model` to a paid default (e.g. `openrouter/anthropic/claude-sonnet-5.5`).
* Always inspect `get_agent` after credential attachment and `mutate_agent` (`config.patch` `/model`) back to an approved `:free` model before `validate_agent` and `publish_agent`.
