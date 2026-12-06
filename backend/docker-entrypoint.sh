#!/bin/sh
# Starts the API: downloads missing local models into the cached volume, then serves.
set -e
python -m app.cli download-models
exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --workers "${PROPBOT_WORKERS:-1}" --no-access-log
