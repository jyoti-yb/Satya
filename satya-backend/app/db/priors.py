"""
Category priors repository (Beta-Binomial persistence). The math is pure and lives
in ml/priors_math.py; this file only reads/writes the posterior in Postgres.
"""
from .pool import conn
from ..config import CATEGORIES, PRIOR_ALPHA, PRIOR_BETA, BASE_RATE
from ..ml import priors_math


def seed() -> None:
    base = PRIOR_ALPHA / (PRIOR_ALPHA + PRIOR_BETA)
    with conn() as c:
        for cat in CATEGORIES:
            c.execute(
                "INSERT INTO category_priors(category, version, alpha, beta, outcome_count, baseline) "
                "VALUES (%s,1,%s,%s,0,%s) ON CONFLICT (category) DO NOTHING",
                (cat, PRIOR_ALPHA, PRIOR_BETA, base),
            )


def get(category: str) -> dict:
    with conn() as c:
        row = c.execute("SELECT * FROM category_priors WHERE category=%s",
                        (str(category).lower(),)).fetchone()
    if not row:
        return {"baseline": BASE_RATE, "outcome_count": 0, "version": 1,
                "alpha": PRIOR_ALPHA, "beta": PRIOR_BETA}
    return dict(row)


def update(category: str, returned: bool) -> dict:
    """Fold one outcome into the posterior and bump the version (the learning loop)."""
    cat = str(category).lower()
    cur = get(cat)
    nxt = priors_math.fold(cur["alpha"], cur["beta"], cur["outcome_count"], returned)
    with conn() as c:
        c.execute(
            "INSERT INTO category_priors(category, version, alpha, beta, outcome_count, baseline, updated_at) "
            "VALUES (%s,%s,%s,%s,%s,%s, now()) "
            "ON CONFLICT (category) DO UPDATE SET "
            "  version=category_priors.version+1, alpha=EXCLUDED.alpha, beta=EXCLUDED.beta, "
            "  outcome_count=EXCLUDED.outcome_count, baseline=EXCLUDED.baseline, updated_at=now()",
            (cat, cur["version"] + 1, nxt["alpha"], nxt["beta"], nxt["outcome_count"], nxt["baseline"]),
        )
    nxt["version"] = cur["version"] + 1
    return nxt


def all_priors() -> list[dict]:
    with conn() as c:
        return c.execute("SELECT * FROM category_priors ORDER BY category").fetchall()
