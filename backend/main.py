from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.admin_router import router as admin_router
from .routers.agent import router as agent_router
from .routers.docs import router as docs_router
from .routers.findings_router import router as findings_router
from .routers.prices import router as prices_router
from .routers.support_router import router as support_router
from .support_session import SupportUserMiddleware
from .support_store import init_support_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_support_db()
    yield


app = FastAPI(title="Market Anomaly Detection API", lifespan=lifespan)

_default_origins = "http://localhost:5173,http://127.0.0.1:5173"
origins = [o.strip() for o in os.getenv("CORS_ORIGINS", _default_origins).split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(SupportUserMiddleware)

app.include_router(prices_router)
app.include_router(findings_router)
app.include_router(agent_router)
app.include_router(docs_router)
app.include_router(admin_router)
app.include_router(support_router)


@app.get("/health")
async def health():
    return {"ok": True}
