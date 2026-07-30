# WeWeb Screen Spec — Module 1: JD Intelligence Engine

WeWeb is a hosted, drag-and-drop screen builder (weweb.io) — there's no file to hand you here, because the screen lives inside WeWeb's own editor. This doc describes what to build there, mapped to the layout already proven in `frontend-reference/jd_intelligence_prototype.html`, so you're rebuilding something already known to work, not designing from scratch.

We'll do the actual wiring (connecting WeWeb to Supabase and to the AI service) together once both accounts exist — this doc is the reference for that session.

## Page: "New Mandate — JD Intelligence"

### Left panel — Input

| Element | WeWeb component | Behavior |
|---|---|---|
| Sample JD link | Button (text-style) | On click: sets the text input's value to a hardcoded sample JD, for demoing |
| File drop zone | File Upload component | Accepts `.docx`, `.pdf`, `.txt`, `.jpg`, `.jpeg`, `.png`. On upload: send the file straight to the AI service's `/jd-intelligence/analyze-file` endpoint (a Workflow → "Trigger Data Source" / HTTP request action) — do **not** try to parse the file inside WeWeb; that work now happens server-side. |
| JD text box | Textarea input | Bound to a page variable, e.g. `jdText` |
| "Analyze JD" button | Button | On click: runs a Workflow that calls the AI service |
| Hint text | Text element | Static copy, e.g. "Analysis runs through Netritva.AI's secure AI service — nothing is stored until you save the mandate." |

**Workflow — "Analyze JD" button click:**
1. Action: HTTP request (WeWeb's "Custom Action" / REST data source) → `POST {AI_SERVICE_URL}/jd-intelligence/analyze` with body `{ "jd_text": jdText, "mandate_id": currentMandateId }`
2. On success: set a page variable `jdSummaryResult` to the response body; show the output panel.
3. On error: show an error message element with the response's error detail.

*(If the input came from a file upload instead of pasted text, call `/jd-intelligence/analyze-file` with the uploaded file and the same `mandate_id`, instead of step 1.)*

### Right panel — Output ("Executive JD Summary")

All of this is just **display** — WeWeb elements bound to fields on `jdSummaryResult`, no logic needed:

| Prototype block | WeWeb mapping |
|---|---|
| Role title + "Read as" + confidence badge | Text elements bound to `jdSummaryResult.role_title`, `.level_read`, `.confidence` |
| Core Competencies | Repeater/collection over `jdSummaryResult.core_competencies`, each item as a small pill/chip element |
| Experience Requirements | Repeater over `jdSummaryResult.experience_requirements`, each as a list item |
| Key Responsibilities | Repeater over `jdSummaryResult.key_responsibilities`, each as a list item |
| Ideal Candidate Persona | Text element (paragraph) bound to `jdSummaryResult.ideal_candidate_persona` |
| Missing / Undefined — Flag to Client | Repeater over `jdSummaryResult.missing_or_undefined`, styled distinctly (e.g. warning-colored border), each as a list item |

An empty state (before analysis runs) shows a placeholder message — same idea as the prototype's "Awaiting a job description" state.

## Data connections to set up in WeWeb

1. **Supabase plugin**: WeWeb has a native Supabase data source connector. Point it at your Supabase project URL + anon key (never the service_role key — that one only ever lives server-side). Use it to read/write `clients` and `mandates` directly from WeWeb (no AI involved for plain CRUD screens).
2. **AI service as a REST data source**: add the AI service's URL as a custom REST API data source, so the "Analyze JD" workflow above can call it.
3. **Auth**: WeWeb's Supabase Auth plugin handles login (matches the blueprint's Google / Microsoft / LinkedIn / Email OTP options) and automatically attaches the logged-in user's session to Supabase requests, which is what makes the Row-Level Security policies apply correctly.

## Visual direction

The blueprint's UI/UX Philosophy calls for: minimalistic, large fonts, generous white space, blue/grey theme, designed for users aged 45–65. The existing prototype uses a charcoal/gold "executive dossier" aesthetic instead — that was only ever there to prove the AI output quality, never meant as the final look. Build the real WeWeb screens in this palette instead:

| Role | Color | Hex |
|---|---|---|
| Background | White / very light grey | `#F7F9FB` |
| Primary (headers, buttons, active states) | Deep navy blue | `#1B3A5C` |
| Accent (links, secondary actions) | Mid-tone blue | `#3E6FA8` |
| Body text | Dark grey (not pure black — softer on the eyes) | `#1F2937` |
| Borders / dividers | Light grey | `#E2E6EA` |

Set these as WeWeb's theme/design tokens (Design system → Colors, or equivalent) rather than one-off styling each element, so every future module screen inherits the same palette automatically.
