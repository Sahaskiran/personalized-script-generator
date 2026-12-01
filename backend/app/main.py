"""FastAPI application entry point for PersonaScript AI."""

import json
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import DEFAULT_MODELS, LLMSettings
from .database import get_conn, init_db
from .routers import personas, scripts, sources


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="PersonaScript AI",
    description="Personalized AI Agent for Reference-Grounded Script Generation Using Creator-Specific Writing Styles",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(personas.router)
app.include_router(sources.router)
app.include_router(scripts.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "PersonaScript AI"}


@app.get("/api/settings")
def get_settings():
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = 'llm_settings'").fetchone()
    cfg = LLMSettings(**json.loads(row["value"])) if row else LLMSettings()
    return {
        "provider": cfg.provider,
        "model": cfg.model or DEFAULT_MODELS.get(cfg.provider, ""),
        "ollama_url": cfg.ollama_url,
        "has_api_key": bool(cfg.api_key),
    }


@app.put("/api/settings")
def update_settings(payload: LLMSettings):
    with get_conn() as conn:
        existing = conn.execute("SELECT value FROM app_settings WHERE key = 'llm_settings'").fetchone()
        prev = LLMSettings(**json.loads(existing["value"])) if existing else LLMSettings()

        # Keep existing API key if user leaves it blank while updating model/provider
        api_key = payload.api_key.strip() if payload.api_key else prev.api_key
        if payload.provider == "demo":
            api_key = payload.api_key.strip()

        merged = LLMSettings(
            provider=payload.provider,
            api_key=api_key,
            model=payload.model.strip() or DEFAULT_MODELS.get(payload.provider, ""),
            ollama_url=payload.ollama_url.strip() or "http://localhost:11434",
        )
        conn.execute(
            """
            INSERT INTO app_settings (key, value) VALUES ('llm_settings', ?)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
            """,
            (merged.model_dump_json(),),
        )
    return {
        "provider": merged.provider,
        "model": merged.model,
        "ollama_url": merged.ollama_url,
        "has_api_key": bool(merged.api_key),
    }
