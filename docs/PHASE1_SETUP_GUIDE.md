# Phase 1 Setup Guide

Step-by-step account creation and deployment, written for someone doing this for the first time. Every step says exactly what to click. Wherever a command needs to run, copy it into Terminal exactly as shown.

By the end of this guide you'll have: a Claude API key, a live Supabase database running the schema in `supabase/migrations/`, the AI service running and tested against a real job description, and an n8n account with the retention workflow imported.

A checked-in copy of your progress lives in this repo — nothing here requires you to remember anything between sessions.

## Step 0 — A couple of tools on your Mac

Your Mac's built-in Python (3.9) is too old for the packages this project needs, and you'll also want the Supabase CLI (a small command-line tool that pushes the schema in `supabase/migrations/` up to your real database). The standard way to install both on a Mac is **Homebrew**, a package manager (think "App Store, but for developer tools, run from Terminal").

1. Open **Terminal** (Spotlight search → "Terminal").
2. Install Homebrew:
   ```bash
   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
   ```
   Follow any on-screen instructions it gives you at the end (it sometimes asks you to run one more line to finish setup — it will tell you exactly what to paste).
3. Install a current Python and the Supabase CLI:
   ```bash
   brew install python@3.12 supabase
   ```

## Step 1 — Anthropic (Claude) API key

This is the credential that lets the AI service call Claude. It is a secret — never paste it into WeWeb, never commit it to a public repo, never share it in chat or email.

1. Go to `https://console.anthropic.com/` and sign up / log in.
2. Go to **Settings → API Keys** and create a new key.
3. Copy it somewhere safe for a moment — you'll paste it into a local file in Step 3, not here in chat.

## Step 2 — Create your Supabase project

1. Go to `https://supabase.com/` and sign up / log in.
2. Create a new **Organization** (if you don't have one), then a new **Project** inside it. Pick a region close to India (e.g. Mumbai/`ap-south-1`) since Phase 1 is India-first per the blueprint. Set a strong database password and save it somewhere safe.
3. Once the project finishes provisioning, go to **Project Settings → API**. You'll need two values later: the **Project URL** and the **service_role key** (not the anon key) — the service_role key is a master credential, treat it like a password.
4. Back in Terminal, from inside this project folder, link the CLI to your new project:
   ```bash
   cd "/Users/charuasthana3/Desktop/Netritva"
   supabase login
   supabase link --project-ref <your-project-ref>
   ```
   (`<your-project-ref>` is in your Supabase project's URL, e.g. `abcdEFGHijklMNOP`.)
5. Push the schema up:
   ```bash
   supabase db push
   ```
   This runs the three files in `supabase/migrations/` in order, creating every table, the Row-Level Security policies, and the retention function against your real database.
6. Verify it worked: in the Supabase dashboard, go to **Table Editor** — you should see `firms`, `profiles`, `clients`, `mandates`, `candidates`, `mandate_candidates`, and `audit_logs`.

## Step 3 — Run the AI service and test it

1. In Terminal:
   ```bash
   cd "/Users/charuasthana3/Desktop/Netritva/ai-service"
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
2. Open the new `.env` file in any text editor and fill in:
   - `ANTHROPIC_API_KEY` — from Step 1
   - `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` — from Step 2.3
3. Start the service:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
4. Test it against the same sample job description the prototype uses. In a second Terminal tab:
   ```bash
   curl -X POST http://localhost:8000/jd-intelligence/analyze \
     -H "Content-Type: application/json" \
     -d '{"jd_text": "Chief Marketing Officer — Consumer FMCG Division. We are seeking a CMO to lead brand strategy, portfolio growth, and digital transformation for our consumer FMCG division (~2,400 Cr revenue). Requirements: 15+ years in FMCG marketing, minimum 5 in a CMO/marketing-head capacity."}'
   ```
   You should get back the same kind of structured JSON (core competencies, experience requirements, persona, etc.) the HTML prototype produces.

## Step 4 — n8n

1. Go to `https://n8n.io/` and either sign up for **n8n Cloud** (simplest — no server to manage) or note that self-hosting is also an option later if you'd rather not pay a hosting fee yet.
2. Inside n8n: **Workflows → Import from File** → select `automation/n8n/candidate_retention_check.json`.
3. Set two environment variables in your n8n instance (n8n Cloud: **Settings → Variables**; self-hosted: your host's env config): `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (same values as Step 3), and `RETENTION_ALERT_EMAIL` (where the daily warning email should go).
4. Open the **Email Warning** node and connect it to an SMTP credential (n8n's **Credentials** panel — any email provider's SMTP details work, e.g. your firm's Google Workspace account).
5. Turn the workflow **Active**. It'll run automatically every day at 7am; you can also click **Execute Workflow** once manually to confirm it runs without errors.

## Step 5 — WeWeb

1. Go to `https://www.weweb.io/` and sign up / log in, create a new project.
2. Follow `docs/WEWEB_SCREEN_SPEC.md` to build the JD Intelligence screen and connect it to Supabase (Step 2) and the AI service (Step 3).

## What's genuinely done after this guide vs. what's next

Done: real database with tenant isolation and the 90-day policy enforced automatically; a secure AI backend for Module 1, tested and working; automation running on schedule.

Still ahead (not Phase 1): the WeWeb screens fully built out, and Modules 2–9 from the blueprint, each added as a new graph in `ai-service/app/graphs/` plus new Supabase tables as needed.
