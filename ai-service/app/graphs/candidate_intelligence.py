"""Module 2: Candidate Intelligence Engine.

Compares a candidate's CV/resume/bio against a job description and
produces a structured assessment: how well they match, evidence of
leadership scope, which competencies they demonstrate versus where the
gaps are, standout strengths, risks worth probing at interview, and a
short executive summary written the way a search consultant would frame
it to a client.

Same one-node LangGraph pattern as Module 1's jd_intelligence graph —
kept as a graph (not a bare API call) so later steps (e.g. a second pass,
a Supabase lookup) can extend it without restructuring.
"""
from __future__ import annotations

import json
from typing import TypedDict

import anthropic

from app.config import settings

SYSTEM_PROMPT = """You are the Candidate Intelligence Engine inside Netritva.AI, an AI operating system for executive search consultants.
Given a job description and a candidate's CV/resume/bio, assess how well the candidate fits the role, the way a senior executive search consultant would.

Ground every claim in what the CV and JD actually say. Where the CV genuinely does not provide enough evidence to judge something, say so explicitly (classification "insufficient_evidence") rather than guessing — this is a real, valid, and expected answer, not a failure. Never infer or estimate a candidate's age — only report it if the CV states it verbatim, and never let it affect any score.

Respond ONLY with valid JSON, no preamble, no markdown fences, matching exactly this schema:
{
  "candidate_name": string (best guess from the CV; "Unknown" if it genuinely cannot be determined),
  "age": string or null (ONLY if the CV explicitly states an age or date of birth; null otherwise — never infer),

  "mandate_fit": {
    "functional_fit_percent": number (0-100, how well the candidate's functional background matches the role),
    "industry_fit_percent": number (0-100, how well their industry background matches),
    "scale_fit_percent": number (0-100, how well the scale of what they've run — revenue, team size, org size — matches the mandate's scale),
    "leadership_fit_percent": number (0-100, how well their leadership level/scope matches what's required),
    "overall_match_percent": number (0-100, your overall judgment — should be consistent with, but need not be a simple average of, the four sub-scores above)
  },

  "confidence": "High" | "Medium" | "Low" (your confidence in this whole assessment given how much detail the CV and JD actually provide),

  "leadership_indicators": string[] (3-6 short phrases citing concrete evidence of leadership scope from the CV — team size led, P&L/budget owned, org scale, board exposure, etc.),

  "competency_assessment": [
    {
      "competency": string (a specific skill/requirement drawn from the JD),
      "classification": "confirmed_match" | "partial_fit" | "confirmed_gap" | "insufficient_evidence",
      "evidence": string (cite the specific CV content behind this classification, or state plainly what's missing — under 20 words)
    }
    ... (cover 6-10 of the JD's most important requirements)
  ],

  "career_stability": {
    "average_tenure_years": number or null (average years per role, computed from the CV's own dates; null if dates aren't clear enough to compute),
    "job_changes_last_5_years": number or null (count of role changes in the last 5 years; null if not determinable),
    "assessment": string (one short sentence characterizing the pattern — e.g. "Stable tenure, no red flags" or "Frequent moves early career, stabilized since 2018")
  },

  "track_record_of_delivery": string[] (3-5 short phrases citing specific, evidenced achievements from the CV — quantified where the CV provides numbers),

  "strengths": string[] (3-5 short phrases on what makes this candidate stand out for this specific role),

  "interview_probes": string[] (3-5 targeted interview questions, each one derived from a specific "partial_fit" or "insufficient_evidence" item above — phrase as an actual question to ask),

  "leadership_competency_radar": {
    "strategic_thinking": number (0-10),
    "financial_acumen": number (0-10),
    "execution_excellence": number (0-10),
    "people_leadership": number (0-10),
    "stakeholder_influence": number (0-10),
    "change_leadership": number (0-10),
    "commercial_orientation": number (0-10)
  },

  "executive_summary": string (2-3 sentence narrative assessment, written the way a search consultant would present this candidate to a client)
}
Keep every bullet phrase concise. Do not invent specifics the CV doesn't support, but do apply reasonable executive-search judgment to reach the numeric scores and the executive_summary."""


class CandidateIntelligenceState(TypedDict):
    jd_text: str
    candidate_text: str
    result: dict


def _assess(state: CandidateIntelligenceState) -> CandidateIntelligenceState:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        # The redesigned schema (per-competency evidence across up to 10
        # items, radar scores, career stability, interview probes) is
        # meaningfully more verbose than before. 4500 still truncated on a
        # detailed real CV — sized well above what's been observed needed,
        # since output length varies between calls even for similar input.
        max_tokens=8000,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Job description:\n\n{state['jd_text']}\n\n"
                    f"---\n\nCandidate CV/resume/bio:\n\n{state['candidate_text']}"
                ),
            }
        ],
    )

    text_block = next((block for block in response.content if block.type == "text"), None)
    if text_block is None:
        raise ValueError("Claude returned no text content.")

    cleaned = text_block.text.replace("```json", "").replace("```", "").strip()
    try:
        state["result"] = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Claude's response could not be parsed as valid JSON — it may have been "
            "cut off. This is usually transient; try again."
        ) from exc
    return state


_compiled_graph = None


def _build_graph():
    from langgraph.graph import END, START, StateGraph

    graph = StateGraph(CandidateIntelligenceState)
    graph.add_node("assess", _assess)
    graph.add_edge(START, "assess")
    graph.add_edge("assess", END)
    return graph.compile()


def run_candidate_intelligence(jd_text: str, candidate_text: str) -> dict:
    """Runs the Candidate Intelligence graph and returns the assessment dict."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build_graph()

    final_state = _compiled_graph.invoke(
        {"jd_text": jd_text, "candidate_text": candidate_text, "result": {}}
    )
    return final_state["result"]
