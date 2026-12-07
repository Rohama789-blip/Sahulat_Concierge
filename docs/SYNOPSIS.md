# One-page synopsis - Sahulat Concierge

**Problem.** Pakistani households juggle separate apps and phone calls to book a plumber, see a doctor, understand refund rules and pay safely.
Chatbots that "just do things" are risky: they can double-book, overspend, leak personal data or invent policies.

**Audience.** Sahulat customers (English / Roman Urdu speakers) and Sahulat support staff, who receive only the cases that need a human.

**Approach.** An orchestrator routes each message to one of three specialist agents (Home Services, Health, Policy & Support). Agents act only through
tools (provider search, availability, booking create/cancel, policy retrieval, simulated wallet charge). Guardrails are enforced in code: explicit YES
before any booking/payment (signed confirmation grant re-checked inside tools), per-session spend limit (PKR 15,000), PII redaction in logs/traces,
refusal of injection / unsafe / off-topic requests. Memory = session state + per-customer preferences in SQLite. Policy answers are extractive (quoted from the FAQ).
Hybrid AI: deterministic rules first, optional LLM only as an allow-listed intent fallback.

**Success criteria.** (1) 10-scenario eval >= 90% pass incl. adversarial cases; (2) zero bookings/charges without YES; (3) zero raw PII in logs/traces;
(4) every policy answer verbatim from the FAQ; (5) state survives restart; (6) every agent step visible in the UI trace.
**Achieved:** 10/10 scenarios, 103/103 assertions, 16/16 unit tests (see `docs/EVAL_REPORT.md`).
