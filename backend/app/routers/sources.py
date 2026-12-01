"""Reference Library & Knowledge Memory routes (upload, Whisper transcription, chunking)."""

import json
from pathlib import Path
import uuid
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from ..config import LLMSettings, UPLOADS_DIR
from ..database import get_conn, utc_now
from ..services.ingestion import process_uploaded_file, process_youtube_url
from ..services.knowledge_memory import chunk_text
from .personas import refresh_persona_style

router = APIRouter(prefix="/api/sources", tags=["sources"])


class TextSourceCreate(BaseModel):
    persona_id: int = 1
    title: str
    content: str
    source_type: str = "script"


class YoutubeSourceCreate(BaseModel):
    persona_id: int = 1
    url: str


def get_llm_settings() -> LLMSettings:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM app_settings WHERE key = 'llm_settings'").fetchone()
    if not row:
        return LLMSettings()
    return LLMSettings(**json.loads(row["value"]))


def _index_source_text(persona_id: int, filename: str, source_type: str, text: str) -> dict:
    chunks = chunk_text(text)
    word_count = len(text.split())
    now = utc_now()

    with get_conn() as conn:
        persona = conn.execute("SELECT id FROM personas WHERE id = ?", (persona_id,)).fetchone()
        if not persona:
            raise HTTPException(status_code=404, detail="Persona not found")

        cur = conn.execute(
            """
            INSERT INTO sources (persona_id, filename, source_type, status, raw_text, word_count, chunk_count, created_at)
            VALUES (?, ?, ?, 'indexed', ?, ?, ?, ?)
            """,
            (persona_id, filename, source_type, text, word_count, len(chunks), now),
        )
        source_id = cur.lastrowid

        for idx, chunk in enumerate(chunks):
            conn.execute(
                """
                INSERT INTO chunks (source_id, persona_id, chunk_index, content)
                VALUES (?, ?, ?, ?)
                """,
                (source_id, persona_id, idx, chunk),
            )

        row = conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()

    style_profile = refresh_persona_style(persona_id)
    return {
        "source": {
            "id": row["id"],
            "persona_id": row["persona_id"],
            "filename": row["filename"],
            "source_type": row["source_type"],
            "status": row["status"],
            "word_count": row["word_count"],
            "chunk_count": row["chunk_count"],
            "preview": (row["raw_text"] or "")[:280],
            "created_at": row["created_at"],
        },
        "style_profile": style_profile,
    }


@router.get("")
def list_sources(persona_id: int = 1):
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, persona_id, filename, source_type, status, word_count, chunk_count, raw_text, created_at
            FROM sources
            WHERE persona_id = ?
            ORDER BY id DESC
            """,
            (persona_id,),
        ).fetchall()
    return [
        {
            "id": r["id"],
            "persona_id": r["persona_id"],
            "filename": r["filename"],
            "source_type": r["source_type"],
            "status": r["status"],
            "word_count": r["word_count"],
            "chunk_count": r["chunk_count"],
            "preview": (r["raw_text"] or "")[:280],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@router.post("/upload")
async def upload_source(
    file: UploadFile = File(...),
    persona_id: int = Form(1),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    safe_name = f"{uuid.uuid4().hex[:8]}_{Path(file.filename).name}"
    dest = UPLOADS_DIR / safe_name
    content_bytes = await file.read()
    dest.write_bytes(content_bytes)

    llm_settings = get_llm_settings()
    try:
        source_type, extracted_text = await run_in_threadpool(
            process_uploaded_file, dest, file.filename, llm_settings
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        if dest.exists():
            dest.unlink(missing_ok=True)

    return _index_source_text(persona_id, file.filename, source_type, extracted_text)


@router.post("/text")
def add_text_source(payload: TextSourceCreate):
    if not payload.title.strip() or not payload.content.strip():
        raise HTTPException(status_code=400, detail="Title and content are required")
    return _index_source_text(
        payload.persona_id,
        payload.title.strip(),
        payload.source_type,
        payload.content.strip(),
    )


@router.post("/youtube")
async def add_youtube_source(payload: YoutubeSourceCreate):
    url = payload.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="YouTube URL is required")
    llm_settings = get_llm_settings()
    try:
        title, transcript = await run_in_threadpool(process_youtube_url, url, llm_settings)
    except Exception as exc:
        print(f"YouTube import error for {url}: {exc}", flush=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _index_source_text(payload.persona_id, title, "video", transcript)


@router.delete("/{source_id}")
def delete_source(source_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT persona_id FROM sources WHERE id = ?", (source_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Source not found")
        persona_id = row["persona_id"]
        conn.execute("DELETE FROM sources WHERE id = ?", (source_id,))

    style_profile = refresh_persona_style(persona_id)
    return {"deleted": True, "style_profile": style_profile}
