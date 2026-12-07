# Viva guide - what each file does and questions to expect

Rule reminder: you must explain every line you submit. Read the code once with this map; run the app and step through one booking with the Trace tab open.

## File map (read in this order; Python files are under `backend/`, the UI is under `frontend/`)
1. `concierge/config.py` - env settings, spend limit, pinned "now" (availability data is 6-12 Dec 2026).
2. `concierge/guardrails.py` - `redact_pii` (regex), `classify_safety` (injection/unsafe/PII-exfil/off-topic), HMAC **grants** (`issue_grant`/`verify_grant`), `check_spend`.
3. `concierge/db.py` - SQLite schema. Note the **partial UNIQUE index** `uq_slot` on (provider, date, slot) WHERE status='Confirmed': the database itself prevents double booking.
4. `concierge/tools.py` - the only code that reads/writes bookings & wallet. Each tool is traced; write tools call `verify_grant` first.
5. `concierge/policy_rag.py` - TF-IDF retrieval over policy bullets; Roman Urdu expansion dictionary; extractive answers; generic-word stoplist so "home loans" matches nothing.
6. `concierge/nlu.py` - regex rules -> `Parsed(intent, service, area, date, time, booking_id, amount, choice, yes/no, lang)`.
7. `concierge/agents.py` - Home/Health (same `BookingAgent` class: collect -> search -> choose -> slot -> confirm), PolicySupportAgent (policy, refund, complaint, urgent, wallet).
8. `concierge/orchestrator.py` - per turn: safety gate -> NLU (+ optional LLM) -> pending-confirmation logic -> route/handoff -> save state.
9. `concierge/tracing.py`, `concierge/llm.py`, `app.py` (JSON API), `eval/`, `tests/`. Frontend: `frontend/*.html` (8 pages), `frontend/js/core.js` (shell, API client), one `js/<page>.js` per page.

## Likely questions
* **Why not let the LLM drive everything?** Money/booking actions must be predictable, testable and injection-proof; rules are cheap, fast (~15 ms) and can be unit-tested. The LLM is a bounded fallback (allow-list + validation + never calls tools).
* **Is this really multi-agent?** Orchestrator + 3 specialists with explicit handoff events, each with its own state machine and tool access; handoff happens mid-flow (e.g. policy question during a booking, then the booking resumes).
* **How do you guarantee confirmation?** Pending action stored in state; only a literal yes (`nlu.is_yes`, <=4 tokens, no other entities) makes the orchestrator call `issue_grant`; tools re-verify the grant (action + exact args). Tests: `test_booking_requires_grant`, S05.
* **How is the spend limit computed?** `db.session_committed_spend`: sum of max price of Confirmed bookings in the session + wallet charges not tied to them; cancel reverses (negative charge). Limit 15,000 -> tests `test_cumulative_spend_limit`, S06.
* **How do you keep PII out of logs?** (1) only non-PII customer columns loaded; (2) `Tracer._clean` redacts before DB/log; (3) logging `RedactingFilter`; (4) messages stored redacted. Test S07 greps log, traces and messages.
* **How does memory work?** Per-customer `memory` table (area, language, verified-only, last service) + `sessions` table with the whole conversation state (flow, pending, area). Restart test proves it.
* **What does the eval prove and not prove?** 10 author-written scenarios on deterministic rules; it proves the guardrails/flows work, not open-ended language coverage. Be honest about this.
* **What is not tested?** Live LLM fallback (no network during development). Say so.
* **What would you do next?** Real payment gateway sandbox, richer NLU (embeddings), human-agent console, rescheduling flow, Urdu script output, load tests.
