# syntax=docker/dockerfile:1
# Multi-stage production image; build tooling and compiler dependencies stay out of runtime.
FROM node:22-bookworm-slim AS build
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 make g++ \
    && rm -rf /var/lib/apt/lists/*

COPY Aasha-AI/server/package.json Aasha-AI/server/package-lock.json ./
RUN --mount=type=cache,target=/root/.npm \
    npm ci --omit=dev --no-audit --no-fund

FROM node:22-bookworm-slim AS runtime
ENV NODE_ENV=production \
    PORT=3000 \
    DB_PATH=/data/offline_sync.db \
    AASHA_DB_PATH=/data/offline_sync.db \
    JOB_WORK_ROOT=/work \
    PYTHON_BIN=python3 \
    PYTHONPATH=/app/src

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --chown=node:node Aasha-AI/server/package.json Aasha-AI/server/server.js ./Aasha-AI/server/
COPY --chown=node:node src ./src
COPY --chown=node:node Aasha-AI/aasha-pipeline-with-master-json/src ./Aasha-AI/aasha-pipeline-with-master-json/src
COPY --chown=node:node scripts/verify-gate.mjs ./scripts/verify-gate.mjs
COPY --chown=node:node Aasha-AI/aasha-pipeline-with-master-json/template/aasha-arena-template.html Aasha-AI/aasha-pipeline-with-master-json/template/aasha-learn-template.html ./Aasha-AI/aasha-pipeline-with-master-json/template/
COPY --chown=node:node Aasha-AI/aasha-pipeline-with-master-json/config/defaults_expanded_v2.json Aasha-AI/aasha-pipeline-with-master-json/config/lle_master_pack.json ./Aasha-AI/aasha-pipeline-with-master-json/config/
COPY --chown=node:node Aasha-AI/aasha-pipeline-with-master-json/qa ./Aasha-AI/aasha-pipeline-with-master-json/qa
RUN install -d -o node -g node /data /work
USER node

EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD node -e "require('http').get('http://127.0.0.1:' + (process.env.PORT || 3000) + '/healthz', (r) => process.exit(r.statusCode === 200 ? 0 : 1)).on('error', () => process.exit(1))"

CMD ["node", "Aasha-AI/server/server.js"]
