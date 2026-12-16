FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json ./
RUN npm install --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app/carbon
COPY carbon/analyze.py carbon/server.py ./
COPY carbon/data/ ./data/
COPY carbon/reports/ ./reports/
COPY --from=web /web/dist /app/web/dist
COPY web/public/ /app/web/dist/
ENV PORT=8080 CARBON_WEB=/app/web/dist CARBON_CACHE=/tmp/registry_cache.json PYTHONUNBUFFERED=1
CMD ["sh", "-c", "cp -n data/registry_cache.json /tmp/registry_cache.json 2>/dev/null; exec python3 server.py"]
