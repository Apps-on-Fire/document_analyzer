.PHONY: up down build infra ingest test test-shared test-worker test-api \
       test-health test-smoke test-runtime test-live lint clean

# ── Docker lifecycle ─────────────────────────────────────────────────
up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

infra:
	docker compose up -d elasticsearch postgres redis minio

ingest:
	docker compose run --rm worker python -m src.worker ingest

# ── Unit tests (no infrastructure needed) ────────────────────────────
test: test-shared test-worker test-api
	@echo "All unit tests passed."

test-shared:
	python -m pytest tests/unit/shared/ --cov=packages/shared_py/nextlex_shared --cov-branch --cov-report=term-missing -q

test-worker:
	python -m pytest tests/unit/worker/ --cov=apps/worker/src --cov-branch --cov-report=term-missing -q

test-api:
	python -m pytest tests/unit/api/ --cov=apps/api/src --cov-branch --cov-report=term-missing -q

# ── Integration / health checks (infra must be running) ──────────────
test-health:
	python -m pytest tests/integration/test_health_checks.py -v

# ── Smoke tests (infra + API must be running, docs ingested) ─────────
test-smoke:
	python -m pytest tests/smoke/ -v -s

# ── Runtime verification (live system, periodic quality checks) ──────
test-runtime:
	python -m pytest tests/runtime/ -v

# ── All live tests (health + smoke + runtime) ────────────────────────
test-live: test-health test-smoke test-runtime
	@echo "All live system tests passed."

lint:
	ruff check packages/ apps/

clean:
	docker compose down -v
