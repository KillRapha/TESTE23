#!/usr/bin/env sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)

if [ ! -f "$ROOT/backend/.env" ]; then
  cp "$ROOT/backend/.env.example" "$ROOT/backend/.env"
fi
if [ ! -f "$ROOT/frontend/.env.local" ]; then
  cp "$ROOT/frontend/.env.local.example" "$ROOT/frontend/.env.local"
fi

python -m venv "$ROOT/backend/.venv"
"$ROOT/backend/.venv/bin/python" -m pip install --upgrade pip
"$ROOT/backend/.venv/bin/python" -m pip install -r "$ROOT/backend/requirements-dev.txt"
(cd "$ROOT/frontend" && npm install)

printf '\nConfiguração concluída.\n'
printf 'Backend:  ./scripts/dev-backend.sh\n'
printf 'Frontend: ./scripts/dev-frontend.sh\n'
