#!/bin/sh
set -e

alembic upgrade head

if [ "$SEED_SAMPLE_DATA" = "true" ]; then
    python -m scripts.seed_sample_data
fi

# The control socket is not used, and the non-root user has no home directory to put it in
exec gunicorn --bind 0.0.0.0:8080 --no-control-socket src.main:app
