# Architecture — how the four pieces fit together

Written for a non-technical reader. If a term isn't obvious, check the Glossary at the bottom.

## The one-paragraph version

A consultant does everything inside screens built in **WeWeb**. Ordinary actions (view a mandate, add a client, see the candidate pipeline) go straight to **Supabase**, which is the database. Anything that needs AI (analyze a JD, later: score a candidate, map a market) goes to the **AI service**, a small Python program that is the *only* thing in the whole system allowed to talk to Claude. **n8n** runs quietly in the background on its own clock, enforcing the 90-day candidate-deletion policy without anyone having to remember it.

## Diagram

```
                     reads / writes ordinary data
   ┌───────────┐ ─────────────────────────────────▶ ┌─────────────┐
   │  WeWeb    │                                     │  Supabase   │
   │ (screens  │ ◀───────────────────────────────── │ (database,  │
   │consultants│              data comes back         │ login,files)│
   │  use)     │                                     └──────┬──────┘
   └─────┬─────┘                                            │
         │  "analyze this JD"                    service_role key
         ▼                                                   │
   ┌───────────┐         calls Claude API          ┌────────▼────────┐
   │AI Service │ ─────────────────────────────────▶ │     Claude      │
   │(LangGraph,│ ◀───────────────────────────────── │   (Anthropic)   │
   │  Python)  │      structured JSON result          └─────────────────┘
   └─────┬─────┘
         │ saves result into mandates.jd_summary
         ▼
   ┌───────────┐
   │ Supabase  │ ◀── daily: warn about + delete expired candidates
   └─────┬─────┘
         │ service_role key
   ┌─────┴─────┐
   │    n8n    │  (runs on its own schedule, no human involved)
   └───────────┘
```

## Why the AI call had to move out of the browser

The original prototype (`frontend-reference/jd_intelligence_prototype.html`) called Claude directly from JavaScript running in your browser. That only works inside a sandboxed preview — a real, public version of that page would have to either embed the Claude API key in the page's source code (anyone could open dev tools and steal it within minutes) or fail outright. The **AI service** exists specifically to fix this: the API key lives only in a `.env` file on the server, is never sent to a browser, and every module from here on calls this service instead of calling Claude directly.

## Why one shared database instead of one per client firm

Every table that holds a search firm's data (`clients`, `mandates`, `candidates`, etc.) has a `firm_id` column, and Postgres itself (the database engine underneath Supabase) is configured to refuse any query that tries to read or write a row belonging to a different firm. This is called **Row-Level Security (RLS)** — see `supabase/migrations/0002_rls_policies.sql`. Practically: if Firm A's consultant is logged in, every query they run — even a broken or malicious one — physically cannot return Firm B's candidates. This gets you the same privacy guarantee as separate databases per client, at a fraction of the cost and complexity, which is why it's the standard approach for this kind of SaaS product. Dedicated infrastructure per client only becomes worth it later if a specific enterprise client contractually requires it.

## What "90-day retention" actually means here

Every candidate record gets an `auto_delete_at` timestamp the moment it's created (90 days out). Nothing deletes itself automatically inside the database — the **n8n workflow** (`automation/n8n/candidate_retention_check.json`) runs once a day and does three things: (1) finds candidates within 7 days of their limit and emails a warning so a consultant can download anything they still need, (2) calls a database function, `expire_candidates()`, that permanently deletes anything already past its 90 days, and (3) leaves a record in `audit_logs` that a deletion happened — without keeping the personal data itself, so the audit trail doesn't quietly defeat the point of deleting it.

A consultant can also delete a candidate manually at any time — that's just an ordinary delete, allowed by the same RLS policy that lets them manage their own firm's data.

## Glossary

- **Tenant / firm**: one subscribing search firm using the platform. Their data is isolated from every other firm's.
- **RLS (Row-Level Security)**: a Postgres feature that filters every query down to only the rows you're allowed to see, enforced by the database itself.
- **service_role key**: a Supabase credential that *bypasses* RLS entirely — meant only for trusted backend code (the AI service, n8n), never for anything running in a browser or WeWeb.
- **RPC**: "remote procedure call" — Supabase's way of letting trusted backend code call a specific database function (like `expire_candidates()`) over the network instead of running raw SQL.
- **Edge case worth knowing**: if the AI service's Supabase credentials aren't configured yet, JD analysis still works and still returns a result — it just won't be saved onto a mandate automatically until that's wired up (see the setup guide).
