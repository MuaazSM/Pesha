# Host-neutral image. Task 5.3 adds the Node stage that builds web/out.
FROM python:3.12-slim

ARG APP_VERSION=dev

WORKDIR /srv/pesha

COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock

COPY . .
RUN pip install --no-cache-dir --no-deps .

ENV EMBED_BACKEND=api \
    APP_VERSION=${APP_VERSION} \
    PYTHONUNBUFFERED=1

RUN useradd --system --no-create-home pesha
USER pesha

EXPOSE 7860

CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}
