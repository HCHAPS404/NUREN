.PHONY: help up down logs migrate seed test test-backend test-frontend dev-back dev-front gen-api clean install

help:
	@echo "NUREN platform — make targets"
	@echo ""
	@echo "  make install      Install backend (pip) and frontend (pnpm) deps"
	@echo "  make up           Start all infra services (postgres, redis, minio, lobstertrap, backend)"
	@echo "  make down         Stop all services"
	@echo "  make logs         Tail logs from all services"
	@echo "  make migrate      Run Alembic migrations"
	@echo "  make seed         Seed placeholder ML models + sample data"
	@echo "  make test         Run all tests (backend + frontend)"
	@echo "  make test-backend Run backend pytest"
	@echo "  make dev-back     Run backend with hot reload"
	@echo "  make dev-front    Run all frontend apps in parallel"
	@echo "  make gen-api      Regenerate TS API client from backend OpenAPI"
	@echo "  make clean        Remove build artifacts and caches"

install:
	cd backend && python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
	pnpm install

up:
	docker compose -f infrastructure/docker-compose.yml --env-file .env up -d
	@echo ""
	@echo "Services starting:"
	@echo "  Backend API:      http://localhost:8000/api/docs"
	@echo "  Lobster Trap:     http://localhost:8080"
	@echo "  MinIO console:    http://localhost:9001"
	@echo "  Adminer (DB):     http://localhost:8090"

down:
	docker compose -f infrastructure/docker-compose.yml down

logs:
	docker compose -f infrastructure/docker-compose.yml logs -f --tail=100

migrate:
	docker compose -f infrastructure/docker-compose.yml exec backend alembic upgrade head

seed:
	docker compose -f infrastructure/docker-compose.yml exec backend python -m scripts.seed_models
	docker compose -f infrastructure/docker-compose.yml exec backend python -m scripts.seed_users

test: test-backend test-frontend

test-backend:
	cd backend && . .venv/bin/activate && pytest -v

test-frontend:
	pnpm test

dev-back:
	cd backend && . .venv/bin/activate && uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

dev-front:
	pnpm dev

gen-api:
	pnpm gen:api

clean:
	find . -type d -name "__pycache__" -prune -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -prune -exec rm -rf {} +
	find . -type d -name ".turbo" -prune -exec rm -rf {} +
	find . -type d -name "node_modules" -prune -exec rm -rf {} +
	rm -rf backend/.venv backend/dist frontend/apps/*/dist frontend/packages/*/dist
