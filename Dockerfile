# Host-neutral image: the Node stage builds the static site, the Python stage serves it with the API on $PORT.

FROM node:22-slim AS web
WORKDIR /web
ENV NEXT_TELEMETRY_DISABLED=1
COPY web/ ./
RUN npm ci && npm run build

FROM python:3.12-slim

ARG APP_VERSION=dev

WORKDIR /srv/pesha

COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock

COPY . .
COPY --from=web /web/out web/out
RUN pip install --no-cache-dir --no-deps .

ENV EMBED_BACKEND=api \
    APP_VERSION=${APP_VERSION} \
    PYTHONUNBUFFERED=1

RUN useradd --system --no-create-home pesha
USER pesha

EXPOSE 7860

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/api/health' % os.environ.get('PORT', '7860'), timeout=4)"

CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}
