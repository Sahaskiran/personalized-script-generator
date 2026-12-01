"""Script Studio routes: RAG + Style Memory generation, history, and editing."""

import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..database import get_conn, utc_now
from ..services.generator import generate_script, refine_script_content
from ..services.knowledge_memory import compute_result_similarity, retrieve_relevant_chunks
from .sources import get_llm_settings

router = APIRouter(prefix="/api/scripts", tags=["scripts"])


class GenerateScriptRequest(BaseModel):
    persona_id: int = 1
    prompt: str
    format: str = "YouTube Video"
    length: str = "Medium"
    source_ids: list[int] | None = None


class UpdateScriptRequest(BaseModel):
    title: str | None = None
    content: str


class RefineScriptRequest(BaseModel):
    action: str = "punchier_hook"


def _serialize_script(row) -> dict:
    return {
        "id": row["id"],
        "persona_id": row["persona_id"],
        "title": row["title"],
        "prompt": row["prompt"],
        "format": row["format"],
        "length": row["length"],
        "content": row["content"],
        "citations": json.loads(row["citations_json"] or "[]"),
        "style_notes": json.loads(row["style_notes_json"] or "{}"),
        "created_at": row["created_at"],
    }


@router.get("")
def list_scripts(persona_id: int = 1):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM scripts WHERE persona_id = ? ORDER BY id DESC",
            (persona_id,),
        ).fetchall()
    return [_serialize_script(r) for r in rows]


@router.post("/generate")
async def generate_new_script(payload: GenerateScriptRequest):
    topic = payload.prompt.strip()
    if not topic:
        raise HTTPException(status_code=400, detail="Please enter a topic or prompt")

    with get_conn() as conn:
        persona = conn.execute("SELECT * FROM personas WHERE id = ?", (payload.persona_id,)).fetchone()
        if not persona:
            raise HTTPException(status_code=404, detail="Persona not found")

    style_profile = json.loads(persona["style_profile_json"] or "{}")
    custom_rules = json.loads(persona["custom_rules_json"] or "[]")
    chunks = retrieve_relevant_chunks(
        payload.persona_id,
        topic,
        top_k=5,
        source_ids=payload.source_ids,
    )
    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="Please upload and select at least one reference material before generating a script.",
        )
    llm_settings = get_llm_settings()

    try:
        title, content = await generate_script(
            topic=topic,
            script_format=payload.format,
            length=payload.length,
            style_profile=style_profile,
            custom_rules=custom_rules,
            chunks=chunks,
            llm_settings=llm_settings,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation error: {exc}") from exc

    similarity = compute_result_similarity(content, chunks, style_profile)
    per_ref_map = {item["filename"]: item for item in similarity["per_reference"]}

    citations = [
        {
            "filename": c["filename"],
            "source_type": c["source_type"],
            "score": c["score"],
            "result_similarity_pct": per_ref_map.get(c["filename"], {}).get("similarity_pct", 0.0),
            "matched_terms": per_ref_map.get(c["filename"], {}).get("matched_terms", []),
            "matched_excerpt": per_ref_map.get(c["filename"], {}).get("matched_excerpt", c["content"][:220]),
            "excerpt": c["content"][:240],
        }
        for c in chunks
    ]
    style_notes = {
        "tone": style_profile.get("inferred_tone", "Conversational"),
        "pacing": style_profile.get("sentence_pacing", "Balanced"),
        "provider": llm_settings.provider,
        "similarity": similarity,
    }

    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO scripts (persona_id, title, prompt, format, length, content, citations_json, style_notes_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.persona_id,
                title,
                topic,
                payload.format,
                payload.length,
                content,
                json.dumps(citations),
                json.dumps(style_notes),
                utc_now(),
            ),
        )
        row = conn.execute("SELECT * FROM scripts WHERE id = ?", (cur.lastrowid,)).fetchone()

    return _serialize_script(row)


@router.put("/{script_id}")
def update_script(script_id: int, payload: UpdateScriptRequest):
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM scripts WHERE id = ?", (script_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Script not found")
        new_title = payload.title.strip() if payload.title else existing["title"]
        conn.execute(
            "UPDATE scripts SET title = ?, content = ? WHERE id = ?",
            (new_title, payload.content, script_id),
        )
        row = conn.execute("SELECT * FROM scripts WHERE id = ?", (script_id,)).fetchone()
    return _serialize_script(row)


@router.post("/{script_id}/refine")
async def refine_script(script_id: int, payload: RefineScriptRequest):
    with get_conn() as conn:
        existing = conn.execute("SELECT * FROM scripts WHERE id = ?", (script_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Script not found")
        persona = conn.execute("SELECT * FROM personas WHERE id = ?", (existing["persona_id"],)).fetchone()

    style_profile = json.loads(persona["style_profile_json"] or "{}") if persona else {}
    llm_settings = get_llm_settings()
    try:
        refined = await refine_script_content(
            content=existing["content"],
            action=payload.action,
            style_profile=style_profile,
            llm_settings=llm_settings,
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Refinement error: {exc}") from exc

    with get_conn() as conn:
        conn.execute("UPDATE scripts SET content = ? WHERE id = ?", (refined, script_id))
        row = conn.execute("SELECT * FROM scripts WHERE id = ?", (script_id,)).fetchone()
    return _serialize_script(row)


@router.delete("/{script_id}")
def delete_script(script_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM scripts WHERE id = ?", (script_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Script not found")
    return {"deleted": True}
