"""Netritva.AI AI service — the "brain" WeWeb and Supabase talk to.

Three ways in for Module 1 (JD Intelligence Engine):
  POST /jd-intelligence/analyze         — raw JD text (JSON body)
  POST /jd-intelligence/analyze-file    — an uploaded file, true multipart/form-data
  POST /jd-intelligence/analyze-file-b64 — an uploaded file, sent as base64 text in a
                                            JSON body instead of multipart

The base64 route exists because WeWeb's custom-JS HTTP Request body couldn't
reliably carry a real binary file through to a true multipart request — it
kept arriving with only the file's metadata (name/size/type), not its actual
bytes. Base64-encoding the file into a plain string sidesteps that entirely,
since it travels as ordinary JSON text, exactly like the already-working
text-paste path.

All three return the same Executive JD Summary shape the prototype already
produces. If a mandate_id is supplied and Supabase credentials are
configured, the result is also saved onto that mandate's jd_summary column.
"""
from __future__ import annotations

import base64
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


class AnalyzeJDFileBase64Request(BaseModel):
    filename: str
    file_base64: str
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
    return _process_file_bytes(file.filename or "upload", content, mandate_id)


@app.post("/jd-intelligence/analyze-file-b64", response_model=AnalyzeJDResponse)
async def analyze_jd_file_base64(payload: AnalyzeJDFileBase64Request):
    # Accepts either a bare base64 string or a full data URL
    # ("data:application/pdf;base64,xxxx") — WeWeb's "Expose as Base64"
    # file property returns the latter, so strip the prefix if present.
    raw = payload.file_base64
    if raw.startswith("data:") and ";base64," in raw:
        raw = raw.split(";base64,", 1)[1]

    try:
        content = base64.b64decode(raw)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid base64 file data: {exc}") from exc

    return _process_file_bytes(payload.filename or "upload", content, payload.mandate_id)


def _process_file_bytes(filename: str, content: bytes, mandate_id: Optional[str]) -> dict:
    try:
        jd_text = extract_text(filename, content)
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
