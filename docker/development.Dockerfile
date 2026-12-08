# Reproducible Development, Chapter Builder & QA/CDP Container
FROM node:22-bookworm-slim AS dev-qa
WORKDIR /workspace

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       python3 python3-pip python3-venv git curl chromium \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/qa-venv && /opt/qa-venv/bin/pip install --no-cache-dir "pydantic>=2.9.0" pillow pypdf reportlab pyyaml pytest pymupdf tenacity
ENV PATH="/opt/qa-venv/bin:${PATH}" \
    CHROME_BIN=/usr/bin/chromium \
    PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium \
    ALLOW_PAID_GEMINI_FALLBACK=false \
    AASHA_OFFLINE=1

COPY package.json ./
COPY Aasha-AI/package.json ./Aasha-AI/package.json
RUN npm --prefix Aasha-AI install --no-audit --no-fund

CMD ["bash"]
