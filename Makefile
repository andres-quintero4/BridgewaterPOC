.DEFAULT_GOAL := help
VENV := .venv/bin

.PHONY: help setup test lint types check up down frontend-setup frontend-dev frontend-check

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-16s %s\n", $$1, $$2}'

setup: ## Create the Python 3.12 venv and install dev dependencies
	uv venv --python 3.12
	uv pip install -e ".[dev]"

test: ## Run backend tests
	$(VENV)/pytest -q

lint: ## Ruff
	$(VENV)/ruff check .

types: ## mypy (strict)
	$(VENV)/mypy app

check: lint types test ## Same gates as CI (backend)

up: ## Start redis, api and worker with Docker Compose
	docker compose up --build

down: ## Stop the Compose stack
	docker compose down

frontend-setup: ## Install frontend dependencies
	cd frontend && npm ci

frontend-dev: ## Vite dev server on :5173 (needs the API on :8000)
	cd frontend && npm run dev

frontend-check: ## Frontend tests and production build
	cd frontend && npm test && npm run build
