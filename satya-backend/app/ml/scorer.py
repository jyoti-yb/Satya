"""
LightGBM risk scorer + SHAP attribution, with hot reload. predict() is cheap and
runs in the worker; attribute() (SHAP) is heavier and is ONLY called in the worker,
never on the seller read path.
"""
from pathlib import Path
import numpy as np
import lightgbm as lgb
import shap
from ..config import settings, FEATURE_NAMES

_booster = None
_explainer = None


def load() -> bool:
    global _booster, _explainer
    path = Path(settings.model_path)
    if not path.exists():
        return False
    _booster = lgb.Booster(model_file=str(path))
    _explainer = shap.TreeExplainer(_booster)
    return True


def is_ready() -> bool:
    return _booster is not None


def predict(vec) -> float:
    if _booster is None and not load():
        raise RuntimeError("model not trained — run scripts/train_model.py")
    x = np.asarray(vec, dtype=np.float64).reshape(1, -1)
    return float(_booster.predict(x)[0])


def attribute(vec) -> dict:
    """Signed SHAP contribution per feature (positive = pushes risk up)."""
    if _explainer is None and not load():
        raise RuntimeError("model not trained")
    x = np.asarray(vec, dtype=np.float64).reshape(1, -1)
    sv = _explainer.shap_values(x)
    if isinstance(sv, list):
        sv = sv[1] if len(sv) > 1 else sv[0]
    sv = np.asarray(sv).reshape(-1)
    return {name: float(sv[i]) for i, name in enumerate(FEATURE_NAMES)}
