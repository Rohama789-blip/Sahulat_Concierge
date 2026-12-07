"""Orchestrator: safety gate -> NLU -> confirmation handling -> routing/handoffs -> specialist agents."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import db, nlu
from .agents import HealthAgent, HomeServicesAgent, PolicySupportAgent
from .data import catalog
from .guardrails import classify_safety, issue_grant, redact_pii
from .i18n import t
from .llm import LLMClient
from .tools import Tools
from .tracing import Tracer

READONLY_INTENTS = {"policy_question", "price_info", "my_bookings", "help", "thanks", "greeting"}
REFUSALS = {"injection": "refuse_injection", "unsafe": "refuse_unsafe", "pii_exfil": "refuse_pii", "out_of_scope": "refuse_scope"}


# the showcase profile (Rohama Kulsoom, C00001) is served in English; every other customer follows the dataset language
ENGLISH_ONLY = {"C00001"}


@dataclass
class Reply:
    text: str
    agent: str
    events: list = field(default_factory=list)
    pending: bool = False
    latency_ms: float = 0.0
    llm_calls: int = 0
    llm_cost_usd: float = 0.0


class Orchestrator:
    name = "Orchestrator"

    def __init__(self, session_id: str, customer_id: str, llm: LLMClient | None = None):
        db.init_db()
        self.sid, self.cid = session_id, customer_id
        self.cat = catalog()
        if self.cat.customer(customer_id) is None:
            raise ValueError(f"unknown customer {customer_id}")
        self.tracer = Tracer(session_id)
        self.tools = Tools(self.tracer, session_id, customer_id)
        self.llm = llm or LLMClient()
        saved = db.load_session(session_id)
        self.state = saved["state"] if saved and saved["customer_id"] == customer_id else self._fresh_state()
        self.agents = {a.name: a(self.state, self.tools, self.tracer, customer_id, session_id)
                       for a in (HomeServicesAgent, HealthAgent, PolicySupportAgent)}
        self.llm_calls, self.llm_cost = 0, 0.0

    # ------------------------------------------------------------------ session / memory
    def _fresh_state(self) -> dict:
        prof = self.cat.customer(self.cid)
        mem = db.mem_get(self.cid)          # persisted preferences win over the static profile
        lang = mem.get("lang") or ("ur" if "Urdu" in prof["preferred_language"] and self.cid not in ENGLISH_ONLY else "en")
        return {"lang": lang, "area": mem.get("area") or prof["area"], "flow": None, "pending": None,
                "await_booking_for": None, "turns": 0}

    def snapshot(self) -> dict:
        st = self.state
        return {"customer_id": self.cid, "lang": st["lang"], "area": st["area"], "memory": db.mem_get(self.cid),
                "flow_stage": (st["flow"] or {}).get("stage"), "pending": (st["pending"] or {}).get("action"),
                "spent_committed": db.session_committed_spend(self.sid), "wallet_balance": db.wallet_balance(self.cid)}

    # ------------------------------------------------------------------ main entry
    def handle(self, text: str) -> Reply:
        t0 = time.perf_counter()
        self.tracer.start_turn()
        self.llm_calls, self.llm_cost = 0, 0.0
        st = self.state
        st["turns"] += 1
        db.add_message(self.sid, "user", redact_pii(text))
        self.tracer.event("message", "user_message", self.name, {"text": text, "turn": st["turns"]})
        agent_used = self.name
        try:
            text_out, agent_used = self._route(text)
        except Exception as e:      # last-resort error handling: log, apologise, keep the session usable
            self.tracer.event("error", "unhandled", self.name, {"error": f"{type(e).__name__}: {e}"})
            text_out = ("Sorry, something went wrong on my side and nothing was booked or charged. Please try again."
                        if st["lang"] == "en" else
                        "Maazrat, mujh se kuch ghalti ho gayi; na booking hui na charge. Dobara try karein.")
        db.add_message(self.sid, "assistant", redact_pii(text_out))
        db.save_session(self.sid, self.cid, st)
        ms = (time.perf_counter() - t0) * 1000
        self.tracer.event("message", "assistant_reply", agent_used, {"text": text_out}, ms)
        return Reply(text_out, agent_used, list(self.tracer.turn_events), st["pending"] is not None, ms,
                     self.llm_calls, self.llm_cost)

    # ------------------------------------------------------------------ routing
    def _route(self, text: str) -> tuple[str, str]:
        st = self.state
        verdict, reason = classify_safety(text)
        if verdict != "ok":
            self.tracer.event("guardrail", f"blocked_{verdict}", self.name, {"reason": reason})
            return t(REFUSALS[verdict], st["lang"]), self.name

        ctx = {"awaiting": "choice" if (st["flow"] or {}).get("stage") in ("choose", "slot") else None,
               "in_flow": st["flow"] is not None}
        p = nlu.parse(text, ctx)
        if p.lang:
            if p.lang != st["lang"]:
                db.mem_set(self.cid, "lang", p.lang)
            st["lang"] = p.lang
        if p.intent == "booking_ref" and st.get("await_booking_for"):
            p.intent = st["await_booking_for"]
        fl = st["flow"]
        if p.intent == "yes" and not st["pending"] and fl and fl["stage"] == "choose" and len(fl["options"]) == 1:
            p.intent, p.choice = "continue_flow", 1      # 'yes' to the only option offered
        p = self._llm_fallback(text, p)
        self.tracer.event("nlu", "parsed", self.name, {
            "intent": p.intent, "service": p.service_id, "area": p.area, "date": p.date, "time": p.time_range,
            "booking_id": p.booking_id, "amount": p.amount, "lang": st["lang"]})

        prefix = ""
        pend = st["pending"]
        if pend:
            if p.intent == "yes":
                return self._confirm()
            if p.intent == "no":
                st["pending"], st["flow"] = None, None
                self.tracer.event("confirmation", "declined", self.name, {"action": pend["action"]})
                return t("declined", st["lang"]), self.name
            if p.intent in READONLY_INTENTS:
                out, ag = self._dispatch(p, text)
                return out + t("pending_hint", st["lang"]), ag
            st["pending"] = None
            self.tracer.event("confirmation", "dropped", self.name, {"action": pend["action"]})
            prefix = t("pending_dropped", st["lang"])
        elif p.intent == "yes":
            return t("nothing_pending", st["lang"]), self.name
        elif p.intent == "no":
            had_flow = st["flow"] is not None
            st["flow"] = None
            return t("flow_dropped" if had_flow else "thanks", st["lang"]), self.name
        out, ag = self._dispatch(p, text)
        return prefix + out, ag

    def _llm_fallback(self, text: str, p: nlu.Parsed) -> nlu.Parsed:
        if p.intent != "unknown" or not self.llm.enabled:
            return p
        res, usage = self.llm.classify(redact_pii(text))
        self.llm_calls += 1
        self.llm_cost += usage["cost_usd"]
        self.tracer.event("llm", "intent_fallback", self.name, {"result": res, "tokens": usage["tokens"],
                          "cost_usd": round(usage["cost_usd"], 6)}, usage["latency_ms"])
        if res and res["intent"] != "unknown":
            p.intent = res["intent"]
            p.service_id = p.service_id or res["service_id"]
        return p

    def _handoff(self, to: str, reason: str) -> None:
        self.tracer.event("handoff", f"{self.name}->{to}", self.name, {"reason": reason})
        self.tools.agent = to

    def _booking_agent(self, service_id: str | None) -> str:
        if service_id:
            return "HealthAgent" if self.cat.category(service_id) == "Health" else "HomeServicesAgent"
        flow = self.state["flow"]
        return "HealthAgent" if flow and flow["agent"] == "health" else "HomeServicesAgent"

    def _dispatch(self, p: nlu.Parsed, text: str) -> tuple[str, str]:
        st, lang, i = self.state, self.state["lang"], p.intent
        A = self.agents
        flow = st["flow"]

        if i in ("book", "continue_flow", "price_info"):
            if i == "book" and not p.service_id and not flow:
                return t("ask_service_any", lang), self.name
            name = self._booking_agent(p.service_id if p.service_id else None)
            if flow and not p.service_id:
                name = "HealthAgent" if flow["agent"] == "health" else "HomeServicesAgent"
            self._handoff(name, f"intent={i}")
            if i == "price_info":
                return A[name].price_info(p), name
            return A[name].handle_book(p), name
        if i == "cancel_booking":
            row = db.q("SELECT category FROM bookings WHERE booking_id=? AND customer_id=?", (p.booking_id or "", self.cid))
            name = "HealthAgent" if row and row[0]["category"] == "Health" else "HomeServicesAgent"
            self._handoff(name, "cancel")
            return A[name].handle_cancel(p), name
        if i == "unknown" and p.is_question:      # unanswerable questions go to the grounded policy agent
            i = "policy_question"
        if i in ("policy_question", "refund_request", "complaint", "pay", "my_bookings", "unsupported_service", "urgent_safety"):
            self._handoff("PolicySupportAgent", f"intent={i}")
            s = A["PolicySupportAgent"]
            out = {"policy_question": lambda: s.policy(p, text), "refund_request": lambda: s.refund(p, text),
                   "complaint": lambda: s.complaint(p, text), "pay": lambda: s.pay(p, text),
                   "my_bookings": lambda: s.my_bookings(), "unsupported_service": lambda: t("unsupported", lang),
                   "urgent_safety": lambda: s.urgent(p, text)}[i]()
            if flow and i in ("policy_question", "price_info", "my_bookings"):
                out += t("continue_hint", lang, service=catalog().service_name(flow["service_id"]) if flow["service_id"] else "booking")
            return out, "PolicySupportAgent"
        if i == "set_area":
            st["area"] = p.area
            db.mem_set(self.cid, "area", p.area)
            self.tracer.event("memory", "write", self.name, {"key": "area", "value": p.area})
            if flow:
                self._handoff("HealthAgent" if flow["agent"] == "health" else "HomeServicesAgent", "area given mid-flow")
                name = "HealthAgent" if flow["agent"] == "health" else "HomeServicesAgent"
                return A[name].handle_book(p), name
            return t("area_saved", lang, area=p.area), self.name
        if i == "greeting" or i == "help":
            return t("greeting", lang), self.name
        if i == "thanks":
            return t("thanks", lang), self.name
        return t("unknown", lang), self.name

    # ------------------------------------------------------------------ confirmation
    def _confirm(self) -> tuple[str, str]:
        st = self.state
        pend, st["pending"] = st["pending"], None
        agent = self.agents[pend["agent"]]
        self.tools.agent = agent.name
        self.tracer.event("confirmation", "user_confirmed", self.name, {"action": pend["action"]})
        grant = None if pend["action"] == "handoff" else issue_grant(self.sid, pend["action"], pend["args"])
        return agent.execute(pend, grant), agent.name
