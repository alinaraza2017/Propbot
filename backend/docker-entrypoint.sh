#!/bin/sh
# Starts the API: downloads missing local models into the cached volume, then serves.
set -e
rm -f /tmp/propbot-health-failures
python -m app.cli download-models
# nginx overwrites X-Forwarded-For with the real client address; the API port is reachable only from the
# compose network, so the header is trusted and the per-IP sign-in limit (SEC-8) counts each client address, not nginx.
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --workers "${PROPBOT_WORKERS:-1}" \
    --proxy-headers --forwarded-allow-ips "${PROPBOT_FORWARDED_ALLOW_IPS:-*}" --no-access-log
