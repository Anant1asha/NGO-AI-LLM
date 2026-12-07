FROM node:20-bookworm-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv sqlite3 git zip ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY package.json ./
RUN npm install --no-audit --no-fund || true

COPY Aasha-AI/server/package.json ./Aasha-AI/server/package.json
RUN cd Aasha-AI/server && npm install --no-audit --no-fund || true

COPY . .

ENV NODE_ENV=production
ENV PYTHONPATH=/app/src:/app
ENV PORT=3000

EXPOSE 3000

CMD ["node", "Aasha-AI/server/server.js"]
