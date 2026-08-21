"""Netritva.AI AI service — the "brain" WeWeb and Supabase talk to.

Module 1 (JD Intelligence Engine):
  POST /jd-intelligence/analyze          — raw JD text (JSON body)
  POST /jd-intelligence/analyze-file     — an uploaded file, true multipart/form-data
  POST /jd-intelligence/analyze-file-b64 — an uploaded file, sent as base64 text in a
                                            JSON body instead of multipart

Module 2 (Candidate Intelligence Engine):
  POST /candidate-intelligence/analyze          — JD text + candidate text (JSON body)
  POST /candidate-intelligence/analyze-file-b64 — JD text + a candidate CV file, base64

The base64 routes exist because WeWeb's custom-JS HTTP Request body couldn't
reliably carry a real binary file through to a true multipart request — it
kept arriving with only the file's metadata (name/size/type), not its actual
bytes. Base64-encoding the file into a plain string sidesteps that entirely,
since it travels as ordinary JSON text, exactly like the already-working
text-paste path.

If a mandate_id is supplied and Supabase credentials are configured, results
are also saved into Supabase — Module 1's onto that mandate's jd_summary
column, Module 2's onto the matching mandate_candidates row's ai_analysis
and match_score columns (that row must already exist).
"""
from __future__ import annotations

import base64
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.config import settings
from app.graphs.candidate_intelligence import run_candidate_intelligence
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


class AnalyzeCandidateTextRequest(BaseModel):
    jd_text: str
    candidate_text: str
    mandate_id: Optional[str] = None
    candidate_id: Optional[str] = None


class AnalyzeCandidateFileBase64Request(BaseModel):
    jd_text: str
    filename: str
    file_base64: str
    mandate_id: Optional[str] = None
    candidate_id: Optional[str] = None


class MandateFit(BaseModel):
    functional_fit_percent: float
    industry_fit_percent: float
    scale_fit_percent: float
    leadership_fit_percent: float
    # Computed deterministically (weighted average of the four sub-scores
    # above) in candidate_intelligence.py — never asked of the LLM directly,
    # so this always mathematically reconciles with its own parts.
    overall_match_percent: float


class CompetencyAssessmentItem(BaseModel):
    requirement: str
    classification: str
    evidence: str
    source: str = "CV"


class CareerStability(BaseModel):
    average_tenure_years: Optional[float] = None
    job_changes_last_5_years: Optional[int] = None
    assessment: str
    # Computed deterministically from the two fields above via fixed rules
    # (see _career_pattern in candidate_intelligence.py) — a label, not a
    # second free-text LLM judgment call.
    pattern: str


class InterviewProbe(BaseModel):
    requirement: str
    probe: str


class LeadershipDimension(BaseModel):
    dimension: str
    level: str
    evidence: str


class LeadershipProfile(BaseModel):
    strategist: list[LeadershipDimension]
    executioner: list[LeadershipDimension]


class CandidateAnalysisResponse(BaseModel):
    candidate_name: str
    age: Optional[str] = None
    mandate_fit: MandateFit
    # Computed deterministically from mandate_fit.overall_match_percent via
    # fixed thresholds (Strong/Good/Potential/Limited Match) — the AI never
    # says "Hire"; that call stays with the consultant.
    recommendation: str
    # Computed deterministically from competency_assessment (share of
    # confirmed_match + partial_fit items) — a real, traceable number
    # rather than the LLM self-reporting how confident it feels.
    evidence_coverage_percent: float
    evidence_confidence: str
    leadership_indicators: list[str]
    competency_assessment: list[CompetencyAssessmentItem]
    career_stability: CareerStability
    track_record_of_delivery: list[str]
    strengths: list[str]
    interview_probes: list[InterviewProbe]
    leadership_profile: LeadershipProfile
    executive_summary: str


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


@app.post("/candidate-intelligence/analyze", response_model=CandidateAnalysisResponse)
async def analyze_candidate_text(payload: AnalyzeCandidateTextRequest):
    if not payload.jd_text.strip():
        raise HTTPException(status_code=400, detail="jd_text is empty.")
    if not payload.candidate_text.strip():
        raise HTTPException(status_code=400, detail="candidate_text is empty.")

    result = _run_candidate_intelligence_safely(payload.jd_text, payload.candidate_text)

    if payload.mandate_id and payload.candidate_id:
        _persist_candidate_analysis(payload.mandate_id, payload.candidate_id, result)

    return result


@app.post("/candidate-intelligence/analyze-file-b64", response_model=CandidateAnalysisResponse)
async def analyze_candidate_file_base64(payload: AnalyzeCandidateFileBase64Request):
    if not payload.jd_text.strip():
        raise HTTPException(status_code=400, detail="jd_text is empty.")

    raw = payload.file_base64
    if raw.startswith("data:") and ";base64," in raw:
        raw = raw.split(";base64,", 1)[1]

    try:
        content = base64.b64decode(raw)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid base64 file data: {exc}") from exc

    try:
        candidate_text = extract_text(payload.filename or "upload", content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not candidate_text.strip():
        raise HTTPException(
            status_code=400,
            detail="No readable text found in this file — it may be a scanned image with no clear text.",
        )

    result = _run_candidate_intelligence_safely(payload.jd_text, candidate_text)

    if payload.mandate_id and payload.candidate_id:
        _persist_candidate_analysis(payload.mandate_id, payload.candidate_id, result)

    return result


def _run_candidate_intelligence_safely(jd_text: str, candidate_text: str) -> dict:
    try:
        return run_candidate_intelligence(jd_text, candidate_text)
    except ValueError as exc:
        # Covers a truncated/unparseable response from Claude — surfaced as a
        # clear error instead of an unhandled crash (502: the AI service
        # itself is the thing that failed, not the request you sent).
        raise HTTPException(status_code=502, detail=str(exc)) from exc


def _persist_candidate_analysis(mandate_id: str, candidate_id: str, result: dict) -> None:
    """Best-effort save into Supabase's mandate_candidates row linking this
    candidate to this mandate. Requires that row to already exist (created
    when the candidate was added to the mandate's pipeline) — silently does
    nothing otherwise, since this module doesn't yet have a UI for creating
    mandates/candidates. The analysis endpoint still returns a result either way."""
    if not (settings.supabase_url and settings.supabase_service_key):
        return

    from supabase import create_client

    client = create_client(settings.supabase_url, settings.supabase_service_key)
    client.table("mandate_candidates").update(
        {"ai_analysis": result, "match_score": result.get("mandate_fit", {}).get("overall_match_percent")}
    ).eq("mandate_id", mandate_id).eq("candidate_id", candidate_id).execute()


def _persist_jd_summary(mandate_id: str, result: dict) -> None:
    """Best-effort save into Supabase. Silently does nothing until the
    Phase 1 account-setup step fills in SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY —
    the analysis endpoint still returns a result either way."""
    if not (settings.supabase_url and settings.supabase_service_key):
        return

    from supabase import create_client

    client = create_client(settings.supabase_url, settings.supabase_service_key)
    client.table("mandates").update({"jd_summary": result}).eq("id", mandate_id).execute()
