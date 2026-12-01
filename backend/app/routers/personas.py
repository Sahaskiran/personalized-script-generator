"""Persona and Style Memory routes."""

import json
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from ..database import get_conn, utc_now
from ..services.style_memory import analyze_writing_style

router = APIRouter(prefix="/api/personas", tags=["personas"])


class PersonaCreate(BaseModel):
    name: str
    description: str = ""


class CustomRulesUpdate(BaseModel):
    custom_rules: list[str]


def refresh_persona_style(persona_id: int) -> dict:
    """Recompute and persist Style Memory from all indexed sources of a persona."""
    with get_conn() as conn:
        persona = conn.execute("SELECT * FROM personas WHERE id = ?", (persona_id,)).fetchone()
        if not persona:
            raise HTTPException(status_code=404, detail="Persona not found")

        custom_rules = json.loads(persona["custom_rules_json"] or "[]")
        rows = conn.execute(
            "SELECT raw_text FROM sources WHERE persona_id = ? AND status = 'indexed'",
            (persona_id,),
        ).fetchall()
        texts = [r["raw_text"] for r in rows if r["raw_text"]]
        profile = analyze_writing_style(texts, custom_rules=custom_rules)

        conn.execute(
            "UPDATE personas SET style_profile_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(profile), utc_now(), persona_id),
        )
    return profile


def _serialize_persona(row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "description": row["description"],
        "style_profile": json.loads(row["style_profile_json"] or "{}"),
        "custom_rules": json.loads(row["custom_rules_json"] or "[]"),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


@router.get("")
def list_personas():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM personas ORDER BY id ASC").fetchall()
    return [_serialize_persona(r) for r in rows]


@router.post("")
def create_persona(payload: PersonaCreate):
    name = payload.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Persona name is required")
    now = utc_now()
    empty_profile = analyze_writing_style([])
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO personas (name, description, style_profile_json, custom_rules_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, payload.description.strip(), json.dumps(empty_profile), json.dumps([]), now, now),
        )
        row = conn.execute("SELECT * FROM personas WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _serialize_persona(row)


@router.put("/{persona_id}/rules")
def update_custom_rules(persona_id: int, payload: CustomRulesUpdate):
    cleaned = [r.strip() for r in payload.custom_rules if r.strip()]
    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM personas WHERE id = ?", (persona_id,)).fetchone()
        if not existing:
            raise HTTPException(status_code=404, detail="Persona not found")
        conn.execute(
            "UPDATE personas SET custom_rules_json = ?, updated_at = ? WHERE id = ?",
            (json.dumps(cleaned), utc_now(), persona_id),
        )
    profile = refresh_persona_style(persona_id)
    return {"custom_rules": cleaned, "style_profile": profile}


@router.post("/{persona_id}/reanalyze")
def reanalyze_persona(persona_id: int):
    profile = refresh_persona_style(persona_id)
    return {"style_profile": profile}


@router.delete("/{persona_id}")
def delete_persona(persona_id: int):
    with get_conn() as conn:
        count = conn.execute("SELECT COUNT(*) AS cnt FROM personas").fetchone()["cnt"]
        if count <= 1:
            raise HTTPException(status_code=400, detail="Cannot delete the last remaining persona")
        cur = conn.execute("DELETE FROM personas WHERE id = ?", (persona_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Persona not found")
    return {"deleted": True}
