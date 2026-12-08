# Sahulat Concierge

**A multi-agent AI concierge for Sahulat, a proposed Pakistani super app for everyday services.**
It books home services and doctor visits, answers policy questions from the Sahulat FAQ, and handles wallet payments safely, in **English and Roman Urdu**, inside one conversation.

Built for **FemHack 2026 × Sahulat, Task AIDS-F, Option 4 (Multi-agent Sahulat concierge)**.

## What it does

| PDF requirement (Option 4) | Where it lives |
|---|---|
| **a. Agents**: orchestrator + 3 specialists (Home Services, Health Appointments, Policy & Support) with clear handoffs | `concierge/orchestrator.py`, `concierge/agents.py` |
| **b. Tools**: provider search, availability, booking create/cancel, policy retrieval, simulated wallet charge | `concierge/tools.py`, `concierge/policy_rag.py` |
| **c. Guardrails**: spend limit per session, explicit confirmation before any booking/payment, no PII in logs, refuses unsafe / out-of-scope requests | `concierge/guardrails.py` |
| **d. Memory**: context across turns (area, language, last service) and persisted booking history | `concierge/db.py` (SQLite) |
| **e. Evaluation**: 10-scenario eval set (happy paths, missing info, conflicts, adversarial) with pass rate | `eval/`, `docs/EVAL_REPORT.md` |
| **f. Tracing**: every agent step and tool call is traced and shown in the UI | `concierge/tracing.py`, Trace tab |

**Stretch goals implemented:** Roman Urdu + English, human-in-the-loop handoff (complaints, refunds, urgent medical), cost and latency report per scenario, automated tests (26 pytest tests), justified hybrid AI (rules first, optional LLM fallback only for unknown intents).

## Architecture

![Architecture](sahulat_concierge/docs/architecture.png)

Message flow: **UI → safety gate (PII redaction, injection checks) → NLU (rules, optional LLM fallback) → orchestrator → specialist agent → tools → SQLite**. Write tools (`create_booking`, `cancel_booking`, `wallet_charge`) only run with an HMAC-signed *confirmation grant*, which is issued only after the user's literal "yes". The tools re-verify the grant themselves, so the model or an agent cannot skip confirmation.

## Quick start

```bash
git clone https://github.com/Rohama789-blip/Sahulat_Concierge.git
cd Sahulat_Concierge/backend
python3 -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                                              # API + UI at http://127.0.0.1:5000
```

For local development the backend also serves `../frontend`, so one command runs everything. The app works fully **offline** with no API key. The optional LLM fallback (Groq) is configured with environment variables only (the app does not read `.env` files):

```bash
export LLM_PROVIDER=groq GROQ_API_KEY=your_key_here        # never commit keys
```

All settings are listed in `backend/.env.example` (spend limit, CORS origins, port, model).

## The app (12 pages)

| Page | Purpose |
|---|---|
| **Home** (`index.html`) | Hero, live stats and links to the pages below |
| **Services** (`services.html`) | Service cards, example prompts, catalogue with price ranges |
| **How it works** (`how-it-works.html`) | Three steps, what happens to each message, sample chat |
| **Agents** (`agents.html`) | Orchestrator + 3 specialists with their tools, architecture diagram |
| **Safety** (`safety.html`) | Guardrails and how each attack is stopped |
| **Sign in** (`login.html`) | Pick a demo customer (own area, language, wallet, history) |
| **Concierge** (`chat.html`) | The multi-agent chat: clickable options, Yes/No confirmation bar, per-reply "how this was handled" steps, live spend meter |
| **My bookings** (`bookings.html`) | Stored booking history with Pay / Cancel / Refund actions and human-support tickets |
| **Wallet & memory** (`wallet.html`) | Wallet balance, session spend limit, persisted memory, charges |
| **Help centre** (`help.html`) | Searchable policy FAQ, with "Ask AI" on every line |
| **Insights** (`insights.html`) | Live agent trace by turn, the 10-scenario evaluation, redacted logs |
| **About** (`about.html`) | Architecture diagram, agents, tech stack, AI declaration, limitations |

The UI is light by default (dark mode is a toggle) and responsive: one modern top navbar and footer on every page, collapsing into a menu on tablets and phones.

## Deployment (frontend on Vercel, backend on Railway)

```
backend/   Flask JSON API + SQLite   ->  Railway  (root directory: backend)
frontend/  static HTML/CSS/JS        ->  Vercel   (root directory: frontend, preset: Other)
```

1. **Backend (Railway)**: new project from the GitHub repo, set the service **Root Directory** to `backend`. The `Procfile` starts `gunicorn` on Railway's `$PORT`. Variables: `SAHULAT_SECRET` (long random text, never change it later), `LLM_PROVIDER=none`, `SERVE_FRONTEND=0`, `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`. To keep bookings after restarts, add a **Volume** mounted at `/data` and set `SAHULAT_DB=/data/sahulat.db`. Generate a public domain and check `/api/health`.
2. **Frontend (Vercel)**: set `PROD_API` in `frontend/js/config.js` to the Railway URL, push, then import the repo in Vercel with **Root Directory** `frontend`.
3. Put the final Vercel URL into `CORS_ORIGINS` on Railway.

Running both from one server (local or any Python host) also works: `cd backend && python app.py` serves the API and the pages together.

Not deployed yet; these steps describe how to do it.

## Testing and evaluation

```bash
cd backend
python -m pytest -q          # 26 tests: core logic + HTTP API
python -m eval.run_eval      # 10-scenario eval, rewrites docs/EVAL_REPORT.md and eval/results.json
```

| Check | Result |
|---|---|
| 10-scenario eval | **10/10 pass, 103/103 assertions** (`docs/EVAL_REPORT.md`) |
| Unit and API tests | **26/26 pass** (`tests/`) |
| Test table (normal, invalid, edge) | `docs/TEST_TABLE.md` |
| Log and trace samples | `docs/log_sample.txt`, `docs/trace_sample.txt` |

## Project layout

```
Sahulat_Concierge/
  backend/               Flask API, agents and storage
    app.py               JSON API (+ optional dev serving of ../frontend)
    concierge/           agents, orchestrator, tools, guardrails, NLU, policy RAG, SQLite, tracing, LLM fallback
    data/                synthetic Sahulat Data Pack
    eval/                10 scenarios + runner
    tests/               pytest suite (core + API)
    requirements.txt, .env.example
  frontend/              static app, 12 pages, no build step
    *.html, css/app.css, js/core.js + one js file per page, assets/
  docs/                  synopsis, architecture, eval report, test table, viva guide, screenshots
```

## AI tools declaration

As required by the event rules: this project was built with **AI coding assistance (Claude Code by Anthropic)** for code, UI and documentation. The author reviewed the code and can explain it (see `docs/VIVA_GUIDE.md`). At runtime the system is rule-based first; an LLM (Groq, optional, off by default) is only used to classify an *unknown* intent and never calls tools or writes user-visible text. Data used is the synthetic Sahulat Data Pack only.

## Known limitations (reported honestly)

- The eval measures the **deterministic rules path**. The optional LLM fallback is unit-tested with a mock but was **not evaluated against a live model**.
- The 10 scenarios are written by the author; they prove the guardrails and flows work, not open-ended language coverage. Understanding is regex/rule based, so unusual phrasing may fall back to "I did not understand".
- Payments are **simulated** (wallet ledger in SQLite). There is no real payment gateway.
- Availability data covers 6–12 Dec 2026, so the app anchors "today" inside that window outside of it.
- Policy answers are **extractive** (quoted from the FAQ), not generated, so they are accurate but terse.
- Sessions are held in process memory with state mirrored in SQLite; it targets a single server and is **not deployed** (no hosted URL). SQLite storage is not suitable for serverless hosting.
- No authentication: the customer is chosen from a dropdown (demo only).

## Deliverables checklist

- [x] One-page synopsis: `docs/SYNOPSIS.md`
- [x] README, `requirements.txt`, architecture diagram, test table, log sample
- [x] Option 4 eval report with pass rate and trace screenshots: `docs/EVAL_REPORT.md`, `docs/screenshots/`
- [x] 8-slide deck: `docs/Sahulat_Concierge_Slides.pptx` (fill in the presenter name on slide 1; the 3-minute live demo is yours to rehearse)
