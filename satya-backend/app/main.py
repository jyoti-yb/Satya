"""
FastAPI app. Startup ensures the schema exists and loads the model + conformal
calibration into the API process (for any inline needs); the heavy analysis runs
in the separate worker process (python -m app.worker).
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .db import pool, jobs
from .ml import scorer, conformal
from .auth import login
from .schemas import LoginIn
from .routes import seller, admin, stream, support


@asynccontextmanager
async def lifespan(app: FastAPI):
    info = pool.verify()               # descriptive check: extension present + reachable
    pool.init_db()
    scorer.load()
    conformal.load()
    print(f"[satya] up · pgvector={info['pgvector']} · embed={settings.embed_backend} · "
          f"queue_depth={jobs.depth()}")
    yield
    pool.close_pool()


app = FastAPI(title="Satya", version="2.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)
app.include_router(seller.router)
app.include_router(stream.router)
app.include_router(admin.router)
app.include_router(support.router)


@app.post("/auth/login")
def auth_login(body: LoginIn):
    """Returns the OAuth2-standard bearer shape (access_token/token_type) plus a
    `token` alias for older clients. The token is the seed username."""
    token = login(body.username, body.password)
    return {"access_token": token, "token_type": "bearer", "token": token}


@app.get("/health")
def health():
    return {"status": "ok", "model_ready": scorer.is_ready(), "queue_depth": jobs.depth()}
