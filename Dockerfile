# Matches the default `context: .` / `dockerfile: Dockerfile` inputs of
# build-push.yml. Multi-stage isn't needed for a pure-Python app, but the
# base image and layer ordering follow the same best practices you'd use
# for a real service:
#   - pin the base image tag (not `python:3.12` which drifts)
#   - copy requirements.txt and install deps BEFORE copying the rest of the
#     source, so a source-only change doesn't invalidate the pip install layer
#   - run as a non-root user
#   - EXPOSE documents intent; the actual publish/bind decision is made by
#     deploy.sh (-p 127.0.0.1:<host_port>:<container_port>), never here

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .
COPY templates templates
COPY static static

RUN useradd --system --create-home appuser
RUN mkdir -p /data && chown -R appuser:appuser /data

USER appuser

EXPOSE 8080
ENV PORT=8080
ENV DATABASE_PATH=/data/taskboard.db

CMD ["sh", "-c", "gunicorn -w 2 -b 0.0.0.0:${PORT} app:app"]
