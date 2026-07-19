"""
The recompute worker — a separate process that drains the job queue.

Run one or many:  python -m app.worker

This is the whole point of the restructure: every heavy step (neighbour kNN,
LightGBM predict, SHAP, counterfactual re-predict) happens here, off the seller's
request. Sellers save instantly; the worker computes and NOTIFYs the result. Many
workers can run at once — jobs are claimed with FOR UPDATE SKIP LOCKED.
"""
import time
import signal
from .config import settings
from .db import pool, jobs
from .ml import scorer, conformal
from .orchestrator import analyze_sku

_running = True


def _stop(*_):
    global _running
    _running = False


def run() -> None:
    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)
    info = pool.verify()             # descriptive check: extension present + reachable
    pool.init_db()                   # idempotent — safe if the API already created it
    scorer.load()
    conformal.load()
    print(f"[worker] ready — pgvector={info['pgvector']} — draining recompute_queue "
          f"(Ctrl-C to stop)")
    while _running:
        try:
            claimed = jobs.claim(settings.worker_batch)
        except Exception as e:  # noqa: BLE001 — survive a transient DB blip instead of exiting
            print(f"[worker] queue read failed ({e!r}); retrying in 2s")
            time.sleep(2.0)
            continue
        if not claimed:
            time.sleep(settings.worker_poll_seconds)
            continue
        for job in claimed:
            try:
                res = analyze_sku(job["sku_id"], lang=job.get("lang", "en"))
                jobs.complete(job["id"])
                print(f"[worker] {job['sku_id']} risk={res['risk']} action={res['action']}")
            except Exception as e:  # noqa: BLE001
                jobs.fail(job["id"], repr(e))
                print(f"[worker] FAILED {job['sku_id']}: {e!r}")
    pool.close_pool()
    print("[worker] stopped cleanly")


if __name__ == "__main__":
    run()
