"""
Seed-based demo auth exposed through FastAPI's HTTPBearer security scheme, so Swagger
gets a proper global **Authorize** button and the OpenAPI spec advertises a real bearer
scheme (not a raw header param). Token == username; judges grade Satya's intelligence,
not auth plumbing — swap for real JWT/OAuth at this same seam without touching routes.

Frictionless judging: set SATYA_DEV_NO_AUTH=true to make the bearer optional; unauth'd
calls then act as a default demo seller. Off by default (auth enforced).
"""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from .config import settings

SEED_USERS = {
    "seller_fatima": {"role": "seller", "lang": "hi", "name": "Fatima"},
    "seller_priya":  {"role": "seller", "lang": "ta", "name": "Priya"},
    "seller_latha":  {"role": "seller", "lang": "te", "name": "Latha"},
    "admin_demo":    {"role": "admin",  "lang": "en", "name": "Admin"},
}
PASSWORD = "demo123"
_DEFAULT_DEMO_USER = "seller_fatima"

# auto_error stays off in dev-no-auth mode so a missing token falls through to the demo
# user instead of 401; otherwise HTTPBearer 401s automatically on a missing/blank token.
security = HTTPBearer(
    auto_error=not settings.dev_no_auth,
    description="Paste a seed username as the token: "
                "seller_fatima · seller_priya · seller_latha · admin_demo",
)


def login(username: str, password: str) -> str:
    u = SEED_USERS.get(username)
    if not u or password != PASSWORD:
        raise HTTPException(status_code=401, detail="invalid credentials")
    return username


def _resolve(credentials: HTTPAuthorizationCredentials | None) -> dict:
    if credentials is None:                      # only reachable when dev_no_auth is on
        return {"username": _DEFAULT_DEMO_USER, **SEED_USERS[_DEFAULT_DEMO_USER]}
    u = SEED_USERS.get(credentials.credentials)
    if not u:
        raise HTTPException(status_code=401, detail="not authenticated")
    return {"username": credentials.credentials, **u}


def current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    return _resolve(credentials)


def require_seller(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "seller":
        raise HTTPException(status_code=403, detail="seller role required")
    return user


def require_admin(user: dict = Depends(current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="admin role required")
    return user
