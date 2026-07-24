.PHONY: setup-backend setup-frontend test lint dev-backend dev-frontend docker-up docker-down

setup-backend:
	cd backend && python -m venv .venv && .venv/bin/python -m pip install --upgrade pip && .venv/bin/python -m pip install -r requirements-dev.txt

setup-frontend:
	cd frontend && npm install

test:
	cd backend && .venv/bin/python -m pytest

lint:
	cd backend && .venv/bin/python -m ruff check .
	cd frontend && npm run lint && npm run type-check

dev-backend:
	cd backend && .venv/bin/python -m uvicorn app.main:app --reload --port 8000

dev-frontend:
	cd frontend && npm run dev

docker-up:
	docker compose up --build

docker-down:
	docker compose down
