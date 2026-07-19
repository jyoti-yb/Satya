#!/usr/bin/env bash
# Local one-command run (needs a reachable Postgres + pgvector).
# Usage:  ./quickstart.sh              (uses SATYA_DATABASE_URL or the localhost default)
#         SATYA_DEV_NO_AUTH=true ./quickstart.sh   (skip bearer for curl/demo)
set -euo pipefail
cd "$(dirname "$0")"

export SATYA_DATABASE_URL="${SATYA_DATABASE_URL:-postgresql://satya:satya@localhost:5432/satya}"
echo "▸ using SATYA_DATABASE_URL=$SATYA_DATABASE_URL"

echo "▸ installing dependencies ..."
python3 -m pip install -q -r requirements.txt

echo "▸ setup (schema + data + model, idempotent) ..."
python3 scripts/bootstrap.py

echo "▸ starting API + worker (Ctrl-C stops both) ..."
trap 'kill 0' INT TERM
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
python3 -m app.worker &
echo "▸ API:  http://localhost:8000     docs: http://localhost:8000/docs"
wait
