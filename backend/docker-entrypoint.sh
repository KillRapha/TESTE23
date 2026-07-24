#!/bin/sh
set -eu

if [ "${RUN_MIGRATIONS:-false}" = "true" ]; then
  alembic upgrade head
fi

if [ "${RUN_SEED:-false}" = "true" ]; then
  python -m app.scripts.seed_layouts
fi

exec "$@"
