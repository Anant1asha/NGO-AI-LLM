# Reproducible Development, Chapter Builder & QA/CDP Container
FROM node:22-bookworm-slim AS dev-qa
WORKDIR /workspace

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       python3 python3-pip python3-venv git curl chromium \
    && rm -rf /var/lib/apt/lists/*

ENV CHROME_BIN=/usr/bin/chromium \
    PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium \
    ALLOW_PAID_GEMINI_FALLBACK=false \
    AASHA_OFFLINE=1

COPY package.json ./
COPY Aasha-AI/package.json ./Aasha-AI/package.json
RUN npm --prefix Aasha-AI install --no-audit --no-fund

CMD ["bash"]
