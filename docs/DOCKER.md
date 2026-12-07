# Anantasha Foundation — Docker Architecture & Operations Guide

## Architecture Overview

```text
+-------------------------------------------------------------------+
| Anantasha Docker Ecosystem (docker-compose.yml)                   |
|                                                                   |
|  [api] (docker/production.Dockerfile)                             |
|    - Node 22 slim, non-root USER node, port 3000                  |
|    - /healthz healthcheck, persistent SQLite volume (aasha-api-data)
|    - Connects to host 9Router via host.docker.internal:20128/v1   |
|                                                                   |
|  [builder-qa] (docker/development.Dockerfile, profile: qa)        |
|    - Node 22 + Python 3.12 + Chromium                             |
|    - Runs Laya tests, V6 chapter compilation, Quality Floor Gate, |
|      and L-Truth benchmark in a reproducible container            |
+-------------------------------------------------------------------+
```

## Quick Start (Development)

1. Copy `.env.example` to `.env` (never commit `.env`):
   ```bash
   cp .env.example .env
   ```
2. Validate Compose configuration:
   ```bash
   docker compose config
   ```
3. Start the API service:
   ```bash
   docker compose up --build -d api
   ```
4. Verify health:
   ```bash
   curl http://localhost:3000/healthz
   ```

## Running Containerized Chapter Builder & QA Gate

Run Laya 4-layer tests, V6 compilation + `quality_floor_gate.ts`, and `qa_ltruth_benchmark.js` inside Docker:

```bash
docker compose --profile qa run --rm builder-qa
```

## Production Hardening & Rollback

Start with hardened production overrides (`read_only: true`, `cap_drop: ALL`, `no-new-privileges`, CPU/memory limits):

```bash
docker compose -f docker-compose.yml -f docker-compose.production.yml up --build -d api
```

To roll back to a previous tagged image:

```bash
docker tag anantasha-aasha-api:<previous-tag> anantasha-aasha-api:latest
docker compose -f docker-compose.yml -f docker-compose.production.yml up -d api
```
