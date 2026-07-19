"""Pure Beta-Binomial helpers (no DB). Thin categories stay shrunk toward the weak
platform prior instead of swinging on one sale."""


def baseline(alpha: float, beta: float) -> float:
    return alpha / (alpha + beta)


def fold(alpha: float, beta: float, outcome_count: int, returned: bool) -> dict:
    """Fold one realised outcome into the posterior."""
    alpha = alpha + (1.0 if returned else 0.0)
    beta = beta + (0.0 if returned else 1.0)
    count = outcome_count + 1
    return {"alpha": alpha, "beta": beta, "outcome_count": count, "baseline": baseline(alpha, beta)}
