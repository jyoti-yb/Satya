"""
One-shot, idempotent setup — safe to run on every deploy.

  ensure pgvector + schema (idempotent, upgrades old columns in place)
  seed category priors
  retrain the model ONLY when it's missing or its training inputs changed
  (detected via generate_synthetic.training_signature), otherwise skip — fast startup

Signature-driven retrain: the model's behaviour is fully determined by the synthetic
label weights + cohort effects + feature layout (see generate_synthetic.training_
signature). We persist that signature next to the model artifact. On boot:

  * signature matches  -> model is up to date, skip generation + training (no-op)
  * signature changed  -> a code change (e.g. rebalanced lever weights) needs a new
                          model: refresh the synthetic training set IN PLACE and retrain,
                          WITHOUT dropping real seller listings (seller_id <> 'synthetic')
  * model missing      -> first run: generate + train
  * --reset            -> wipe everything and rebuild from scratch (destructive)

This replaces the old "always --reset" deploy step, which wiped the entire DB (including
real seller data) on every single deploy and retrained even when nothing had changed.

Used by `make setup`, the local quickstart, and the docker `init` service so a deploy
becomes: pull code -> `docker compose up -d --build` -> retrain happens iff needed.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pathlib import Path
from app.config import settings
from app.db import pool, priors


def _sig_path() -> Path:
    return Path(settings.model_path).parent / "train_signature.txt"


def main(reset: bool = False) -> None:
    print("[bootstrap] ensuring pgvector + schema ...")
    pool.init_db(reset=reset)
    priors.seed()

    from scripts.generate_synthetic import generate, training_signature
    sig = training_signature()
    sig_path = _sig_path()
    stored = sig_path.read_text().strip() if sig_path.exists() else None
    model_present = Path(settings.model_path).exists() and Path(settings.calib_path).exists()
    inputs_changed = stored != sig

    with pool.conn() as c:
        n_syn = c.execute(
            "SELECT count(*) AS n FROM listings WHERE seller_id = 'synthetic'"
        ).fetchone()["n"]

    # generate synthetic data when: full reset, none present, or the training inputs
    # changed and we already have a model (i.e. an in-place refresh for a new signature).
    need_generate = reset or n_syn == 0 or (inputs_changed and model_present)
    need_train = reset or not model_present or inputs_changed

    if need_generate:
        if not reset and n_syn > 0:
            # signature changed: rebuild ONLY the synthetic rows so the new weights take
            # effect (generate() uses ON CONFLICT DO NOTHING on fixed SYN* SKUs, so the
            # stale rows must be removed first). Real seller listings are untouched.
            print("[bootstrap] training inputs changed — refreshing synthetic set "
                  "(real seller listings preserved) ...")
            with pool.conn() as c:
                c.execute("DELETE FROM listings WHERE seller_id = 'synthetic'")
        else:
            print(f"[bootstrap] generating synthetic data (existing synthetic rows = {n_syn}) ...")
        print("[bootstrap]", generate())

    if need_train:
        why = "reset" if reset else ("model missing" if not model_present else "training inputs changed")
        print(f"[bootstrap] training model + conformal calibration ({why}) ...")
        from scripts.train_model import train
        train()
        sig_path.parent.mkdir(parents=True, exist_ok=True)
        sig_path.write_text(sig)
        print(f"[bootstrap] model retrained; training signature = {sig}")
    else:
        print(f"[bootstrap] model already up to date (signature {sig}) — skipping training")

    print("[bootstrap] done — API is ready to serve.")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv)