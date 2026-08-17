# Module 2 Redesign — Scoring Schema, Mandate Integration & Report Spec

Consolidates a long design discussion into one reference. Three separate pieces of work, meant to be built in this order since each depends on the last.

## Why this exists

The original Candidate Intelligence output (`jd_match_percent`, flat `competency_match`/`competency_gaps` lists) worked, but a client-facing report design surfaced two real problems worth fixing before building more on top of it:

1. **Some claims a report design might want (culture fit, retention prediction, candidate age-as-a-factor) aren't things a CV actually supports.** An AI asserting them anyway is fabrication dressed up as confidence — a real credibility risk the first time someone questions a claim.
2. **The existing schema is a black box.** A single 82% and a flat gap list don't show *why* — which erodes trust compared to a report that cites its own evidence.

The fixes for both turned out to be the same discipline: **only claim what's grounded in an actual document, and show your work.**

## Part 1 — Redesigned scoring schema

Replaces `AnalyzeCandidateTextRequest`/`CandidateAnalysisResponse` in `ai-service/`. Implementation note: this is meaningfully more verbose output than before (evidence strings per dimension) — size `max_tokens` generously from the start. We already hit one real truncation bug from underestimating this once; don't repeat it.

```jsonc
{
  "candidate_name": string,
  // Only populated if the CV explicitly states it — never inferred.
  // Display-only context; must never influence mandate_fit or any score.
  "age": string | null,

  // Replaces the single jd_match_percent with a decomposed breakdown —
  // shows *where* the match comes from, not just a black-box number.
  "mandate_fit": {
    "functional_fit_percent": number,
    "industry_fit_percent": number,
    "scale_fit_percent": number,
    "leadership_fit_percent": number,
    "overall_match_percent": number
  },

  "confidence": "High" | "Medium" | "Low",

  "leadership_indicators": string[],

  // Replaces flat competency_match/competency_gaps. Every dimension gets
  // a classification AND the CV evidence behind it — "insufficient_evidence"
  // is a real, valid answer, not a forced binary match/gap call.
  "competency_assessment": [
    {
      "competency": string,
      "classification": "confirmed_match" | "partial_fit" | "confirmed_gap" | "insufficient_evidence",
      "evidence": string  // cites the specific CV content, or notes what's missing
    }
  ],

  // Replaces "Retention Risk" (a prediction the CV can't support) with an
  // observable historical pattern computed from the CV's own dates.
  "career_stability": {
    "average_tenure_years": number | null,
    "job_changes_last_5_years": number | null,
    "assessment": string  // e.g. "Stable pattern, no red flags" / "Frequent early moves, stabilized since 2018"
  },

  // Replaces "Execution Risk" (also a prediction) with grounded evidence
  // of past delivery.
  "track_record_of_delivery": string[],

  "strengths": string[],

  // Derived from any "partial_fit" / "insufficient_evidence" items in
  // competency_assessment, turned into targeted questions. The report's
  // "Information to Validate" list is just a different rendering of these
  // same gap entries — not a separate AI-generated field.
  "interview_probes": string[],

  // Fixed 7-axis framework — locked list, always these seven, always in
  // this order, so the radar chart and any future benchmark comparison
  // stay consistent across candidates:
  // Strategic Thinking, Financial Acumen, Execution Excellence,
  // People Leadership, Stakeholder Influence, Change Leadership,
  // Commercial Orientation
  "leadership_competency_radar": {
    "strategic_thinking": number,       // 0-10
    "financial_acumen": number,
    "execution_excellence": number,
    "people_leadership": number,
    "stakeholder_influence": number,
    "change_leadership": number,
    "commercial_orientation": number
  },

  "executive_summary": string
}
```

**Explicitly out of this schema — consultant-entered, not AI-extracted:** Notice Period and Role Readiness. CVs essentially never state notice period; this is something the consultant knows from direct conversation with the candidate, not something to guess from a document.

**Radar benchmark reference:** the report's "vs. High Performer Benchmark" line ships as a flat generic reference (8/10 across all seven axes) — explicitly labeled as a general reference point, not a real statistical benchmark. A true role/function-specific benchmark needs actual comparative data that doesn't exist yet.

**Culture fit is intentionally not in this schema.** It only appears via a separate, optional path:

```jsonc
// Only produced when a psychometric/behavioral assessment file is
// separately uploaded alongside the CV. Omitted entirely otherwise —
// never fabricated from CV text alone.
{
  "culture_fit_assessment": {
    "source": string,   // e.g. "Hogan Personality Inventory summary"
    "summary": string   // Claude's own-terms reading of the actual assessment content
  }
}
```

V1 of this: Claude reads whatever assessment file is uploaded and summarizes it in its own words, rather than forcing every provider's framework (Hogan, DISC, OPQ32, Big Five, etc.) into one fixed taxonomy — that normalization is real work worth doing later, once there's a sense of which providers actually show up in practice.

## Part 2 — Mandate integration

The prerequisite for everything else (report header fields, candidate comparison). Right now Module 1's JD analysis is never saved, and Module 2 always requires re-pasting the JD by hand.

1. **"Save as Mandate" on the JD Intelligence page** — after an analysis, a button that inserts a row into the existing `mandates` table (`role_title`, `jd_raw_text`, `jd_summary`), scoped to the logged-in user's firm via the RLS policies already in place from Phase 1.
2. **"Select Mandate" on the Candidate Intelligence page** — a dropdown listing the firm's saved mandates; choosing one pre-fills the JD text from that mandate's `jd_raw_text`. Free-text paste stays available as a fallback for standalone use.
3. **Persist candidates, not just analyses** — currently no candidate ever gets written to the `candidates` table. Saving a candidate (CV + parsed profile) and writing the analysis into `mandate_candidates` (already schema'd in Phase 1: `mandate_id`, `candidate_id`, `match_score`, `ai_analysis`) is what makes a mandate's candidate pipeline — and later, comparison — possible at all.

## Part 3 — Report (Module 8-lite)

Treat as the first real build of blueprint Module 8 ("Report Builder"), not a Module 2 feature — same underlying analysis data, but a separate "Generate Report" step producing a polished, exportable one-pager, decoupled from the working screen (which stays fast and simple).

**In the report, well-grounded and worth building now:**
- Candidate name, title, company, age (if CV-stated), experience, location
- Overall Recommendation band (Strong Hire / Hire / Consider / Pass), derived from `mandate_fit.overall_match_percent`
- Mandate Fit Breakdown (the four sub-scores)
- Leadership competency radar — needs a fixed 7-axis framework defined and prompted for consistently
- Evidence-Based Highlights, Strengths, Career Stability, Track Record of Delivery
- Professional Journey Timeline (from CV work history)
- Executive Snapshot stats — show "not specified" rather than force a number the CV doesn't give
- Interview Focus Areas
- Next Steps checklist — templated by recommendation band, no AI needed

**Conditional:**
- Culture Fit section — only when a psychometric assessment was uploaded
- Mandate name / Client name in the header — needs Part 2 done first

**Explicitly left out (confirmed):**
- Candidate photo — no reliable extraction, and many search practices deliberately avoid early photo exposure to reduce evaluation bias anyway
- Candidate gender — a protected characteristic in hiring discrimination law more broadly than age; no reason to surface it on an assessment report
- Competency radar "vs Success Profile Benchmark" line as a *real statistical comparison* — shipping instead as a flat generic reference line (see Part 1)

**Build note:** the radar chart, gauges, and timeline aren't native WeWeb elements — needs an embedded charting approach. Turning the report into an actual downloadable PDF is separate infrastructure from anything built so far (no PDF-generation piece exists yet).

## Part 4 — Candidate Comparison (later, not in this pass)

Depends entirely on Part 2 (mandate integration) being live — you need multiple candidates actually saved against the same mandate before there's anything to compare.

- **V1**: a plain WeWeb table laying 2-5 already-computed `mandate_candidates.ai_analysis` rows side by side. No new AI work.
- **V2** (only if V1 sees real usage): a new endpoint that reads all N analyses + the JD and writes a comparative narrative. New prompt, new schema.

## Build order

1. Redesigned scoring schema (Part 1) — backend + WeWeb display update, same page that exists today
2. Mandate integration (Part 2) — prerequisite for everything after this
3. Report generation (Part 3) — new capability, first Module 8 build
4. Candidate Comparison (Part 4) — later, only once Part 2 has real data behind it
