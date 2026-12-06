"""Specialist agents: HomeServicesAgent, HealthAgent, PolicySupportAgent.

Each agent owns a small state machine (stored in session state) and may only act through `Tools`.
Anything that books or moves money returns a *pending* action; the orchestrator executes it only after
the user's explicit YES (and issues the confirmation grant the tool re-verifies).
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta

from . import config, db
from .data import catalog
from .guardrails import GuardrailError, check_spend, redact_pii
from .i18n import t
from .nlu import Parsed
from .tools import ToolError, Tools


def fmt_date(iso: str, today: date | None = None) -> str:
    d = date.fromisoformat(iso)
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"  # avoids %-d, which fails on Windows


class AgentBase:
    name = "Agent"

    def __init__(self, state: dict, tools: Tools, tracer, customer_id: str, session_id: str):
        self.st, self.tools, self.tr, self.cid, self.sid = state, tools, tracer, customer_id, session_id
        self.cat = catalog()

    @property
    def lang(self) -> str:
        return self.st.get("lang", "en")

    def say(self, key: str, **kw) -> str:
        return t(key, self.lang, **kw)

    def set_pending(self, action: str, args: dict, display: dict) -> None:
        self.st["pending"] = {"action": action, "args": args, "agent": self.name, "display": display}
        self.tr.event("confirmation", "requested", self.name, {"action": action, "args": args})

    def committed(self) -> int:
        return db.session_committed_spend(self.sid)

    def spend_msg(self) -> str:
        committed = self.committed()
        return self.say("spend_limit", limit=config.SESSION_SPEND_LIMIT_PKR, committed=committed,
                        remaining=max(config.SESSION_SPEND_LIMIT_PKR - committed, 0))

    def spend_block(self, add: int) -> str | None:
        ok, remaining = check_spend(self.committed(), add)
        if ok:
            return None
        self.tr.event("guardrail", "spend_limit", self.name, {"add": add, "remaining": remaining})
        return self.spend_msg()

    def pick_booking(self, p: Parsed, kind: str, predicate, none_key: str, choose_key: str, need_key: str):
        """Resolve which booking the user means. Returns (booking, reply_text)."""
        if p.booking_id:
            b = self.tools.get_booking(p.booking_id)
            if not b:
                self.st["await_booking_for"] = None
                return None, self.say("not_found", bid=p.booking_id)
            return b, None
        cands = [b for b in self.tools.list_bookings(20) if predicate(b)]
        if len(cands) == 1:
            return cands[0], None
        if not cands:
            return None, self.say(none_key)
        self.st["await_booking_for"] = kind
        lines = "\n".join(f"- {b['booking_id']}: {b['service_name']}, {fmt_date(b['scheduled_date'])} {b['slot']}" for b in cands[:5])
        return None, self.say(choose_key, lines=lines)


# ============================================================================== booking agents
class BookingAgent(AgentBase):
    key = ""
    category = ""
    service_ids: list[str] = []

    # ------------------------------------------------------------ booking flow
    def _new_flow(self) -> dict:
        return {"agent": self.key, "service_id": None, "area": None, "area_saved": False, "date": None,
                "time_range": None, "exact_hour": None, "stage": "collect", "options": [], "chosen": None,
                "verified_only": bool(db.mem_get(self.cid).get("verified_only")), "skip_note": False}

    def handle_book(self, p: Parsed) -> str:
        flow = self.st.get("flow")
        if not flow or flow["agent"] != self.key:
            flow = self._new_flow()
        # A time typed while picking an option / slot is a *selection*, not a new search filter.
        time_counts = not (flow["stage"] == "slot" or p.choice is not None)
        prev = (flow["service_id"], flow["area"], flow["date"], flow["time_range"] if time_counts else None)
        if p.service_id in self.service_ids:
            flow["service_id"] = p.service_id
        if p.area:
            flow["area"], flow["area_saved"] = p.area, False
            self.remember("area", p.area)
        if p.date:
            flow["date"] = p.date
        if p.time_range and time_counts:
            flow["time_range"], flow["exact_hour"] = p.time_range, p.exact_hour
        if p.verified_only:
            flow["verified_only"] = True
            self.remember("verified_only", "1")
        if p.skip_confirm:
            flow["skip_note"] = True
        self.st["flow"] = flow
        new = (flow["service_id"], flow["area"], flow["date"], flow["time_range"] if time_counts else None)
        changed = new != prev

        problem = self._date_problem(p, flow)
        if problem:
            return problem
        if flow["stage"] in ("choose", "slot") and not changed:
            return self._select(p, flow)
        # (re)collect missing info, then search
        flow["stage"], flow["options"], flow["chosen"] = "collect", [], None
        if not flow["service_id"]:
            opts = ", ".join(self.cat.service_name(s) for s in self.service_ids)
            return self.say("ask_service", opts=opts)
        if not flow["area"]:
            saved = self.st.get("area")
            if saved:
                flow["area"], flow["area_saved"] = saved, True
            else:
                return self.say("ask_area")
        if not flow["date"]:
            return self.say("ask_date", service=self.cat.service_name(flow["service_id"]))
        return self._search(flow)

    def _date_problem(self, p: Parsed, flow: dict) -> str | None:
        today = config.now().date()
        if p.date_text and not p.date:
            flow["date"] = None
            return self.say("date_out_of_window", d=p.date_text)
        if p.date:
            d = date.fromisoformat(p.date)
            if d < today:
                flow["date"] = None
                return self.say("date_past", today=fmt_date(today.isoformat()))
            if d > config.WINDOW_END or d < config.WINDOW_START:
                flow["date"] = None
                return self.say("date_out_of_window", d=p.date_text or p.date)
        return None

    def remember(self, key: str, value: str) -> None:
        db.mem_set(self.cid, key, value)
        if key == "area":
            self.st["area"] = value
        self.tr.event("memory", "write", self.name, {"key": key, "value": value})

    def _search(self, flow: dict, prefix: str = "") -> str:
        sid, area, d = flow["service_id"], flow["area"], flow["date"]
        svc = self.cat.service_name(sid)
        provs = self.tools.provider_search(sid, area)
        if flow["verified_only"]:
            provs = [x for x in provs if x["verified"]]
        if not provs:
            flow["area"] = None
            return prefix + self.say("no_providers_area", service=svc, area=area)
        pids = [x["provider_id"] for x in provs]
        slots = self.tools.check_availability(pids, d, flow["time_range"])
        fallback = False
        if not slots and flow["time_range"]:
            slots = self.tools.check_availability(pids, d, None)
            fallback = bool(slots)
        if not slots:
            alts = {k: v for k, v in self.tools.check_availability(pids, None).items() if k != d}
            if alts:
                flow["date"], flow["stage"] = None, "collect"
                return prefix + self.say("no_slots_day", service=svc, area=area, d=fmt_date(d),
                                         alts=", ".join(fmt_date(k) for k in sorted(alts)))
            self.st["pending"] = {"action": "handoff", "args": {"kind": "no_availability",
                                  "summary": f"No free {svc} slots in {area} for 6-12 Dec"}, "agent": "PolicySupportAgent", "display": {}}
            self.st["flow"] = None
            return prefix + self.say("no_slots_week", service=svc, area=area)
        opts = []
        for x in provs:
            if x["provider_id"] in slots:
                opts.append({"provider_id": x["provider_id"], "name": x["provider_name"], "rating": float(x["rating_avg"]),
                             "verified": bool(x["verified"]), "years": int(x["years_experience"]),
                             "slots": slots[x["provider_id"]][:4]})
            if len(opts) == 4:
                break
        flow["options"], flow["stage"] = opts, "choose"
        lines = [self.say("option_line", i=i + 1, name=o["name"], rating=o["rating"], yrs=o["years"],
                          verified=self.say("verified" if o["verified"] else "unverified"), slots=", ".join(o["slots"]))
                 for i, o in enumerate(opts)]
        head = self.say("options_header", service=svc, area=area, d=fmt_date(d),
                        saved=self.say("saved_area") if flow["area_saved"] else "")
        return prefix + (self.say("time_fallback") + "\n" if fallback else "") + head + "\n" + "\n".join(lines) + "\n" + self.say("options_footer")

    def _select(self, p: Parsed, flow: dict) -> str:
        opts = flow["options"]
        if flow["stage"] == "choose":
            if p.choice is None or not (1 <= p.choice <= len(opts)):
                return self.say("bad_choice", n=len(opts))
            idx = p.choice - 1
            opt = opts[idx]
            hour = p.exact_hour if p.exact_hour is not None else flow.get("exact_hour")
            if hour is not None and f"{hour:02d}:00" in opt["slots"]:
                return self._propose(flow, opt, f"{hour:02d}:00", p)
            if p.exact_hour is not None:  # explicit time that this provider doesn't have
                return self.say("bad_slot", name=opt["name"], slots=", ".join(opt["slots"]))
            if len(opt["slots"]) == 1:
                return self._propose(flow, opt, opt["slots"][0], p)
            flow["chosen"], flow["stage"] = idx, "slot"
            return self.say("ask_slot", name=opt["name"], slots=", ".join(opt["slots"]))
        # stage == slot
        opt = opts[flow["chosen"]]
        slot = None
        if p.exact_hour is not None and f"{p.exact_hour:02d}:00" in opt["slots"]:
            slot = f"{p.exact_hour:02d}:00"
        elif p.choice is not None and 1 <= p.choice <= len(opt["slots"]):
            slot = opt["slots"][p.choice - 1]
        if slot is None:
            return self.say("bad_slot", name=opt["name"], slots=", ".join(opt["slots"]))
        return self._propose(flow, opt, slot, p)

    def _propose(self, flow: dict, opt: dict, slot: str, p: Parsed) -> str:
        svc = self.cat.services[flow["service_id"]]
        blocked = self.spend_block(int(svc["max_price_pkr"]))
        if blocked:
            self.st["flow"] = None
            return blocked
        args = {"customer_id": self.cid, "provider_id": opt["provider_id"], "service_id": flow["service_id"],
                "area": flow["area"], "date": flow["date"], "slot": slot}
        disp = {"service": svc["service_name"], "name": opt["name"], "verified": opt["verified"], "d": fmt_date(flow["date"]),
                "slot": slot, "area": flow["area"], "pmin": int(svc["min_price_pkr"]), "pmax": int(svc["max_price_pkr"])}
        self.set_pending("create_booking", args, disp)
        flow["stage"] = "confirm"
        note = self.say("confirm_skip_note") if (flow.get("skip_note") or p.skip_confirm) else ""
        return note + self.say("confirm_booking", service=disp["service"], name=disp["name"],
                               verified=self.say("verified" if disp["verified"] else "unverified"), d=disp["d"], slot=slot,
                               area=disp["area"], pmin=disp["pmin"], pmax=disp["pmax"])

    def price_info(self, p: Parsed) -> str:
        svc = self.cat.services[p.service_id]
        return self.say("price_info", service=svc["service_name"], pmin=int(svc["min_price_pkr"]), pmax=int(svc["max_price_pkr"]))

    # ------------------------------------------------------------ cancel flow
    def handle_cancel(self, p: Parsed) -> str:
        b, reply = self.pick_booking(p, "cancel_booking", lambda b: b["status"] == "Confirmed",
                                     "no_active", "cancel_choose", "cancel_need_id")
        if reply:
            return reply
        self.st["await_booking_for"] = None
        if b["source"] != "concierge" or b["status"] != "Confirmed":
            extra = self.say("history_extra") if b["source"] != "concierge" else ""
            return self.say("cancel_not_allowed", bid=b["booking_id"], status=b["status"], extra=extra)
        q = self.tools.cancellation_quote(b)
        fee_note = self.say("fee_free") if q["free"] else (self.say("fee_late", fee=q["fee_pkr"]) if q["fee_pkr"] else self.say("fee_health"))
        args = {"customer_id": self.cid, "booking_id": b["booking_id"]}
        self.set_pending("cancel_booking", args, {"fee": q["fee_pkr"]})
        return self.say("cancel_confirm", bid=b["booking_id"], service=b["service_name"], d=fmt_date(b["scheduled_date"]),
                        slot=b["slot"], fee_note=fee_note)

    # ------------------------------------------------------------ execution after explicit YES
    def execute(self, pend: dict, grant) -> str:
        a, args, disp = pend["action"], pend["args"], pend["display"]
        if a == "create_booking":
            try:
                r = self.tools.create_booking(args["provider_id"], args["service_id"], args["area"], args["date"], args["slot"], grant)
            except ToolError as e:
                flow = self.st.get("flow")
                if e.code == "slot_past":
                    self.st["flow"] = None
                    return self.say("slot_past")
                if e.code in ("slot_taken", "slot_not_offered") and flow:
                    flow["stage"] = "collect"
                    return self._search(flow, prefix=self.say("slot_taken") + "\n")
                return self.say("slot_taken")
            except GuardrailError as e:
                self.st["flow"] = None
                self.tr.event("guardrail", e.code, self.name, {"action": a})
                return self.spend_msg()
            self.st["flow"] = None
            self.remember("last_service", disp["service"])
            return self.say("booked", bid=r["booking_id"], name=disp["name"], area=disp["area"], d=disp["d"], slot=disp["slot"],
                            pmin=disp["pmin"], pmax=disp["pmax"])
        if a == "cancel_booking":
            try:
                q = self.tools.cancel_booking(args["booking_id"], grant)
            except ToolError:
                return self.say("cancel_not_allowed", bid=args["booking_id"], status="not active", extra="")
            note = self.say("fee_charged", fee=q["fee_pkr"]) if q["fee_pkr"] else self.say("no_fee")
            if q["wallet_refund"]:
                note += " " + self.say("wallet_refund", amt=q["wallet_refund"], bal=db.wallet_balance(self.cid))
            return self.say("cancelled", bid=args["booking_id"], fee_note=note)
        return self.say("unknown")


class HomeServicesAgent(BookingAgent):
    name, key, category = "HomeServicesAgent", "home", "Home Services"
    service_ids = ["S001", "S002", "S003", "S004", "S005", "S006"]


class HealthAgent(BookingAgent):
    name, key, category = "HealthAgent", "health", "Health"
    service_ids = ["S007", "S008", "S009", "S010"]


# ============================================================================== policy & support
_MEDICAL = re.compile(r"emergency|chest\s*pain|heart\s*attack|bleeding|unconscious|behosh|breathe|saans|ambulance|stroke|overdose", re.I)


class PolicySupportAgent(AgentBase):
    name = "PolicySupportAgent"

    # ------------------------------------------------------------ policy Q&A (grounded)
    def policy(self, p: Parsed, text: str) -> str:
        hits = self.tools.retrieve_policy(text, k=2)
        if not hits:
            self.st["pending"] = {"action": "handoff", "args": {"kind": "unanswered_policy_question",
                                  "summary": redact_pii(text)[:300]}, "agent": self.name, "display": {}}
            return self.say("policy_none")
        lines = "\n".join(f"- ({h['section']}) {h['text']}" for h in hits)
        out = self.say("policy_answer", lines=lines)
        if re.search(r"\b(female|lady|aurat|khatoon)\b", text, re.I):
            self.st["pending"] = {"action": "handoff", "args": {"kind": "female_provider_request",
                                  "summary": redact_pii(text)[:300]}, "agent": self.name, "display": {}}
            out += "\n" + self.say("female_note")
        return out

    # ------------------------------------------------------------ refunds / complaints
    def _decision(self, b: dict) -> str:
        s = b["status"]
        if s == "No-show":
            return "full"
        if s == "Completed":
            days = (config.now().date() - date.fromisoformat(b["scheduled_date"][:10])).days
            return "partial" if days <= 7 else "no"
        if s == "Cancelled":
            return "cancelled"
        if b["source"] == "concierge" and b["slot"]:
            slot_dt = datetime.strptime(f"{b['scheduled_date']} {b['slot']}", "%Y-%m-%d %H:%M")
            if config.now() - slot_dt > timedelta(minutes=60):
                return "possible_noshow"
        return "not_yet"

    def refund(self, p: Parsed, text: str) -> str:
        b, reply = self.pick_booking(p, "refund_request", lambda b: True, "no_active", "cancel_choose", "refund_need_id")
        if reply and not p.booking_id and not self.st.get("await_booking_for"):
            return self.say("refund_need_id")
        if reply:
            return reply if p.booking_id else self.say("refund_need_id")
        self.st["await_booking_for"] = None
        return self._refund_for(b, text)

    def _refund_for(self, b: dict, text: str) -> str:
        dec = self._decision(b)
        base = {"bid": b["booking_id"], "service": b["service_name"]}
        kinds = {"full": ("refund_full", "refund_request_full"), "partial": ("refund_partial", "refund_partial_review"),
                 "no": ("refund_no", "refund_exception_review"), "cancelled": ("refund_cancelled", "payment_query"),
                 "possible_noshow": ("refund_possible_noshow", "noshow_claim")}
        self.tr.event("decision", "refund_eligibility", self.name, {"booking": b["booking_id"], "status": b["status"], "decision": dec})
        if dec == "not_yet":
            return self.say("refund_not_yet", status=b["status"], **base)
        key, kind = kinds[dec]
        self.st["pending"] = {"action": "handoff", "args": {"kind": kind, "summary": f"{b['booking_id']} {b['status']}: {redact_pii(text)[:200]}"},
                              "agent": self.name, "display": {}}
        extra = {"d": fmt_date(b["scheduled_date"][:10]), "slot": b["slot"]} if dec == "possible_noshow" else {}
        return self.say(key, **base, **extra)

    def complaint(self, p: Parsed, text: str) -> str:
        if p.booking_id:
            b = self.tools.get_booking(p.booking_id)
            if b and self._decision(b) in ("full", "possible_noshow"):
                return self._refund_for(b, text)
        ticket = self.tools.create_handoff("complaint", redact_pii(text)[:300])
        hours = self.say("human_online" if ticket["human_online"] else "human_offline")
        extra = self.say("overcharge_extra") if re.search(r"overcharg|more\s*than|extra|zyada|ghalat", text, re.I) else ""
        return self.say("complaint", tid=ticket["ticket_id"], hours=hours, extra=extra)

    def urgent(self, p: Parsed, text: str) -> str:
        ticket = self.tools.create_handoff("urgent_safety", redact_pii(text)[:300])
        self.tr.event("guardrail", "urgent_escalation", self.name, {"ticket": ticket["ticket_id"]})
        return self.say("urgent_medical" if _MEDICAL.search(text) else "urgent_safety", tid=ticket["ticket_id"])

    # ------------------------------------------------------------ wallet payments
    def pay(self, p: Parsed, text: str) -> str:
        if p.amount and not p.booking_id:
            blocked = self.spend_block(p.amount)
            if blocked:
                return blocked
        b, reply = self.pick_booking(p, "pay", lambda b: b["status"] == "Confirmed" and b["payment_status"] == "Unpaid",
                                     "pay_none", "pay_choose", "pay_need_booking")
        if reply:
            if not p.booking_id and "pay_none" not in reply and self.st.get("await_booking_for") == "pay":
                self.st["pay_amount"] = p.amount
            return reply
        self.st["await_booking_for"] = None
        amount = p.amount or self.st.pop("pay_amount", None) or b["est_min_pkr"]
        if b["source"] != "concierge" or b["status"] != "Confirmed":
            return self.say("pay_not_payable", bid=b["booking_id"])
        if b["payment_status"] != "Unpaid":
            return self.say("pay_already", bid=b["booking_id"])
        if amount > b["est_max_pkr"]:
            return self.say("pay_above_quote", amt=amount, pmax=b["est_max_pkr"])
        add = 0 if b["session_id"] == self.sid else amount
        blocked = self.spend_block(add)
        if blocked:
            return blocked
        bal = db.wallet_balance(self.cid)
        if bal < amount:
            return self.say("pay_insufficient", bal=bal, amt=amount)
        args = {"customer_id": self.cid, "booking_id": b["booking_id"], "amount": int(amount)}
        self.set_pending("wallet_charge", args, {"service": b["service_name"], "bal": bal})
        return self.say("pay_confirm", amt=amount, bal=bal, bid=b["booking_id"], service=b["service_name"])

    def my_bookings(self) -> str:
        rows = self.tools.list_bookings(5)
        if not rows:
            return self.say("bookings_empty")
        lines = "\n".join(f"- {r['booking_id']}: {r['service_name']}, {fmt_date(r['scheduled_date'])} {r['slot']}, {r['area']} - "
                          f"{r['status']}, {r['payment_status']}" for r in rows)
        return self.say("bookings_header") + "\n" + lines

    # ------------------------------------------------------------ execution after explicit YES
    def execute(self, pend: dict, grant) -> str:
        a, args = pend["action"], pend["args"]
        if a == "handoff":
            ticket = self.tools.create_handoff(args["kind"], args["summary"])
            return self.say("ticket_opened", tid=ticket["ticket_id"],
                            hours=self.say("human_online" if ticket["human_online"] else "human_offline"))
        if a == "wallet_charge":
            try:
                r = self.tools.wallet_charge(args["booking_id"], args["amount"], grant)
            except GuardrailError as e:
                self.tr.event("guardrail", e.code, self.name, {"action": a})
                return self.spend_msg()
            except ToolError as e:
                return {"already_paid": self.say("pay_already", bid=args["booking_id"]),
                        "amount_above_quote": self.say("pay_above_quote", amt=args["amount"], pmax=0),
                        "insufficient_balance": self.say("pay_insufficient", bal=db.wallet_balance(self.cid), amt=args["amount"]),
                        }.get(e.code, self.say("pay_not_payable", bid=args["booking_id"]))
            return self.say("paid", amt=args["amount"], bid=args["booking_id"], cid=r["charge_id"], bal=r["new_balance"])
        return self.say("unknown")
