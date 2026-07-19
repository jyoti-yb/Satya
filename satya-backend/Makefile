# Satya backend — convenience targets. `make help` lists them.
# Local targets assume a reachable Postgres+pgvector at SATYA_DATABASE_URL
# (defaults to postgresql://satya:satya@localhost:5432/satya). No local Postgres?
# Use the docker targets instead — they bring their own DB.

.DEFAULT_GOAL := help
PY ?= python3

help:  ## show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
	  awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install:  ## install python dependencies
	$(PY) -m pip install -r requirements.txt

setup:  ## ensure schema + seed data + train model (idempotent)
	$(PY) scripts/bootstrap.py

reset:  ## wipe DB, regenerate data, retrain from scratch
	$(PY) scripts/bootstrap.py --reset

api:  ## run the API (http://localhost:8000, docs at /docs)
	uvicorn app.main:app --host 0.0.0.0 --port 8000

worker:  ## run one recompute worker
	$(PY) -m app.worker

dev:  ## run API + one worker together (Ctrl-C stops both)
	@echo "starting api + worker (logs interleaved) ..."
	@trap 'kill 0' INT TERM; uvicorn app.main:app --host 0.0.0.0 --port 8000 & $(PY) -m app.worker & wait

smoke:  ## run the end-to-end invariants check
	$(PY) scripts/e2e_smoke.py

test:  ## run the pytest suite
	$(PY) -m pytest -q

docker-up:  ## build + run the whole stack in docker (db + init + api + workers)
	docker compose up --build

docker-down:  ## stop the docker stack (keeps the data volume)
	docker compose down

docker-clean:  ## stop the docker stack and delete its data volume
	docker compose down -v

.PHONY: help install setup reset api worker dev smoke test docker-up docker-down docker-clean
