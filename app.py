import io
import json
import os
import re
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
# PAGE CONFIG & CLEAN EDITORIAL STYLING (NETRITVA.AI)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="NETRITVA.AI — Candidate Intelligence Engine",
    page_icon="N",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    /* Force clean light editorial theme regardless of browser dark-mode settings */
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"] {
        background-color: #F7F9FB !important;
        color: #1F2937 !important;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }

    h1, h2, h3, .serif-title {
        font-family: 'Playfair Display', Georgia, serif !important;
        color: #1B3A5C !important;
        letter-spacing: -0.01em !important;
    }

    /* Fix all widget labels, captions, and markdown text visibility */
    label, [data-testid="stWidgetLabel"] p, .stMarkdown p, .stMarkdown li {
        color: #1F2937 !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 500 !important;
    }

    /* Brand Header */
    .brand-header {
        display: flex;
        align-items: center;
        gap: 16px;
        padding: 18px 24px;
        background-color: #FFFFFF;
        border: 1px solid #E2E6EA;
        border-radius: 8px;
        margin-bottom: 16px;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .monogram-box {
        width: 44px;
        height: 44px;
        background-color: #1B3A5C;
        border-radius: 6px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 24px;
        font-weight: 700;
        color: #FFFFFF;
        flex-shrink: 0;
    }
    .brand-title {
        font-family: 'Playfair Display', Georgia, serif;
        font-size: 25px;
        font-weight: 700;
        letter-spacing: 0.04em;
        color: #1B3A5C;
        line-height: 1.1;
    }
    .brand-title span {
        color: #3E6FA8;
    }
    .brand-tagline {
        font-size: 12px;
        font-weight: 600;
        color: #64748B;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-top: 4px;
    }

    /* Privacy Notice */
    .privacy-banner {
        background-color: #EFF4FA;
        border-left: 4px solid #3E6FA8;
        padding: 12px 16px;
        font-size: 13.5px;
        color: #1E293B;
        margin-bottom: 22px;
        border-radius: 0 6px 6px 0;
    }

    /* File Uploader & Text Area Polish */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #FFFFFF !important;
        border: 1.5px dashed #CBD5E1 !important;
        border-radius: 8px !important;
        color: #334155 !important;
    }
    [data-testid="stFileUploaderDropzone"] small,
    [data-testid="stFileUploaderDropzone"] span,
    [data-testid="stFileUploaderDropzone"] div {
        color: #475569 !important;
    }
    [data-testid="stFileUploaderDropzone"] button {
        background-color: #1B3A5C !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 5px !important;
        font-weight: 600 !important;
    }
    [data-testid="stFileUploaderDropzone"] button:hover {
        background-color: #2B5482 !important;
    }

    textarea {
        background-color: #FFFFFF !important;
        color: #1F2937 !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 8px !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 14px !important;
    }
    textarea::placeholder {
        color: #94A3B8 !important;
    }

    /* Primary Action Button */
    .stButton > button {
        background-color: #1B3A5C !important;
        color: #FFFFFF !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        font-size: 15px !important;
        border: none !important;
        border-radius: 6px !important;
        padding: 0.65rem 1.6rem !important;
        box-shadow: 0 2px 4px rgba(27, 58, 92, 0.15) !important;
        margin-top: 8px !important;
    }
    .stButton > button:hover {
        background-color: #3E6FA8 !important;
        color: #FFFFFF !important;
    }

    /* Download PDF Button */
    .stDownloadButton > button {
        background-color: #FFFFFF !important;
        color: #1B3A5C !important;
        border: 1.5px solid #1B3A5C !important;
        border-radius: 6px !important;
        font-weight: 600 !important;
    }
    .stDownloadButton > button:hover {
        background-color: #EFF4FA !important;
    }

    /* Score Card & Verdict Badge */
    .score-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E6EA;
        border-left: 4px solid #1B3A5C;
        padding: 20px 22px;
        border-radius: 8px;
        margin: 14px 0 20px 0;
        color: #1F2937;
        line-height: 1.6;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .verdict-badge {
        display: inline-block;
        padding: 5px 14px;
        background-color: #EFF4FA;
        border: 1px solid #3E6FA8;
        color: #1B3A5C;
        font-size: 12.5px;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        border-radius: 4px;
    }
    [data-testid="stMetricValue"] {
        color: #1B3A5C !important;
        font-family: 'Playfair Display', Georgia, serif !important;
    }
    [data-testid="stMetricLabel"] p {
        color: #64748B !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS: TEXT EXTRACTION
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
# HELPER FUNCTIONS: GEMINI STRUCTURED ASSESSMENT
# ---------------------------------------------------------------------------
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


def run_gemini_assessment(api_key: str, jd_text: str, cv_text: str) -> dict:
    client = genai.Client(api_key=api_key)
    prompt = f"""
You are the Netritva.AI Candidate Intelligence Engine—an executive search and leadership assessment advisor.
Evaluate the Candidate CV strictly against the Job Description below.

Rules:
- Be objective, evidence-based, and avoid inflated scores or generic buzzwords.
- Score `overall_match_score` from 0 to 100.
- Evaluate exactly these 5 leadership & role pillars (score each 0 to 100) in `competencies`:
  1. Domain & Functional Depth
  2. Strategic & Commercial Acumen
  3. Leadership & Stakeholder Influence
  4. Transformation & Execution Track Record
  5. Role Scope & Scale Alignment
- Provide 3 to 4 crisp, evidence-backed items each for `key_strengths`, `gaps_and_risks`, and tailored behavioral `interview_questions`.
- If the CV is anonymized, set `candidate_name` to "Candidate (Anonymized)".

JOB DESCRIPTION:
{jd_text[:18000]}

CANDIDATE CV / BIO:
{cv_text[:18000]}
"""
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ASSESSMENT_SCHEMA,
            temperature=0.2,
        ),
    )
    return json.loads(response.text)


# ---------------------------------------------------------------------------
# HELPER FUNCTIONS: CHART & BRANDED EXECUTIVE PDF GENERATOR
# ---------------------------------------------------------------------------
def build_competency_chart(competencies: list) -> bytes:
    labels = [c["pillar"] for c in competencies]
    scores = [c["score"] for c in competencies]

    fig, ax = plt.subplots(figsize=(6.4, 2.7), dpi=180)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    y_pos = np.arange(len(labels))
    bars = ax.barh(y_pos, scores, color="#1B3A5C", height=0.52)
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.5, color="#1F2937", fontweight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 112)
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
            color="#1B3A5C",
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
        # Monogram square "N" in Deep Navy
        self.set_fill_color(27, 58, 92)
        self.rect(14, 10, 11, 11, style="F")
        self.set_xy(14, 11.2)
        self.set_font("Times", "B", 14)
        self.set_text_color(255, 255, 255)
        self.cell(11, 9, "N", align="C")

        # Wordmark NETRITVA.AI
        self.set_xy(28, 10.2)
        self.set_font("Times", "B", 14)
        self.set_text_color(27, 58, 92)
        self.cell(38, 6, "NETRITVA", ln=0)
        self.set_text_color(62, 111, 168)
        self.cell(15, 6, ".AI", ln=1)

        # Tagline
        self.set_xy(28, 16.2)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(100, 116, 139)
        self.cell(90, 4, "INTELLIGENCE. INSIGHT. IMPACT.  |  CANDIDATE ASSESSMENT REPORT", ln=1)

        # Divider line
        self.set_draw_color(226, 230, 234)
        self.line(14, 24, 196, 24)
        self.ln(8)

    def footer(self):
        self.set_y(-14)
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(130, 136, 145)
        date_str = datetime.now().strftime("%d %b %Y")
        self.cell(
            0,
            8,
            f"Generated by Netritva.AI Candidate Intelligence Engine  |  {date_str}  |  Page {self.page_no()}",
            align="C",
        )


def generate_pdf_report(result: dict, chart_bytes: bytes) -> bytes:
    pdf = NetritvaPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.add_page()

    # Candidate & Role Banner
    pdf.set_fill_color(247, 249, 251)
    pdf.set_draw_color(226, 230, 234)
    pdf.rect(14, 28, 182, 24, style="DF")

    pdf.set_xy(18, 31)
    pdf.set_font("Times", "B", 15)
    pdf.set_text_color(27, 58, 92)
    pdf.cell(125, 7, clean_pdf_text(result["candidate_name"]), ln=0)

    # Match Score Pill
    pdf.set_xy(150, 31)
    pdf.set_fill_color(27, 58, 92)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(41, 8, f"MATCH: {result['overall_match_score']}%", align="C", fill=True, ln=1)

    pdf.set_xy(18, 40)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text
