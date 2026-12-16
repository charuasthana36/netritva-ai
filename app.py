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

    label, [data-testid="stWidgetLabel"] p, .stMarkdown p, .stMarkdown li {
        color: #000209 !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-size: 14.5px !important;
        line-height: 1.55 !important;
    }

    /* Top Brand Strip */
    .brand-hero {
        background: linear-gradient(135deg, #F5F7FC 0%, #FFFFFF 65%, #FFF4ED 100%);
        border: 1px solid #E2E8F0;
        border-radius: 14px;
        padding: 24px 28px;
        margin-bottom: 16px;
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
        width: 46px;
        height: 46px;
        background-color: #001350;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 23px;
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
        font-size: 27px;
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
        margin-top: 3px;
    }
    .status-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 6px 15px;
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
        padding: 10px 16px;
        font-size: 13.5px;
        color: #000209;
        margin-bottom: 22px;
        border-radius: 0 8px 8px 0;
    }

    /* File Uploader & Textarea (Preserve Material Icon Font!) */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #FAFBFD !important;
        border: 1.5px dashed #CBD5E1 !important;
        border-radius: 12px !important;
        padding: 14px !important;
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
        font-size: 14px !important;
        padding: 12px !important;
    }
    textarea:focus {
        border-color: #001350 !important;
        box-shadow: 0 0 0 1px #001350 !important;
    }
    textarea::placeholder {
        color: #94A3B8 !important;
    }

    .transcript-box-header {
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 16px;
        font-weight: 600;
        color: #001350;
        margin-top: 8px;
        margin-bottom: 4px;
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
        padding: 0.6rem 2rem !important;
        transition: all 0.2s ease !important;
        margin-top: 6px !important;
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
        padding: 0.45rem 1.4rem !important;
        font-family: 'Wix Madefor Text', sans-serif !important;
        font-weight: 500 !important;
    }
    .stDownloadButton > button:hover {
        background-color: #001350 !important;
        color: #FFFFFF !important;
        border-color: #001350 !important;
    }

    /* Executive Takeaway Card */
    .exec-summary-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-left: 4px solid #001350;
        border-radius: 12px;
        padding: 16px 20px;
        margin: 14px 0 22px 0;
        color: #000209;
        font-size: 15px;
        line-height: 1.55;
    }
    .verdict-pill {
        display: inline-block;
        padding: 4px 15px;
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

    /* Clean Competency Matrix Table */
    .score-table {
        width: 100%;
        border-collapse: collapse;
        margin-top: 6px;
        font-size: 13.5px;
    }
    .score-table th {
        background-color: #001350;
        color: #FFFFFF;
        text-align: left;
        padding: 9px 12px;
        font-weight: 600;
        font-family: 'Wix Madefor Display', sans-serif;
    }
    .score-table td {
        padding: 10px 12px;
        border-bottom: 1px solid #E2E8F0;
        color: #000209;
        vertical-align: top;
    }
    .score-badge {
        display: inline-block;
        padding: 2px 9px;
        border-radius: 9999px;
        font-weight: 700;
        font-size: 12.5px;
        white-space: nowrap;
    }
    .score-high {
        background-color: #FFF4ED;
        color: #FF5D00;
        border: 1px solid #FF5D00;
    }
    .score-mid {
        background-color: #EEF2FF;
        color: #001350;
        border: 1px solid #CBD5E1;
    }

    /* Signal Columns */
    .signal-card {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 16px 18px;
        height: 100%;
    }
    .signal-title {
        font-family: 'Wix Madefor Display', sans-serif;
        font-size: 16px;
        font-weight: 600;
        color: #001350;
        margin-bottom: 10px;
        padding-bottom: 6px;
        border-bottom: 2px solid #F1F5F9;
    }
    .signal-card ul {
        padding-left: 18px;
        margin: 0;
    }
    .signal-card li {
        margin-bottom: 8px;
        font-size: 13.8px !important;
        line-height: 1.45 !important;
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
        padding: 20px 26px;
        border-radius: 12px;
        margin-top: 40px;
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
# GEMINI STRUCTURED ASSESSMENT (CRISP EXECUTIVE OUTPUT + FALLBACK)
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
                    "candidate_score": {"type": "INTEGER"},
                    "jd_benchmark": {"type": "INTEGER"},
                    "signal": {"type": "STRING"},
                },
                "required": ["pillar", "candidate_score", "jd_benchmark", "signal"],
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
INTERVIEW TRANSCRIPT / NOTES:
{transcript_text[:18000]}
"""

    prompt = f"""
You are the Netritva.AI Candidate Intelligence Engine—an executive search advisor.
Evaluate the Candidate CV{" and Interview Transcript" if transcript_text.strip() else ""} against the Job Description.

STRICT BREVITY & VISUAL CLARITY RULES (NO WALLS OF TEXT):
1. `executive_summary`: Maximum 2 crisp sentences (under 45 words total). State current scale/pedigree and the single biggest fit vs. gap takeaway.
2. `competencies`: Evaluate these exact 5 pillars with differentiated scores (0-100) so strengths and gaps clearly contrast:
   - "Domain Depth"
   - "Commercial Acumen"
   - "Stakeholder Influence"
   - "Execution & Change"
   - "Role Scope Fit"
   For each pillar:
   - `candidate_score`: realistic score (e.g., 55 to 95—do not cluster all scores around 85).
   - `jd_benchmark`: target threshold required by this specific JD (typically 75 to 90).
   - `signal`: ONE crisp phrase (maximum 11 words) citing concrete proof or gap.
3. `key_strengths`: Exactly 3 bullets, maximum 14 words each.
4. `gaps_and_risks`: Exactly 3 bullets, maximum 14 words each.
5. `interview_questions`: Exactly 3 sharp panel questions, maximum 18 words each.
6. If the CV is anonymized, set `candidate_name` to "Candidate (Anonymized)".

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
# 5-AXIS EXECUTIVE RADAR CHART (CANDIDATE VS. JD BENCHMARK)
# ---------------------------------------------------------------------------
def build_radar_chart(competencies: list) -> bytes:
    labels = [c["pillar"] for c in competencies]
    cand_scores = [c["candidate_score"] for c in competencies]
    bench_scores = [c["jd_benchmark"] for c in competencies]

    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]
    cand_plot = cand_scores + cand_scores[:1]
    bench_plot = bench_scores + bench_scores[:1]

    fig, ax = plt.subplots(figsize=(5.0, 4.2), dpi=200, subplot_kw=dict(polar=True))
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FAFBFD")

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_ylim(0, 105)
    ax.set_yticks([25, 50, 75, 100])
    ax.set_yticklabels(["25", "50", "75", "100"], fontsize=7, color="#94A3B8")
    ax.yaxis.grid(True, color="#E2E8F0", linestyle="-", linewidth=0.8)
    ax.xaxis.grid(True, color="#E2E8F0", linestyle="-", linewidth=0.8)
    ax.spines["polar"].set_color("#CBD5E1")

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=8.5, fontweight="bold", color="#000209")
    ax.tick_params(axis="x", pad=12)

    # JD Benchmark polygon (#001350 dashed)
    ax.plot(
        angles,
        bench_plot,
        color="#001350",
        linewidth=1.6,
        linestyle="--",
        label="JD Benchmark",
    )
    ax.fill(angles, bench_plot, color="#001350", alpha=0.06)

    # Candidate Score polygon (#FF5D00 solid)
    ax.plot(
        angles,
        cand_plot,
        color="#FF5D00",
        linewidth=2.3,
        marker="o",
        markersize=5.5,
        label="Candidate Fit",
    )
    ax.fill(angles, cand_plot, color="#FF5D00", alpha=0.20)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, -0.10),
        ncol=2,
        frameon=False,
        fontsize=8.5,
    )

    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# SINGLE-PAGE BRANDED EXECUTIVE PDF (#001350 + #FF5D00 + #000209)
# ---------------------------------------------------------------------------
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
        self.rect(12, 9, 10, 10, style="F")
        self.set_fill_color(255, 93, 0)
        self.rect(19.5, 16.5, 1.6, 1.6, style="F")

        self.set_xy(12, 10)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(255, 255, 255)
        self.cell(10, 8, "N", align="C")

        self.set_xy(25, 9.2)
        self.set_font("Helvetica", "B", 13)
        self.set_text_color(0, 2, 9)
        self.cell(28, 5.5, "NETRITVA", ln=0)
        self.set_text_color(255, 93, 0)
        self.cell(11, 5.5, ".AI", ln=1)

        self.set_xy(25, 14.8)
        self.set_font("Helvetica", "", 7.2)
        self.set_text_color(71, 85, 105)
        self.cell(110, 4, "CANDIDATE INTELLIGENCE BRIEF  |  CHARU ASTHANA", ln=1)

        self.set_draw_color(226, 232, 240)
        self.line(12, 21.5, 198, 21.5)

    def footer(self):
        self.set_y(-12)
        self.set_fill_color(0, 19, 80)
        self.rect(12, self.get_y(), 186, 7.5, style="F")
        self.set_font("Helvetica", "", 7.5)
        self.set_text_color(255, 255, 255)
        date_str = datetime.now().strftime("%d %b %Y")
        self.cell(
            0,
            7.5,
            f"Netritva.AI  |  charuasthana.com  |  {date_str}  |  Confidential Executive Brief",
            align="C",
        )


def generate_pdf_report(result: dict, chart_bytes: bytes, has_transcript: bool = False) -> bytes:
    pdf = NetritvaPDF()
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    # Candidate Header Banner
    pdf.set_fill_color(245, 247, 252)
    pdf.set_draw_color(226, 232, 240)
    pdf.rect(12, 24.5, 186, 18, style="DF")

    pdf.set_xy(16, 26.5)
    pdf.set_font("Helvetica", "B", 12.5)
    pdf.set_text_color(0, 2, 9)
    pdf.cell(132, 6, clean_pdf_text(result["candidate_name"]), ln=0)

    pdf.set_xy(154, 26.5)
    pdf.set_fill_color(255, 93, 0)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.cell(40, 7, f"MATCH: {result['overall_match_score']}%", align="C", fill=True, ln=1)

    basis_label = "CV + Interview" if has_transcript else "CV vs. JD"
    pdf.set_xy(16, 33.8)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(0, 19, 80)
    pdf.cell(
        176,
        5.5,
        clean_pdf_text(
            f"Role: {result['target_role']}   |   Verdict: {result['verdict']}   |   Basis: {basis_label}"
        ),
        ln=1,
    )

    # Executive Takeaway (Compact Box)
    pdf.set_xy(12, 45.5)
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(0, 19, 80)
    pdf.cell(0, 5, "EXECUTIVE TAKEAWAY", ln=1)
    pdf.set_x(12)
    pdf.set_font("Helvetica", "", 8.8)
    pdf.set_text_color(0, 2, 9)
    pdf.multi_cell(186, 4.3, clean_pdf_text(result["executive_summary"]))

    # Visual Radar Chart (Left) + Competency Table (Right)
    row_y = pdf.get_y() + 3
    chart_stream = io.BytesIO(chart_bytes)
    pdf.image(chart_stream, x=12, y=row_y, w=78)

    table_x = 93
    pdf.set_xy(table_x, row_y)
    pdf.set_fill_color(0, 19, 80)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 8)
    pdf.cell(36, 6, "  Pillar", fill=True)
    pdf.cell(18, 6, "Score", align="C", fill=True)
    pdf.cell(51, 6, "  Key Signal", fill=True, ln=1)

    curr_y = row_y + 6
    for idx, comp in enumerate(result["competencies"]):
        fill_bg = idx % 2 == 1
        pdf.set_fill_color(248, 250, 252) if fill_bg else pdf.set_fill_color(255, 255, 255)
        pdf.set_xy(table_x, curr_y)
        pdf.set_font("Helvetica", "B", 7.8)
        pdf.set_text_color(0, 2, 9)
        pdf.cell(36, 10.5, clean_pdf_text(f"  {comp['pillar']}"), border="B", fill=True)

        score_str = f"{comp['candidate_score']}/{comp['jd_benchmark']}"
        if comp["candidate_score"] >= comp["jd_benchmark"]:
            pdf.set_text_color(255, 93, 0)
        else:
            pdf.set_text_color(0, 19, 80)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(18, 10.5, score_str, align="C", border="B", fill=True)

        pdf.set_font("Helvetica", "", 7.5)
        pdf.set_text_color(0, 2, 9)
        sig = clean_pdf_text(comp["signal"])[:62]
        pdf.cell(51, 10.5, f"  {sig}", border="B", fill=True, ln=1)
        curr_y += 10.5

    # Bottom Section: Strengths, Risks & Probes
    sec_y = max(row_y + 66, curr_y + 4)
    pdf.set_y(sec_y)

    def write_compact_block(title: str, items: list):
        pdf.set_x(12)
        pdf.set_font("Helvetica", "B", 9.5)
        pdf.set_text_color(0, 19, 80)
        pdf.cell(186, 5.5, title, ln=1)
        pdf.set_font("Helvetica", "", 8.4)
        pdf.set_text_color(0, 2, 9)
        for item in items[:3]:
            pdf.set_x(14)
            pdf.multi_cell(184, 4.2, clean_pdf_text(f"-  {item}"))
        pdf.ln(2)

    write_compact_block("KEY ALIGNED STRENGTHS", result["key_strengths"])
    write_compact_block("GAPS & DILIGENCE RISKS", result["gaps_and_risks"])
    write_compact_block("PANEL INTERVIEW PROBES", result["interview_questions"])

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
        height=180,
        placeholder="Paste role mandate, scope, and key requirements...",
    )

with col2:
    st.subheader("2. Candidate Profile / CV")
    cv_file = st.file_uploader("Upload Candidate CV (PDF or DOCX)", type=["pdf", "docx"], key="cv_up")
    cv_paste = st.text_area(
        "Or paste Candidate CV / Executive Bio",
        height=180,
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
            height=130,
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
            with st.spinner("Synthesizing leadership signals and generating executive brief..."):
                try:
                    assessment = run_gemini_assessment(
                        api_key, jd_content, cv_content, transcript_content
                    )
                    has_tr = bool(transcript_content.strip())
                    chart_png = build_radar_chart(assessment["competencies"])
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
            label="Download 1-Page Executive Brief",
            data=st.session_state["pdf_bytes"],
            file_name=f"Netritva_Brief_{safe_slug}.pdf",
            mime="application/pdf",
        )

    st.markdown(f'<div class="exec-summary-card">{res["executive_summary"]}</div>', unsafe_allow_html=True)

    # Row 1: Radar Chart + Compact Competency Table
    vis_l, vis_r = st.columns([1, 1.35], gap="large")
    with vis_l:
        st.subheader("Fit vs. JD Benchmark")
        st.image(st.session_state["chart_png"], use_container_width=True)

    with vis_r:
        st.subheader("Pillar Breakdown")
        rows_html = ""
        for comp in res["competencies"]:
            c_score = comp["candidate_score"]
            b_score = comp["jd_benchmark"]
            badge_cls = "score-high" if c_score >= b_score else "score-mid"
            rows_html += (
                f"<tr>"
                f"<td><strong>{comp['pillar']}</strong></td>"
                f"<td><span class='score-badge {badge_cls}'>{c_score} / {b_score}</span></td>"
                f"<td>{comp['signal']}</td>"
                f"</tr>"
            )
        st.markdown(
            f"""
            <table class="score-table">
                <thead>
                    <tr>
                        <th>Leadership Pillar</th>
                        <th>Fit / Target</th>
                        <th>Evidence Signal</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Row 2: 3-Column Scannable Signal Grid
    s1, s2, s3 = st.columns(3, gap="medium")
    with s1:
        items_html = "".join(f"<li>{x}</li>" for x in res["key_strengths"][:3])
        st.markdown(
            f'<div class="signal-card"><div class="signal-title">Aligned Strengths</div><ul>{items_html}</ul></div>',
            unsafe_allow_html=True,
        )
    with s2:
        items_html = "".join(f"<li>{x}</li>" for x in res["gaps_and_risks"][:3])
        st.markdown(
            f'<div class="signal-card"><div class="signal-title">Gaps &amp; Risks</div><ul>{items_html}</ul></div>',
            unsafe_allow_html=True,
        )
    with s3:
        items_html = "".join(f"<li>{x}</li>" for x in res["interview_questions"][:3])
        st.markdown(
            f'<div class="signal-card"><div class="signal-title">Panel Interview Probes</div><ul>{items_html}</ul></div>',
            unsafe_allow_html=True,
        )

st.markdown(
    """
    <div class="netritva-footer">
        <div><strong>NETRITVA.AI</strong> &mdash; Candidate Intelligence Engine</div>
        <div>Built by Charu Asthana &bull; <a href="https://www.charuasthana.com/" target="_blank">charuasthana.com</a></div>
    </div>
    """,
    unsafe_allow_html=True,
)
