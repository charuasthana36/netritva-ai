"""Module 2: Candidate Intelligence Engine.

Compares a candidate's CV/resume/bio against a specific mandate (job
description) and produces a structured, evidence-first assessment —
never a bare "AI score." Every number that can be computed deterministically
(the overall match %, the recommendation band, evidence coverage, career
pattern) IS computed in Python from the model's grounded sub-judgments,
not asked of the LLM directly — this is what keeps the headline numbers
mathematically reconciled and traceable, instead of being a second,
independent guess that can silently disagree with its own parts.

Same one-node LangGraph pattern as Module 1's jd_intelligence graph —
kept as a graph (not a bare API call) so later steps (e.g. a second pass,
a Supabase lookup) can extend it without restructuring.
"""
from __future__ import annotations

import json
from typing import TypedDict

import anthropic

from app.config import settings

# Weights for the deterministic overall match calculation. Functional fit
# and Leadership fit weighted highest since they're the two hardest to
# substitute for; Industry and Scale matter but are more coachable.
MANDATE_FIT_WEIGHTS = {
    "functional_fit_percent": 0.30,
    "industry_fit_percent": 0.20,
    "scale_fit_percent": 0.20,
    "leadership_fit_percent": 0.30,
}

SYSTEM_PROMPT = """You are the Candidate Intelligence Engine inside Netritva.AI, an AI operating system for executive search consultants.
Given a job description (the mandate) and a candidate's CV/resume/bio, produce an evidence-first assessment of fit — the way a senior executive search consultant would, never as a bare, unexplained score.

Ground every claim in what the CV and JD actually say:
- Where the CV genuinely does not provide enough evidence to judge a requirement, classify it "not_evidenced" — this is a real, valid, expected answer, not a failure.
- Only classify something "confirmed_gap" when the CV contains actual evidence CONTRADICTING the requirement (e.g. a role that structurally excludes it, an explicit statement to the contrary) — never use "confirmed_gap" just because a requirement isn't mentioned. Silence is "not_evidenced", not "confirmed_gap".
- Never infer or estimate a candidate's age — only report it if the CV states it verbatim.
- Do not calculate an overall/summary score yourself — that is computed separately from your sub-scores.

Respond ONLY with valid JSON, no preamble, no markdown fences, matching exactly this schema:
{
  "candidate_name": string (best guess from the CV; "Unknown" if it genuinely cannot be determined),
  "age": string or null (ONLY if the CV explicitly states an age or date of birth; null otherwise),

  "mandate_fit": {
    "functional_fit_percent": number (0-100, how well the candidate's functional background matches the role),
    "industry_fit_percent": number (0-100, how well their industry background matches),
    "scale_fit_percent": number (0-100, how well the scale of what they've run — revenue, team size, org size — matches the mandate's scale),
    "leadership_fit_percent": number (0-100, how well their leadership level/scope matches what's required)
  },

  "leadership_indicators": string[] (3-6 short phrases citing concrete evidence of leadership scope from the CV — team size led, P&L/budget owned, org scale, board exposure, etc.),

  "competency_assessment": [
    {
      "requirement": string (a specific requirement drawn directly from the JD — phrase it as the mandate states it, since this doubles as a mandate-vs-candidate comparison),
      "classification": "confirmed_match" | "partial_fit" | "confirmed_gap" | "not_evidenced",
      "evidence": string (cite the specific CV content behind this classification, or state plainly what's missing — under 20 words)
    }
    ... (cover 6-10 of the JD's most important requirements, in the JD's own rough order of importance)
  ],

  "career_stability": {
    "average_tenure_years": number or null (average years per role, computed from the CV's own dates; null if dates aren't clear enough to compute),
    "job_changes_last_5_years": number or null (count of role changes in the last 5 years; null if not determinable),
    "assessment": string (one short sentence characterizing the pattern, grounded in the actual dates — e.g. "Stable tenure, no red flags" or "Frequent moves early career, stabilized since 2018")
  },

  "track_record_of_delivery": string[] (3-5 short phrases, each framed as Action -> Outcome where the CV supports it — e.g. "Strengthened FP&A/MIS -> improved forecast accuracy", not just the action alone),

  "strengths": string[] (3-5 short phrases on what makes this candidate stand out for this specific mandate),

  "interview_probes": [
    {
      "requirement": string (must match one of the "requirement" values from competency_assessment above, specifically one classified "partial_fit" or "not_evidenced")
      "probe": string (an actual, specific interview question that would resolve this gap)
    }
    ... (one probe per partial_fit/not_evidenced item, 3-5 total)
  ],

  "leadership_profile": {
    "strategist": [
      {"dimension": "Strategic Thinking", "level": "Strong" | "Moderate" | "Limited", "evidence": string},
      {"dimension": "Commercial Orientation", "level": "Strong" | "Moderate" | "Limited", "evidence": string},
      {"dimension": "Change Leadership", "level": "Strong" | "Moderate" | "Limited", "evidence": string}
    ],
    "executioner": [
      {"dimension": "Execution Excellence", "level": "Strong" | "Moderate" | "Limited", "evidence": string},
      {"dimension": "Financial Acumen", "level": "Strong" | "Moderate" | "Limited", "evidence": string},
      {"dimension": "People Leadership", "level": "Strong" | "Moderate" | "Limited", "evidence": string},
      {"dimension": "Stakeholder Influence", "level": "Strong" | "Moderate" | "Limited", "evidence": string}
    ]
  },

  "executive_summary": string (2-3 sentence narrative assessment, written the way a search consultant would present this candidate to a client)
}
Keep every bullet phrase concise. Do not invent specifics the CV doesn't support, but do apply reasonable executive-search judgment to reach the qualitative levels and the executive_summary."""


class CandidateIntelligenceState(TypedDict):
    jd_text: str
    candidate_text: str
    result: dict


def _assess(state: CandidateIntelligenceState) -> CandidateIntelligenceState:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        # Per-requirement evidence across up to 10 items, plus the
        # leadership profile's per-dimension evidence, is meaningfully
        # verbose. Sized well above what's been observed needed, since
        # output length varies between calls even for similar input —
        # we've hit real truncation crashes from underestimating this before.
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
        result = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Claude's response could not be parsed as valid JSON — it may have been "
            "cut off. This is usually transient; try again."
        ) from exc

    state["result"] = _add_computed_fields(result)
    return state


def _add_computed_fields(result: dict) -> dict:
    """Adds every field that should be arithmetic, not a second LLM guess:
    the overall match %, the recommendation band, evidence coverage, and
    the career-stability pattern label. Keeping these deterministic is what
    guarantees the headline numbers always reconcile with their own parts."""
    fit = result.get("mandate_fit", {})
    overall = sum(fit.get(key, 0) * weight for key, weight in MANDATE_FIT_WEIGHTS.items())
    fit["overall_match_percent"] = round(overall)
    result["mandate_fit"] = fit

    result["recommendation"] = _recommendation_band(fit["overall_match_percent"])

    assessment = result.get("competency_assessment", [])
    for item in assessment:
        item.setdefault("source", "CV")
    result["competency_assessment"] = assessment
    result["evidence_coverage_percent"], result["evidence_confidence"] = _evidence_coverage(assessment)

    stability = result.get("career_stability", {})
    stability["pattern"] = _career_pattern(
        stability.get("average_tenure_years"), stability.get("job_changes_last_5_years")
    )
    result["career_stability"] = stability

    return result


def _recommendation_band(overall_match_percent: float) -> str:
    if overall_match_percent >= 80:
        return "Strong Match"
    if overall_match_percent >= 65:
        return "Good Match"
    if overall_match_percent >= 50:
        return "Potential Match"
    return "Limited Match"


def _evidence_coverage(assessment: list[dict]) -> tuple[float, str]:
    if not assessment:
        return 0.0, "Low"
    covered = sum(1 for item in assessment if item.get("classification") in ("confirmed_match", "partial_fit"))
    coverage_percent = round((covered / len(assessment)) * 100)
    if coverage_percent >= 70:
        label = "High"
    elif coverage_percent >= 40:
        label = "Medium"
    else:
        label = "Low"
    return coverage_percent, label


def _career_pattern(average_tenure_years, job_changes_last_5_years) -> str:
    if average_tenure_years is None:
        return "Unable to determine"
    changes = job_changes_last_5_years if job_changes_last_5_years is not None else 0
    if average_tenure_years >= 3 and changes <= 2:
        return "Stable"
    if average_tenure_years >= 1.5 and changes <= 4:
        return "Moderate movement"
    return "Frequent movement"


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
