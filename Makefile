.PHONY: install dev test lint format typecheck migrate migration docker-up docker-down health clean

PYTHON ?= python

install:
	pip install -e ".[dev]"

dev:
	uvicorn railpilot.main:app --reload --host 0.0.0.0 --port 8000

test:
	pytest -v

lint:
	ruff check .

format:
	ruff format .

typecheck:
	mypy src

migrate:
	alembic upgrade head

migration:
	@read -p "Enter migration message: " msg; \
	alembic revision --autogenerate -m "$$msg"

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

health:
	curl -s http://localhost:8000/health | python -m json.tool || echo "Service not reachable"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
