"""Create schema + seed category priors. Idempotent. Use --reset to wipe."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.db import pool, priors

if __name__ == "__main__":
    reset = "--reset" in sys.argv
    pool.init_db(reset=reset)
    priors.seed()
    print(f"[init_db] schema ready (reset={reset}) + priors seeded")
