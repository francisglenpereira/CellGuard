FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 \
    CELLGUARD_HOST=0.0.0.0 CELLGUARD_SAMPLES=/app/samples CELLGUARD_STATIC=/app/static
WORKDIR /app
COPY backend/pyproject.toml backend/
COPY backend/cellguard backend/cellguard
RUN pip install ./backend
COPY samples samples
COPY LICENSE* THIRD_PARTY_LICENSES.md ./
COPY --from=web /web/dist static
RUN useradd --system --no-create-home cellguard
USER cellguard
EXPOSE 8000
HEALTHCHECK CMD python -c "import os,urllib.request;urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",8000)}/api/health')"
CMD ["python", "-m", "cellguard"]
