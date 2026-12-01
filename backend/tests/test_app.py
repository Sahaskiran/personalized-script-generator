"""Automated API and service tests for PersonaScript AI."""

import io
from pathlib import Path
import sys
from docx import Document
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.main import app


def test_health_check():
    with TestClient(app) as client:
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


def test_require_reference_before_generate():
    with TestClient(app) as client:
        persona = client.post("/api/personas", json={"name": "Empty Persona"}).json()
        pid = persona["id"]
        try:
            resp = client.post(
                "/api/scripts/generate",
                json={"persona_id": pid, "prompt": "AI trends", "format": "YouTube Video", "length": "Short"},
            )
            assert resp.status_code == 400
        finally:
            client.delete(f"/api/personas/{pid}")


def test_end_to_end_reference_style_rag_and_refine():
    with TestClient(app) as client:
        persona = client.post("/api/personas", json={"name": "Creator QA"}).json()
        pid = persona["id"]
        try:
            # 1. Add two different references
            r1 = client.post(
                "/api/sources/text",
                json={
                    "persona_id": pid,
                    "title": "Video Workflow.txt",
                    "content": (
                        "Stop trying to sound like a textbook on camera. "
                        "Speak directly to one viewer, tell a real story from your week, "
                        "and keep every sentence punchy."
                    ),
                },
            )
            assert r1.status_code == 200
            src1_id = r1.json()["source"]["id"]
            assert len(r1.json()["style_profile"]["style_examples"]) >= 1

            # 2. Upload a .docx reference
            doc = Document()
            doc.add_paragraph("Quantum computing uses qubits to explore multiple states simultaneously.")
            buf = io.BytesIO()
            doc.save(buf)
            buf.seek(0)
            r2 = client.post(
                "/api/sources/upload",
                data={"persona_id": str(pid)},
                files={"file": ("quantum_notes.docx", buf, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
            )
            assert r2.status_code == 200
            assert r2.json()["source"]["source_type"] == "docx"
            src2_id = r2.json()["source"]["id"]

            # 3. Generate selectively using only src1_id
            gen = client.post(
                "/api/scripts/generate",
                json={
                    "persona_id": pid,
                    "prompt": "How to keep viewers engaged on camera",
                    "format": "YouTube Video",
                    "length": "Medium",
                    "source_ids": [src1_id],
                },
            )
            assert gen.status_code == 200
            data = gen.json()
            assert [c["filename"] for c in data["citations"]] == ["Video Workflow.txt"]
            sim = data["style_notes"]["similarity"]
            assert sim["reference_similarity_pct"] >= 60.0
            assert "style_details" in sim

            # 4. Refine script
            ref = client.post(f"/api/scripts/{data['id']}/refine", json={"action": "punchier_hook"})
            assert ref.status_code == 200
            assert "Stop scrolling" in ref.json()["content"]

            client.delete(f"/api/scripts/{data['id']}")
            client.delete(f"/api/sources/{src1_id}")
            client.delete(f"/api/sources/{src2_id}")
        finally:
            client.delete(f"/api/personas/{pid}")
