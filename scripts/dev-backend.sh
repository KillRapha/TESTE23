#!/usr/bin/env sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT/backend"
exec .venv/bin/python -m uvicorn app.main:app --reload --port 8000
