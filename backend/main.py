from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers.agent import router as agent_router
from .routers.docs import router as docs_router
from .routers.findings_router import router as findings_router
from .routers.prices import router as prices_router

app = FastAPI(title="Market Anomaly Detection API")

origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(prices_router)
app.include_router(findings_router)
app.include_router(agent_router)
app.include_router(docs_router)


@app.get("/health")
async def health():
    return {"ok": True}
