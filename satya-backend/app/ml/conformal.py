"""
Split-conformal confidence — a real, distribution-free reliability number for the
score, NOT the score itself. Nonconformity is normalised by the score's own binary
entropy, so an uncertain mid-range prediction is penalised more than a confident
extreme one. Calibrate on a held-out split at train time; report per-prediction
confidence at inference.
"""
import json
from pathlib import Path
import numpy as np
from ..config import settings, CONFORMAL_ALPHA, CONF_HIGH, CONF_MEDIUM

_q = None


def _entropy_bits(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def sigma(p):
    p = np.asarray(p, dtype=np.float64)
    return 0.2 + _entropy_bits(p)


def calibrate(y_true, p_pred, alpha: float = CONFORMAL_ALPHA) -> float:
    y = np.asarray(y_true, dtype=np.float64)
    p = np.asarray(p_pred, dtype=np.float64)
    nc = np.abs(y - p) / sigma(p)
    q = float(np.quantile(nc, 1 - alpha))
    path = Path(settings.calib_path); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"q": q, "alpha": alpha}))
    global _q
    _q = q
    return q


def load() -> None:
    global _q
    p = Path(settings.calib_path)
    if p.exists():
        _q = json.loads(p.read_text())["q"]


def confidence(p) -> float:
    if _q is None:
        load()
    q = _q if _q is not None else 1.0
    return float(1.0 - np.clip(q * sigma(float(p)), 0.0, 1.0))


def tier(conf: float) -> str:
    if conf >= CONF_HIGH:
        return "HIGH"
    return "MEDIUM" if conf >= CONF_MEDIUM else "LOW"
