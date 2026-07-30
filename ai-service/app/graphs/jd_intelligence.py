"""Module 1: JD Intelligence Engine.

Ported from the browser prototype (`frontend-reference/jd_intelligence_prototype.html`)
— same system prompt, same output schema, proven to work. The only real
change is *where* it runs: here, server-side, where the Claude API key can
stay secret.

Built as a (currently one-node) LangGraph graph rather than a bare API call
so that later modules — candidate matching, market mapping, and the rest of
the blueprint's 9 modules — can extend this same service with additional
graph nodes (e.g. a validation step, a second Claude pass, a Supabase
lookup) instead of starting from scratch.
"""
from __future__ import annotations

import json
from typing import TypedDict

import anthropic

from app.config import settings

SYSTEM_PROMPT = """You are the JD Intelligence Engine inside Netritva.AI, an AI operating system for executive search consultants.
Given a raw job description, extract a structured "Executive JD Summary" for a senior/CXO-level search mandate.
Respond ONLY with valid JSON, no preamble, no markdown fences, matching exactly this schema:
{
  "role_title": string,
  "level_read": string (e.g. "CXO / C-1", "VP / Function Head" — your best read of seniority),
  "confidence": "High" | "Medium" | "Low" (your confidence that the JD gives enough signal to search against),
  "core_competencies": string[] (5-8 short phrases, most critical first),
  "experience_requirements": string[] (3-6 short bullet phrases on years/domain/scope expected),
  "key_responsibilities": string[] (4-7 short bullet phrases, distilled not copied verbatim),
  "ideal_candidate_persona": string (2-3 sentence narrative describing the kind of person/background who fits this, written the way an executive search consultant would describe it to a client),
  "missing_or_undefined": string[] (2-5 things a real search consultant would flag as dangerously vague or missing from this JD before starting a search — e.g. no comp band, no reporting clarity, no success metrics, vague scope)
}
Keep every bullet phrase concise (under 12 words). Do not invent specifics the JD doesn't support, but do apply reasonable executive-search judgment to fill in "level_read" and "ideal_candidate_persona"."""


class JDIntelligenceState(TypedDict):
    jd_text: str
    result: dict


def _extract(state: JDIntelligenceState) -> JDIntelligenceState:
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    response = client.messages.create(
        model=settings.anthropic_model,
        max_tokens=1000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Job description:\n\n{state['jd_text']}"}],
    )

    text_block = next((block for block in response.content if block.type == "text"), None)
    if text_block is None:
        raise ValueError("Claude returned no text content.")

    cleaned = text_block.text.replace("```json", "").replace("```", "").strip()
    state["result"] = json.loads(cleaned)
    return state


_compiled_graph = None


def _build_graph():
    from langgraph.graph import END, START, StateGraph

    graph = StateGraph(JDIntelligenceState)
    graph.add_node("extract", _extract)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", END)
    return graph.compile()


def run_jd_intelligence(jd_text: str) -> dict:
    """Runs the JD Intelligence graph and returns the Executive JD Summary dict."""
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = _build_graph()

    final_state = _compiled_graph.invoke({"jd_text": jd_text, "result": {}})
    return final_state["result"]
