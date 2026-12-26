#!/bin/bash
set -e

# Load .env for bare-metal installs (Docker injects env vars directly)
if [ -f .env ]; then
    set -a; source .env; set +a
fi

PORT=${PORT:-5000}
# SQLite requires single-writer; default to 1 worker unless explicitly overridden
WORKERS=${WORKERS:-1}

SSL_ARGS=""
if [ "$SSL_MODE" = "self-signed" ] || [ "$SSL_MODE" = "manual" ]; then
    if [ -n "$SSL_CERT_PATH" ] && [ -n "$SSL_KEY_PATH" ]; then
        SSL_ARGS="--certfile=$SSL_CERT_PATH --keyfile=$SSL_KEY_PATH"
    fi
fi

exec gunicorn \
    --workers "$WORKERS" \
    --bind "0.0.0.0:$PORT" \
    --timeout 60 \
    --access-logfile - \
    --error-logfile - \
    --pid /tmp/gunicorn.pid \
    $SSL_ARGS \
    "app:create_app()"
