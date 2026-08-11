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
Respond ONLY with valid JSON, no preamble, no markdown fences, matching exactly this schema:
{
  "candidate_name": string (best guess from the CV; "Unknown" if it genuinely cannot be determined),
  "jd_match_percent": number (0-100, your best-judgment overall fit against this specific role),
  "confidence": "High" | "Medium" | "Low" (your confidence in this assessment given how much detail the CV and JD actually provide),
  "leadership_indicators": string[] (3-6 short phrases citing concrete evidence of leadership scope from the CV — team size led, P&L/budget owned, org scale, board exposure, etc.),
  "competency_match": string[] (3-6 short phrases: competencies the JD calls for that this candidate clearly demonstrates),
  "competency_gaps": string[] (0-4 short phrases: competencies the JD calls for that are not clearly evidenced in the CV — empty array if none),
  "strengths": string[] (3-5 short phrases on what makes this candidate stand out for this specific role),
  "risks": string[] (2-4 short phrases a consultant should probe at interview — vague tenure, unexplained gaps, scale mismatch, over/under-qualification, etc.),
  "executive_summary": string (2-3 sentence narrative assessment, written the way a search consultant would present this candidate to a client)
}
Keep every bullet phrase concise (under 14 words). Base every claim on what the CV and JD actually contain — do not invent specifics, but do apply reasonable executive-search judgment to reach jd_match_percent and the executive_summary."""


class CandidateIntelligenceState(TypedDict):
    jd_text: str
    candidate_text: str
    result: dict


def _assess(state: CandidateIntelligenceState) -> CandidateIntelligenceState:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        # Long, detailed CVs (senior candidates especially) need real room —
        # a limit that's too tight truncates the response mid-JSON, which
        # used to crash with an unhandled JSON parse error.
        max_tokens=3000,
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
