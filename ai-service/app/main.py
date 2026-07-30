"""Netritva.AI AI service — the "brain" WeWeb and Supabase talk to.

Two ways in for Module 1 (JD Intelligence Engine):
  POST /jd-intelligence/analyze       — raw JD text (JSON body)
  POST /jd-intelligence/analyze-file  — an uploaded .docx/.pdf/.txt/image file

Both return the same Executive JD Summary shape the prototype already
produces. If a mandate_id is supplied and Supabase credentials are
configured, the result is also saved onto that mandate's jd_summary column.
"""
from __future__ import annotations

from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.graphs.jd_intelligence import run_jd_intelligence
from app.parsers.file_parser import extract_text

app = FastAPI(title="Netritva.AI — AI Service", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeJDTextRequest(BaseModel):
    jd_text: str
    mandate_id: Optional[str] = None


class AnalyzeJDResponse(BaseModel):
    role_title: str
    level_read: str
    confidence: str
    core_competencies: list[str]
    experience_requirements: list[str]
    key_responsibilities: list[str]
    ideal_candidate_persona: str
    missing_or_undefined: list[str]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/jd-intelligence/analyze", response_model=AnalyzeJDResponse)
async def analyze_jd_text(payload: AnalyzeJDTextRequest):
    if not payload.jd_text.strip():
        raise HTTPException(status_code=400, detail="jd_text is empty.")

    result = run_jd_intelligence(payload.jd_text)

    if payload.mandate_id:
        _persist_jd_summary(payload.mandate_id, result)

    return result


@app.post("/jd-intelligence/analyze-file", response_model=AnalyzeJDResponse)
async def analyze_jd_file(file: UploadFile = File(...), mandate_id: Optional[str] = Form(None)):
    content = await file.read()

    try:
        jd_text = extract_text(file.filename or "upload", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not jd_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text found in this file — it may be a scanned image with no clear text.",
        )

    result = run_jd_intelligence(jd_text)

    if mandate_id:
        _persist_jd_summary(mandate_id, result)

    return result


def _persist_jd_summary(mandate_id: str, result: dict) -> None:
    """Best-effort save into Supabase. Silently does nothing until the
    Phase 1 account-setup step fills in SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY —
    the analysis endpoint still returns a result either way."""
    if not (settings.supabase_url and settings.supabase_service_key):
        return

    from supabase import create_client

    client = create_client(settings.supabase_url, settings.supabase_service_key)
    client.table("mandates").update({"jd_summary": result}).eq("id", mandate_id).execute()
