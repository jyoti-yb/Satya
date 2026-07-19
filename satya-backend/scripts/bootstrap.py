"""
One-shot, idempotent setup — safe to run any number of times.

  ensure pgvector + schema (idempotent, upgrades old columns in place)
  seed category priors
  if the catalogue is empty  -> generate synthetic listings
  if the model is missing    -> train it

Used by `make setup`, the local quickstart, and the docker `init` service so that a
fresh clone becomes a fully working demo with data + a trained model in one command.
Pass --reset to wipe and rebuild from scratch.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from app.config import settings
from app.db import pool, priors


def main(reset: bool = False) -> None:
    print("[bootstrap] ensuring pgvector + schema ...")
    pool.init_db(reset=reset)
    priors.seed()

    with pool.conn() as c:
        n = c.execute("SELECT count(*) AS n FROM listings").fetchone()["n"]
    if reset or n == 0:
        print(f"[bootstrap] catalogue empty (n={n}) — generating synthetic data ...")
        from scripts.generate_synthetic import generate
        print("[bootstrap]", generate())
    else:
        print(f"[bootstrap] catalogue already has {n} listings — skipping generation")

    model_present = Path(settings.model_path).exists() and Path(settings.calib_path).exists()
    if reset or not model_present:
        print("[bootstrap] training model + conformal calibration ...")
        from scripts.train_model import train
        train()
    else:
        print(f"[bootstrap] model already present at {settings.model_path} — skipping training")

    print("[bootstrap] done — API is ready to serve.")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)
