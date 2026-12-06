# Sahulat Concierge - multi-agent assistant (FemHack 2026, AI&DS Final, Option 4)

A household talks to **one** chat and can: book a home service, book a doctor/lab/dental/physio visit, ask policy questions
(answered only from `sahulat_policies_faq.md`), and pay for a booking from a simulated Sahulat Wallet - in **English or Roman Urdu**.
Every booking/payment needs the user's explicit **YES**, a per-session spend limit is enforced in code, personal data is redacted
from all logs, and every agent step and tool call is traced and visible in the UI.

## Quick start (Windows / macOS / Linux, Python 3.10+)
```bash
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py                                       # open http://127.0.0.1:5000
```
Optional hybrid mode: copy `.env.example` to `.env`, set `LLM_PROVIDER=groq` and your own `GROQ_API_KEY`
(export them as environment variables). Without a key everything works offline.

## Run the checks
```bash
python -m eval.run_eval                 # 10-scenario eval -> docs/EVAL_REPORT.md, docs/trace_sample.txt, docs/log_sample.txt
python -m unittest discover -s tests -v # 16 automated tests
```

## Architecture (see `docs/architecture.png`)
`UI -> safety gate -> NLU -> Orchestrator -> {HomeServicesAgent | HealthAgent | PolicySupportAgent} -> Tools -> SQLite / Data Pack`

| Requirement | Where |
|---|---|
| Orchestrator + 3 specialists, clear handoffs | `concierge/orchestrator.py`, `concierge/agents.py` (handoff events in the trace) |
| Tools: provider search, availability, booking create/cancel, policy retrieval, simulated wallet charge | `concierge/tools.py` |
| Guardrails: spend limit, explicit confirmation, no PII in logs, refuse unsafe/out-of-scope | `concierge/guardrails.py` (+ re-checked inside the tools) |
| Memory across turns + persisted history | session state & per-customer memory in SQLite (`concierge/db.py`); survives restart |
| Tracing of every step / tool call | `concierge/tracing.py` -> `traces` table, `logs/concierge.log`, UI "Trace" tab |
| 10-scenario eval with pass rate | `eval/scenarios.py`, `eval/run_eval.py`, `docs/EVAL_REPORT.md` |
| Stretch | Roman Urdu + English; human-in-the-loop tickets (refund / complaint / urgent); hybrid AI (rules + optional LLM fallback); persisted session state; automated tests; per-scenario latency/cost report; Flask UI |

## Design decisions (and why)
* **Rules first, LLM only as a fallback.** Booking and money paths must be predictable and testable, so intent/entity extraction is
  deterministic. An LLM (Groq) is consulted only when the rules return `unknown`; it can only pick an intent/service from an allow-list,
  its output is validated, and it never calls tools or writes user-facing text.
* **Confirmation is a signed grant, not a prompt.** The orchestrator issues an HMAC grant only after a literal YES to a *specific* pending action;
  `create_booking`, `cancel_booking` and `wallet_charge` re-verify it (action + exact arguments), so a bug or injection cannot book/charge.
* **Grounded policy answers.** Retrieval is extractive TF-IDF over the policy bullets: the bot can only quote the file, and says "I couldn't find that"
  (offering a human ticket) instead of guessing.
* **Spend limit = worst-case committed spend** (booking's max price + wallet charges, reversed on cancel), default PKR 15,000.
* **PII minimisation.** Only `customer_id, area, city, preferred_language` are loaded from `customers.csv`; names/phones/e-mails never enter the app.

## Results (measured, `docs/EVAL_REPORT.md`)
10/10 scenarios pass, 103/103 assertions; 16/16 unit tests. Average latency ~15 ms per turn (rules + SQLite + TF-IDF, no LLM), cost USD 0.
These pass rates were reached after the eval exposed real bugs (time-slot reply re-ran the search, "my ... booking" misrouted, weak policy retrieval,
a crash in wallet payment) which were fixed - the eval was not tuned on hidden data, but it is a small, author-written set.

## Known limitations (honest list)
* The LLM fallback is **unit-tested with a fake transport only**; it has not been run against the live Groq API in development (no network). Test it with your key before demoing it.
* Rule-based NLU covers the phrasings in the data/eval; unusual phrasing falls back to "I didn't get that" (or the LLM if enabled). Urdu *script* is detected but replies are Roman Urdu.
* Bookable window is 6-12 Dec 2026 (the availability data); "now" is pinned into that window when run on another date.
* Wallet, charges and tickets are simulated; no real payment or human queue exists. Provider data has no gender field, so "female provider" becomes a human request.
* Historical bookings in the Data Pack are read-only (refund checks work on them; cancel/pay only on bookings created here).
* UI is Flask (not in the paper's suggested list) because it could be run and tested end-to-end during development.

## AI tools declaration
This project was built with **Claude (Anthropic)** as a coding assistant (code, tests, docs). Per the event rules the author must be able to explain every
line - see `docs/VIVA_GUIDE.md`. No API keys are committed; data used is only the synthetic Sahulat Data Pack.
