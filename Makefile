.DEFAULT_GOAL := help
PYTHON        ?= python3

.PHONY: help install lint format test up down logs psql migrate revision health backup clean

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-12s\033[0m %s\n", $$1, $$2}'

install:  ## Create a virtual environment and install the package with dev tools
	$(PYTHON) -m venv .venv
	.venv/bin/pip install --upgrade pip
	.venv/bin/pip install -e ".[dev]"

lint:  ## Run Ruff checks
	ruff check src tests

format:  ## Format the code with Ruff
	ruff format src tests

test:  ## Run the test suite
	pytest

up:  ## Start PostgreSQL in Docker
	docker compose up -d postgres

down:  ## Stop the Docker services
	docker compose down

logs:  ## Show PostgreSQL logs
	docker compose logs -f postgres

psql:  ## Open a psql shell in the PostgreSQL container
	docker compose exec postgres psql -U mizan -d mizan

migrate:  ## Apply the Alembic migrations
	python -m alembic upgrade head

revision:  ## Create a new Alembic revision: make revision m="message"
	python -m alembic revision --autogenerate -m "$(m)"

health:  ## Check that the configured database answers SELECT 1
	python -m mizan.interfaces.cli.main db-health

api:  ## Start the local Application API on the configured loopback address
	mizan-api

backup:  ## Write a logical dump of the configured database
	mkdir -p backups
	python -m mizan.interfaces.cli.main db-backup --output backups/mizan.dump

clean:  ## Remove local caches
	rm -rf .pytest_cache .ruff_cache .hypothesis htmlcov .coverage
