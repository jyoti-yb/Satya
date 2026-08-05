"""Risk score + diagnosis repository. The worker writes; the cheap read path reads."""
from psycopg.types.json import Jsonb
from .pool import conn


def write_result(sku_id: str, result: dict, shap: dict, severity: str) -> None:
    """Persist the worker's analysis: the seller-facing score row + an audit diagnosis.
    Writing sku_risk_scores fires the NOTIFY trigger that pushes the SSE update."""
    with conn() as c:
        c.execute(
            "INSERT INTO sku_risk_scores(sku_id, score, confidence, confidence_tier, action, "
            "  recommended_fix, recommended_fixes, clarification, findings, explanation, "
            "  stale_flag, version, computed_at) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,0,1, now()) "
            "ON CONFLICT (sku_id) DO UPDATE SET "
            "  score=EXCLUDED.score, confidence=EXCLUDED.confidence, "
            "  confidence_tier=EXCLUDED.confidence_tier, action=EXCLUDED.action, "
            "  recommended_fix=EXCLUDED.recommended_fix, "
            "  recommended_fixes=EXCLUDED.recommended_fixes, "
            "  clarification=EXCLUDED.clarification, "
            "  findings=EXCLUDED.findings, explanation=EXCLUDED.explanation, "
            "  stale_flag=0, version=sku_risk_scores.version+1, computed_at=now()",
            (sku_id, result["risk"], result["confidence"], result["confidence_tier"],
             result["action"], Jsonb(result["recommended_fix"]),
             Jsonb(result.get("recommended_fixes", [])), Jsonb(result["clarification"]),
             Jsonb(result.get("findings", [])), Jsonb(result.get("explanation"))),
        )
        c.execute(
            "INSERT INTO listing_diagnoses(sku_id, finding, severity, confidence, attribute_flags) "
            "VALUES (%s,%s,%s,%s,%s)",
            (sku_id, result["action"], severity, result["confidence"], Jsonb(shap)),
        )


def get_score(sku_id: str) -> dict | None:
    with conn() as c:
        return c.execute("SELECT * FROM sku_risk_scores WHERE sku_id=%s", (sku_id,)).fetchone()


def latest_diagnosis(sku_id: str) -> dict | None:
    with conn() as c:
        return c.execute(
            "SELECT * FROM listing_diagnoses WHERE sku_id=%s ORDER BY id DESC LIMIT 1", (sku_id,)
        ).fetchone()


def recent_events(limit: int = 25) -> list[dict]:
    with conn() as c:
        return c.execute(
            "SELECT sku_id, finding, severity, confidence, created_at "
            "FROM listing_diagnoses ORDER BY id DESC LIMIT %s", (limit,)
        ).fetchall()