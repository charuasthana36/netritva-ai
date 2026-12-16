import io
import json
import os
import re
import time
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import streamlit as st
from docx import Document
from fpdf import FPDF
from google import genai
from google.genai import types
from pypdf import PdfReader

# ---------------------------------------------------------------------------
# PAGE CONFIG & EXACT CHARUASTHANA.COM DESIGN SYSTEM
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NETRITVA.AI — Candidate Intelligence Engine",
    page_icon="N",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Wix+Madefor+Display:wght@400;500;600;700&family=Wix+Madefor+Text:wght@400;500;600;700&display=swap');

    /* Base Canvas & Typography */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #FFFFFF !important;
        color: #000209 !important;
        font-family: 'Wix Madefor Text', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    h1, h2, h3, .display-heading {
        font-family: 'Wix Madefor Display', sans-serif !important;
        color: #000209 !important;
        font-weight: 500 !important;
        letter-spacing: -0.02em !important;
    }

    /* High-Contrast Labels & Body Text */
    label, [data-testid="stWidgetLabel"] p, .stMarkdown p, .stMarkdown li {
        color: #000209 !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-size: 15px !important;
        line-height: 1.6 !important;
    }

    /* Top Brand Strip */
    .brand-hero {
        background: linear-gradient(135deg, #F5F7FC 0%, #FFFFFF 65%, #FFF4ED 100%);
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 26px 30px;
        margin-bottom: 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 16px;
    }
    .brand-left {
        display: flex;
        align-items: center;
        gap: 16px;
    }
    .monogram-badge {
        width: 48px;
        height: 48px;
        background-color: #001350;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 24px;
        font-weight: 700;
        color: #FFFFFF;
        position: relative;
        flex-shrink: 0;
    }
    .monogram-dot {
        width: 8px;
        height: 8px;
        background-color: #FF5D00;
        border-radius: 50%;
        position: absolute;
        bottom: 8px;
        right: 8px;
    }
    .brand-wordmark {
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 28px;
        font-weight: 600;
        letter-spacing: -0.02em;
        color: #000209;
        line-height: 1.1;
    }
    .brand-wordmark span {
        color: #FF5D00;
    }
    .brand-sub {
        font-family: 'Wix Madefor Text', sans-serif;
        font-size: 13px;
        color: #475569;
        margin-top: 4px;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 7px 16px;
        border: 1px solid #000209;
        border-radius: 9999px;
        font-size: 12.5px;
        font-weight: 500;
        color: #000209;
        background-color: #FFFFFF;
    }
    .status-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background-color: #FF5D00;
    }

    /* Privacy Notice */
    .privacy-strip {
        background-color: #F8FAFC;
        border-left: 3px solid #FF5D00;
        padding: 11px 16px;
        font-size: 13.5px;
        color: #000209;
        margin-bottom: 24px;
        border-radius: 0 8px 8px 0;
    }

    /* File Uploader & Textarea (Preserve Material Icon Font!) */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #FAFBFD !important;
        border: 1.5px dashed #CBD5E1 !important;
        border-radius: 12px !important;
        padding: 16px !important;
    }
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] div {
        color: #334155 !important;
    }
    [data-testid="stFileUploaderDropzone"] span:not([data-testid="stIconMaterial"]) {
        color: #334155 !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background-color: #FFFFFF !important;
        color: #000209 !important;
        border: 1px solid #000209 !important;
        border-radius: 9999px !important;
        padding: 4px 18px !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-weight: 500 !important;
    }
    [data-testid="stFileUploaderDropzone"] button:hover {
        background-color: #001350 !important;
        color: #FFFFFF !important;
        border-color: #001350 !important;
    }
    [data-testid="stFileUploaderDropzone"] button:hover span:not([data-testid="stIconMaterial"]) {
        color: #FFFFFF !important;
    }

    textarea {
        background-color: #FFFFFF !important;
        color: #000209 !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 12px !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-size: 14.5px !important;
        padding: 14px !important;
    }
    textarea:focus {
        border-color: #001350 !important;
        box-shadow: 0 0 0 1px #001350 !important;
    }
    textarea::placeholder {
        color: #94A3B8 !important;
    }

    /* Optional Transcript Box */
    .transcript-box-header {
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 17px;
        font-weight: 600;
        color: #001350;
        margin-top: 10px;
        margin-bottom: 6px;
    }

    /* Pill Primary Button matching charuasthana.com */
    .stButton > button {
        background-color: #001350 !important;
        color: #FFFFFF !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-weight: 500 !important;
        font-size: 15px !important;
        border: 1px solid #001350 !important;
        border-radius: 9999px !important;
        padding: 0.65rem 2rem !important;
        transition: all 0.2s ease !important;
        margin-top: 8px !important;
    }
    .stButton > button:hover {
        background-color: #FF5D00 !important;
        border-color: #FF5D00 !important;
        color: #FFFFFF !important;
    }

    /* Pill Outline Download Button */
    .stDownloadButton > button {
        background-color: #FFFFFF !important;
        color: #000209 !important;
        border: 1px solid #000209 !important;
        border-radius: 9999px !important;
        padding: 0.5rem 1.5rem !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-weight: 500 !important;
    }
    .stDownloadButton > button:hover {
        background-color: #001350 !important;
        color: #FFFFFF !important;
        border-color: #001350 !important;
    }

    /* Assessment Output Cards */
    .exec-summary-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #001350;
        border-radius: 12px;
        padding: 22px 24px;
        margin: 16px 0 24px 0;
        color: #000209;
        font-size: 15.5px;
        line-height: 1.65;
    }
    .verdict-pill {
        display: inline-block;
        padding: 5px 16px;
        background-color: #FFF4ED;
        border: 1px solid #FF5D00;
        color: #000209;
        font-size: 13px;
        font-weight: 600;
        border-radius: 9999px;
    }
    .source-tag {
        display: inline-block;
        padding: 4px 12px;
        background-color: #F1F5F9;
        color: #001350;
        font-size: 12px;
        font-weight: 600;
        border-radius: 9999px;
        margin-left: 8px;
    }
    [data-testid="stMetricValue"] {
        color: #001350 !important;
        font-family: 'Wix Madefor Display', sans-serif !important;
        font-weight: 600 !important;
    }
    [data-testid="stMetricLabel"] p {
        color: #475569 !important;
        font-size: 13px !important;
    }

    /* Custom Footer matching #001350 & #FFFFFF */
    .netritva-footer {
        background-color: #001350;
        color: #FFFFFF;
        padding: 22px 28px;
        border-radius: 12px;
        margin-top: 44px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        font-family: 'Wix Madefor Text', sans-serif;
        font-size: 13px;
    }
    .netritva-footer a {
        color: #FFFFFF;
        text-decoration: underline;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# TEXT EXTRACTION
# ---------------------------------------------------------------------------
def extract_text_from_upload(uploaded_file) -> str:
    if uploaded_file is None:
        return ""
    name = uploaded_file.name.lower()
    raw_bytes = uploaded_file.read()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(raw_bytes))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
    return raw_bytes.decode("utf-8", errors="ignore").strip()


# ---------------------------------------------------------------------------
# GEMINI STRUCTURED ASSESSMENT (WITH AUTO-RETRY & MODEL FALLBACK)
# ---------------------------------------------------------------------------
FALLBACK_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]

ASSESSMENT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "candidate_name": {"type": "STRING"},
        "target_role": {"type": "STRING"},
        "overall_match_score": {"type": "INTEGER"},
        "verdict": {
            "type": "STRING",
            "enum": [
                "Strong Shortlist",
                "Advance to Panel",
                "Conditional — Probe Gaps",
                "Do Not Advance",
            ],
        },
        "executive_summary": {"type": "STRING"},
        "competencies": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "pillar": {"type": "STRING"},
                    "score": {"type": "INTEGER"},
                    "evidence": {"type": "STRING"},
                },
                "required": ["pillar", "score", "evidence"],
            },
        },
        "key_strengths": {"type": "ARRAY", "items": {"type": "STRING"}},
        "gaps_and_risks": {"type": "ARRAY", "items": {"type": "STRING"}},
        "interview_questions": {"type": "ARRAY", "items": {"type": "STRING"}},
    },
    "required": [
        "candidate_name",
        "target_role",
        "overall_match_score",
        "verdict",
        "executive_summary",
        "competencies",
        "key_strengths",
        "gaps_and_risks",
        "interview_questions",
    ],
}


def run_gemini_assessment(api_key: str, jd_text: str, cv_text: str, transcript_text: str = "") -> dict:
    client = genai.Client(api_key=api_key)
    transcript_block = ""
    if transcript_text.strip():
        transcript_block = f"""
INTERVIEW TRANSCRIPT / ASSESSMENT NOTES (Triangulate behavioral signals, leadership depth, and red flags from this transcript alongside the CV):
{transcript_text[:18000]}
"""

    prompt = f"""
You are the Netritva.AI Candidate Intelligence Engine—an executive search and leadership assessment advisor.
Evaluate the Candidate CV{" and Interview Transcript" if transcript_text.strip() else ""} strictly against the Job Description below.

Rules:
- Be objective, evidence-based, and avoid inflated scores or generic buzzwords.
- Score `overall_match_score` from 0 to 100.
- Evaluate exactly these 5 leadership & role pillars (score each 0 to 100) in `competencies`:
  1. Domain & Functional Depth
  2. Strategic & Commercial Acumen
  3. Leadership & Stakeholder Influence
  4. Transformation & Execution Track Record
  5. Role Scope & Scale Alignment
- Provide 3 to 4 crisp, evidence-backed items each for `key_strengths`, `gaps_and_risks`, and tailored behavioral `interview_questions` (or follow-up deep-dive probes if an interview transcript is already provided).
- If the CV is anonymized, set `candidate_name` to "Candidate (Anonymized)".

JOB DESCRIPTION:
{jd_text[:18000]}

CANDIDATE CV / BIO:
{cv_text[:18000]}
{transcript_block}
"""

    last_error = None
    for model_name in FALLBACK_MODELS:
        for _ in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=ASSESSMENT_SCHEMA,
                        temperature=0.2,
                    ),
                )
                return json.loads(response.text)
            except Exception as exc:
                last_error = exc
                err_str = str(exc)
                if "503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str:
                    time.sleep(2)
                    continue
                raise

    raise RuntimeError(
        "Gemini servers are experiencing a brief traffic spike. Please wait 15 seconds and click Run Candidate Intelligence Assessment again."
    ) from last_error


# ---------------------------------------------------------------------------
# COMPETENCY CHART & BRANDED EXECUTIVE PDF (#001350 + #FF5D00 + #000209)
# ---------------------------------------------------------------------------
def build_competency_chart(competencies: list) -> bytes:
    labels = [c["pillar"] for c in competencies]
    scores = [c["score"] for c in competencies]

    fig, ax = plt.subplots(figsize=(6.4, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    y_pos = np.arange(len(labels))
    bar_colors = ["#FF5D00" if s >= 80 else "#001350" for s in scores]
    bars = ax.barh(y_pos, scores, color=bar_colors, height=0.5)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.5, color="#000209", fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 114)
    ax.xaxis.set_visible(False)
    for spine in ["top", "right", "bottom"]:
        ax.spines[spine].set_visible(False)
    ax.spines["left"].set_color("#CBD5E1")

    for bar, score in zip(bars, scores):
        ax.text(
            score + 2,
            bar.get_y() + bar.get_height() / 2,
            f"{score}/100",
            va="center",
            ha="left",
            fontsize=8.5,
            color="#000209",
            fontweight="bold",
        )

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


def clean_pdf_text(text: str) -> str:
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2026": "...",
    }
    for k, v in replacements.items():
        text = text.replace(k, v)
    return text.encode("latin-1", errors="ignore").decode("latin-1")


class NetritvaPDF(FPDF):
    def header(self):
        self.set_fill_color(0, 19, 80)
        self.rect(14, 10, 11, 11, style="F")
        self.set_fill_color(255, 93, 0)
        self.rect(22.2, 18.2, 1.8, 1.8, style="F")

        self.set_xy(14, 11.2)
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(255, 255, 255)
        self.cell(11, 9, "N", align="C")

        self.set_xy(28, 10.2)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(0, 2, 9)
        self.cell(31, 6, "NETRITVA", ln=0)
        self.set_text_color(255, 93, 0)
        self.cell(12, 6, ".AI", ln=1)

        self.set_xy(28, 16.2)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(71, 85, 105)
        self.cell(110, 4, "CANDIDATE INTELLIGENCE ENGINE  |  CHARU ASTHANA", ln=1)

        self.set_draw_color(226, 232, 240)
        self.line(14, 24, 196, 24)
        self.ln(8)

    def footer(self):
        self.set_y(-14)
        self.set_fill_color(0, 19, 80)
        self.rect(14, self.get_y(), 182, 8, style="F")
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(255, 255, 255)
        date_str = datetime.now().strftime("%d %b %Y")
        self.cell(
            0,
            8,
            f"Netritva.AI  |  charuasthana.com  |  {date_str}  |  Page {self.page_no()}",
            align="C",
        )


def generate_pdf_report(result: dict, chart_bytes: bytes, has_transcript: bool = False) -> bytes:
    pdf = NetritvaPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    pdf.set_fill_color(245, 247, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(14, 28, 182, 24, style="DF")

    pdf.set_xy(18, 31)
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0, 2, 9)
    pdf.cell(125, 7, clean_pdf_text(result["candidate_name"]), ln=0)

    pdf.set_xy(150, 31)
    pdf.set_fill_color(255, 93, 0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(41, 8, f"MATCH: {result['overall_match_score']}%", align="C", fill=True, ln=1)

    basis_label = "CV + Interview Transcript" if has_transcript else "CV vs. JD"
    pdf.set_xy(18, 40)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(0, 19, 80)
    pdf.cell(
        172,
        6,
        clean_pdf_text(
            f"Role: {result['target_role']}   |   Verdict: {result['verdict']}   |   Basis: {basis_label}"
        ),
        ln=1,
    )
    pdf.ln(7)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(0, 19, 80)
    pdf.cell(0, 7, "EXECUTIVE ASSESSMENT SUMMARY", ln=1)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(0, 2, 9)
    pdf.multi_cell(0, 5.2, clean_pdf_text(result["executive_summary"]))
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(0, 19, 80)
    pdf.cell(0, 7, "LEADERSHIP & COMPETENCY SCORECARD", ln=1)
    chart_stream = io.BytesIO(chart_bytes)
    pdf.image(chart_stream, x=14, w=182)
    pdf.ln(3)

    for comp in result["competencies"]:
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(0, 19, 80)
        pdf.cell(0, 5, clean_pdf_text(f"{comp['pillar']} ({comp['score']}/100)"), ln=1)
        pdf.set_font("Helvetica", "", 8.8)
        pdf.set_text_color(0, 2, 9)
        pdf.multi_cell(0, 4.6, clean_pdf_text(comp["evidence"]))
        pdf.ln(1.5)

    pdf.ln(2)

    def write_bullet_section(title: str, items: list):
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(0, 19, 80)
        pdf.cell(0, 7, title, ln=1)
        pdf.set_font("Helvetica", "", 9.2)
        pdf.set_text_color(0, 2, 9)
        for item in items:
            pdf.multi_cell(0, 5, clean_pdf_text(f"  -  {item}"))
            pdf.ln(1)
        pdf.ln(2)

    write_bullet_section("KEY ALIGNED STRENGTHS", result["key_strengths"])
    write_bullet_section("GAPS & DILIGENCE RISKS", result["gaps_and_risks"])
    write_bullet_section("RECOMMENDED PANEL INTERVIEW PROBES", result["interview_questions"])

    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# UI LAYOUT
# ---------------------------------------------------------------------------
st.markdown(
    """
    <div class="brand-hero">
        <div class="brand-left">
            <div class="monogram-badge">N<span class="monogram-dot"></span></div>
            <div>
                <div class="brand-wordmark">NETRITVA<span>.AI</span></div>
                <div class="brand-sub">Candidate Intelligence Engine &bull; Leadership Fit &amp; Mandate Alignment</div>
            </div>
        </div>
        <div class="status-pill"><span class="status-dot"></span>Stateless Live Demo</div>
    </div>
    <div class="privacy-strip">
        <strong>Zero-Storage Privacy:</strong> Documents are analyzed strictly in-session and never saved. Upload or paste an anonymized Job Description and Candidate CV below.
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = os.environ.get("GEMINI_API_KEY", "") or st.secrets.get("GEMINI_API_KEY", "")
if not api_key:
    api_key = st.sidebar.text_input("Google AI Studio API Key", type="password")

col1, col2 = st.columns(2, gap="large")

with col1:
    st.subheader("1. Job Description")
    jd_file = st.file_uploader("Upload JD (PDF or DOCX)", type=["pdf", "docx"], key="jd_up")
    jd_paste = st.text_area(
        "Or paste Job Description text",
        height=200,
        placeholder="Paste role mandate, scope, and key requirements...",
    )

with col2:
    st.subheader("2. Candidate Profile / CV")
    cv_file = st.file_uploader("Upload Candidate CV (PDF or DOCX)", type=["pdf", "docx"], key="cv_up")
    cv_paste = st.text_area(
        "Or paste Candidate CV / Executive Bio",
        height=200,
        placeholder="Paste anonymized candidate career summary and achievements...",
    )

    include_transcript = st.checkbox("Include Interview Transcript (Optional)")
    transcript_file = None
    transcript_paste = ""
    if include_transcript:
        st.markdown('<div class="transcript-box-header">3. Interview Transcript / Notes</div>', unsafe_allow_html=True)
        transcript_file = st.file_uploader(
            "Upload Interview Transcript (PDF, DOCX, or TXT)",
            type=["pdf", "docx", "txt"],
            key="tr_up",
        )
        transcript_paste = st.text_area(
            "Or paste Interview Transcript / Panel Notes",
            height=150,
            placeholder="Paste anonymized conversation transcript or structured interview responses...",
        )

run_clicked = st.button("Run Candidate Intelligence Assessment")

if run_clicked:
    if not api_key:
        st.error("Missing GEMINI_API_KEY. Add it in Streamlit App Settings -> Secrets.")
    else:
        jd_content = extract_text_from_upload(jd_file) if jd_file else jd_paste.strip()
        cv_content = extract_text_from_upload(cv_file) if cv_file else cv_paste.strip()
        transcript_content = ""
        if include_transcript:
            transcript_content = (
                extract_text_from_upload(transcript_file)
                if transcript_file
                else transcript_paste.strip()
            )

        if not jd_content or not cv_content:
            st.warning("Please provide both a Job Description and a Candidate CV (via upload or pasted text).")
        else:
            with st.spinner("Synthesizing competency alignment and generating executive scorecard..."):
                try:
                    assessment = run_gemini_assessment(
                        api_key, jd_content, cv_content, transcript_content
                    )
                    has_tr = bool(transcript_content.strip())
                    chart_png = build_competency_chart(assessment["competencies"])
                    pdf_bytes = generate_pdf_report(assessment, chart_png, has_transcript=has_tr)
                    st.session_state["assessment"] = assessment
                    st.session_state["chart_png"] = chart_png
                    st.session_state["pdf_bytes"] = pdf_bytes
                    st.session_state["has_transcript"] = has_tr
                except Exception as exc:
                    st.error(f"Assessment error: {exc}")

if "assessment" in st.session_state:
    res = st.session_state["assessment"]
    has_tr = st.session_state.get("has_transcript", False)
    basis_badge = "CV + Interview Transcript" if has_tr else "CV vs. JD"
    st.markdown("---")

    top_l, top_r = st.columns([3, 1])
    with top_l:
        st.markdown(f"### {res['candidate_name']} — {res['target_role']}")
        st.markdown(
            f'<span class="verdict-pill">{res["verdict"]}</span>'
            f'<span class="source-tag">Evaluated via {basis_badge}</span>',
            unsafe_allow_html=True,
        )
    with top_r:
        st.metric("Overall JD Match", f"{res['overall_match_score']}%")
        safe_slug = re.sub(r"[^a-zA-Z0-9_-]", "_", res["candidate_name"])[:30]
        st.download_button(
            label="Download Executive PDF",
            data=st.session_state["pdf_bytes"],
            file_name=f"Netritva_Assessment_{safe_slug}.pdf",
            mime="application/pdf",
        )

    st.markdown(f'<div class="exec-summary-card">{res["executive_summary"]}</div>', unsafe_allow_html=True)

    c_left, c_right = st.columns([1.1, 1], gap="large")
    with c_left:
        st.subheader("Competency Alignment")
        st.image(st.session_state["chart_png"], use_container_width=True)
        for comp in res["competencies"]:
            st.markdown(f"**{comp['pillar']} ({comp['score']}/100):** {comp['evidence']}")

    with c_right:
        st.subheader("Key Aligned Strengths")
        for s in res["key_strengths"]:
            st.markdown(f"- {s}")

        st.subheader("Gaps & Diligence Risks")
        for g in res["gaps_and_risks"]:
            st.markdown(f"- {g}")

        st.subheader("Recommended Interview Probes")
        for q in res["interview_questions"]:
            st.markdown(f"- {q}")

st.markdown(
    """
    <div class="netritva-footer">
        <div><strong>NETRITVA.AI</strong> &mdash; Candidate Intelligence Engine</div>
        <div>Built by Charu Asthana &bull; <a href="https://www.charuasthana.com/" target="_blank">charuasthana.com</a></div>
    </div>
    """,
    unsafe_allow_html=True,
)
