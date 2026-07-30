# Netritva.AI

An AI operating system for executive search consultants — covering the full lifecycle of a leadership hiring mandate, from job description to placement.

This README is written for the product owner, not just developers. If you're not a coder, start here, then read `docs/ARCHITECTURE.md`.

## What's in this folder

| Path | What it is | Do you ever need to touch it? |
|---|---|---|
| `NetritvaAI_Blueprint_Infographic.pdf` | The original product spec — 9 modules, tech stack, data policy, roadmap | Reference only |
| `netritva_jd_intelligence_engine.html` | The original Module 1 prototype (calls Claude directly from the browser) | Kept for history — see `frontend-reference/` for the copy we build from |
| `docs/` | Plain-language explanations: architecture, setup steps, WeWeb screen spec | Read these first |
| `supabase/` | The database schema and security rules | Only if you're changing what data we store |
| `ai-service/` | The Python service that talks to Claude (the "AI brain") | Only if you're changing how AI analysis works |
| `automation/n8n/` | The workflow that enforces the 90-day candidate deletion policy | Only if you're changing that policy |
| `frontend-reference/` | The working prototype, kept as a live reference while the real screens are built in WeWeb | Reference only |

## The four pieces of the stack, in one sentence each

1. **Supabase** — the database, login system, and file storage. Every mandate, candidate, and client record lives here.
2. **LangGraph (Python service, in `ai-service/`)** — the AI brain. Takes a job description (soon: a CV, a market-mapping request) and runs it through Claude with the right instructions.
3. **n8n** — automation. Runs the 90-day candidate-deletion policy on a schedule, without anyone having to remember to do it manually.
4. **WeWeb** — the actual screens a consultant clicks through. Built visually in WeWeb's own editor, not as files in this repo — it connects to Supabase and to the AI service.

## Where to go next

- New to the project or want the big picture? → `docs/ARCHITECTURE.md`
- Setting up your accounts (Supabase, Anthropic, n8n, WeWeb)? → `docs/PHASE1_SETUP_GUIDE.md`
- Building the Module 1 screen in WeWeb? → `docs/WEWEB_SCREEN_SPEC.md`
