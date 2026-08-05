#!/usr/bin/env bash
# One-command backend deploy for EC2. Pulls latest code and brings the stack up.
# The `init` service auto-retrains ONLY if the model is missing or its training inputs
# changed (signature check), and never wipes the DB — real seller listings persist.
#
#   ./deploy.sh            # normal deploy (retrain iff needed)
#   ./deploy.sh --reset    # destructive: wipe DB + model, rebuild from scratch
set -euo pipefail
cd "$(dirname "$0")"

echo "==> pulling latest code"
git pull --ff-only

if [[ "${1:-}" == "--reset" ]]; then
  echo "==> DESTRUCTIVE reset: wiping DB volume + rebuilding"
  docker compose down
  docker compose run --rm init python scripts/bootstrap.py --reset
fi

echo "==> building + starting (db, init, api, workers)"
docker compose up -d --build

echo "==> waiting for API health"
for i in $(seq 1 30); do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then echo "API healthy"; break; fi
  sleep 2
done

echo "==> validating fix ranking against the freshly trained model"
docker compose exec -T api python scripts/validate_fixes.py || \
  echo "(validation skipped/failed — check 'docker compose logs init')"

echo "==> done. Recent init logs:"
docker compose logs --tail=25 init
