"""Tools available to the agents. Each call is traced (args redacted, latency measured).

Money / booking tools re-verify the user's confirmation grant themselves (defence in depth),
so even a buggy agent cannot book or charge without an explicit 'yes'.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta

from . import config, db
from .data import catalog
from .guardrails import Grant, GuardrailError, check_spend, verify_grant
from .policy_rag import index as policy_index


class ToolError(Exception):
    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


class Tools:
    def __init__(self, tracer, session_id: str, customer_id: str):
        self.tracer, self.session_id, self.customer_id = tracer, session_id, customer_id
        self.agent = "Orchestrator"  # set by the orchestrator before dispatching to a specialist
        self.cat = catalog()

    # ------------------------------------------------------------------ read-only tools
    def provider_search(self, service_id: str, area: str) -> list[dict]:
        args = {"service_id": service_id, "area": area}
        with self.tracer.tool_span(self.agent, "provider_search", args) as h:
            p = self.cat.providers
            rows = p[(p.service_id == service_id) & p.areas_served.apply(lambda s: area in s.split(";"))]
            rows = rows.sort_values(["verified", "rating_avg", "years_experience"], ascending=False)
            out = rows[["provider_id", "provider_name", "rating_avg", "years_experience", "verified"]].to_dict("records")
            h["result"] = {"count": len(out)}
            return out

    def _taken(self, date_s: str) -> set[tuple]:
        return {(r["provider_id"], r["slot"]) for r in
                db.q("SELECT provider_id, slot FROM bookings WHERE scheduled_date=? AND status='Confirmed'", (date_s,))}

    def check_availability(self, provider_ids: list[str], date_s: str | None = None,
                           time_range: tuple[int, int] | None = None) -> dict:
        """With date: {provider_id: [slots]}. Without date: {date: free_slot_count} for the whole window."""
        args = {"providers": len(provider_ids), "date": date_s, "time_range": time_range}
        with self.tracer.tool_span(self.agent, "check_availability", args) as h:
            av = self.cat.avail[self.cat.avail.provider_id.isin(provider_ids)]
            now = config.now()
            if date_s is None:
                res: dict = {}
                for d, grp in av.groupby("date"):
                    taken = self._taken(d)
                    n = sum(1 for _, r in grp.iterrows() if (r.provider_id, r.slot) not in taken
                            and datetime.strptime(f"{d} {r.slot}", "%Y-%m-%d %H:%M") > now)
                    if n:
                        res[d] = n
                h["result"] = {"dates": res}
                return res
            taken = self._taken(date_s)
            res = {}
            for _, r in av[av.date == date_s].iterrows():
                if (r.provider_id, r.slot) in taken:
                    continue
                if datetime.strptime(f"{date_s} {r.slot}", "%Y-%m-%d %H:%M") <= now:
                    continue
                hr = int(r.slot[:2])
                if time_range and not (time_range[0] <= hr < time_range[1]):
                    continue
                res.setdefault(r.provider_id, []).append(r.slot)
            res = {k: sorted(v) for k, v in res.items()}
            h["result"] = {"providers_with_slots": len(res)}
            return res

    def retrieve_policy(self, query: str, k: int = 2) -> list[dict]:
        with self.tracer.tool_span(self.agent, "retrieve_policy", {"query": query}) as h:
            hits = policy_index().search(query, k)
            h["result"] = {"hits": [(x["section"], x["score"]) for x in hits]}
            return hits

    def get_booking(self, booking_id: str) -> dict | None:
        """Returns the booking only if it belongs to the current customer (no existence leak otherwise)."""
        with self.tracer.tool_span(self.agent, "get_booking", {"booking_id": booking_id}) as h:
            r = db.q("SELECT * FROM bookings WHERE booking_id=?", (booking_id,))
            if r:
                b = dict(r[0]); b["source"] = "concierge"
            elif booking_id in self.cat.hist:
                hb = self.cat.hist[booking_id]
                b = {"booking_id": booking_id, "customer_id": hb["customer_id"], "provider_id": hb["provider_id"],
                     "service_id": hb["service_id"], "service_name": self.cat.service_name(hb["service_id"]),
                     "category": self.cat.category(hb["service_id"]), "area": hb["area"],
                     "scheduled_date": hb["scheduled_for"], "slot": "", "est_min_pkr": hb["quoted_price_pkr"],
                     "est_max_pkr": hb["quoted_price_pkr"], "status": hb["status"], "payment_status": "n/a",
                     "source": "history"}
            else:
                b = None
            if b and b["customer_id"] != self.customer_id:
                b = None
            h["result"] = {"found": b is not None, "status": b["status"] if b else None}
            return b

    def list_bookings(self, limit: int = 5) -> list[dict]:
        with self.tracer.tool_span(self.agent, "list_bookings", {"limit": limit}) as h:
            rows = db.q("SELECT * FROM bookings WHERE customer_id=? ORDER BY created_at DESC, booking_id DESC LIMIT ?",
                        (self.customer_id, limit))
            for r in rows:
                r["source"] = "concierge"
            h["result"] = {"count": len(rows)}
            return rows

    def cancellation_quote(self, b: dict) -> dict:
        """Policy: free until 2h before the slot; late fee PKR 200 for home services, none for health/education."""
        slot_dt = datetime.strptime(f"{b['scheduled_date']} {b['slot']}", "%Y-%m-%d %H:%M")
        free = slot_dt - config.now() >= timedelta(hours=2)
        fee = 0 if (free or b["category"] != "Home Services") else 200
        return {"free": free, "fee_pkr": fee}

    # ------------------------------------------------------------------ guarded write tools
    def create_booking(self, provider_id: str, service_id: str, area: str, date_s: str, slot: str,
                       grant: Grant | None) -> dict:
        args = {"customer_id": self.customer_id, "provider_id": provider_id, "service_id": service_id,
                "area": area, "date": date_s, "slot": slot}
        with self.tracer.tool_span(self.agent, "create_booking", args) as h:
            verify_grant(grant, self.session_id, "create_booking", args)
            svc = self.cat.services[service_id]
            slot_dt = datetime.strptime(f"{date_s} {slot}", "%Y-%m-%d %H:%M")
            if slot_dt <= config.now():
                raise ToolError("slot_in_past")
            av = self.cat.avail
            if av[(av.provider_id == provider_id) & (av.date == date_s) & (av.slot == slot)].empty:
                raise ToolError("slot_not_offered")
            ok, remaining = check_spend(db.session_committed_spend(self.session_id), svc["max_price_pkr"])
            if not ok:
                raise GuardrailError("spend_limit", f"remaining {remaining}")
            with db.conn() as c:
                n = c.execute("SELECT COALESCE(MAX(CAST(SUBSTR(booking_id,3) AS INTEGER)),0)+1 FROM bookings").fetchone()[0]
                bid = f"SB{n:06d}"
                try:
                    c.execute("INSERT INTO bookings VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                              (bid, self.customer_id, provider_id, service_id, svc["service_name"], svc["category"], area,
                               date_s, slot, svc["min_price_pkr"], svc["max_price_pkr"], "Confirmed", "Unpaid",
                               self.session_id, db._ts(), None, 0))
                except sqlite3.IntegrityError:
                    raise ToolError("slot_taken")
            h["result"] = {"booking_id": bid}
            return {"booking_id": bid, "est_min": svc["min_price_pkr"], "est_max": svc["max_price_pkr"]}

    def cancel_booking(self, booking_id: str, grant: Grant | None) -> dict:
        args = {"customer_id": self.customer_id, "booking_id": booking_id}
        with self.tracer.tool_span(self.agent, "cancel_booking", args) as h:
            verify_grant(grant, self.session_id, "cancel_booking", args)
            b = self.get_booking(booking_id)
            if not b or b["source"] != "concierge" or b["status"] != "Confirmed":
                raise ToolError("not_cancellable")
            quote = self.cancellation_quote(b)
            paid = db.q("SELECT COALESCE(SUM(amount_pkr),0) s FROM charges WHERE booking_id=?", (booking_id,))[0]["s"]
            refund = max(int(paid) - quote["fee_pkr"], 0) if paid > 0 else 0
            db.x("UPDATE bookings SET status='Cancelled', cancelled_at=?, cancel_fee_pkr=?, payment_status=? WHERE booking_id=?",
                 (db._ts(), quote["fee_pkr"], "Refunded (Wallet)" if refund else b["payment_status"], booking_id))
            if refund:  # simulated reversal of the wallet advance (negative charge keeps the spend ledger balanced)
                n = db.q("SELECT COUNT(*)+1 n FROM charges")[0]["n"]
                db.x("UPDATE wallets SET balance_pkr=balance_pkr+? WHERE customer_id=?", (refund, self.customer_id))
                db.x("INSERT INTO charges VALUES(?,?,?,?,?,?,?)", (f"CH{n:06d}", self.customer_id, self.session_id,
                     booking_id, -refund, "Wallet reversal", db._ts()))
            h["result"] = {"cancelled": booking_id, "fee": quote["fee_pkr"], "wallet_refund": refund}
            return {**quote, "wallet_refund": refund}

    def wallet_charge(self, booking_id: str, amount: int, grant: Grant | None) -> dict:
        """Simulated Sahulat Wallet charge (no real money moves)."""
        args = {"customer_id": self.customer_id, "booking_id": booking_id, "amount": int(amount)}
        with self.tracer.tool_span(self.agent, "wallet_charge", args) as h:
            verify_grant(grant, self.session_id, "wallet_charge", args)
            b = self.get_booking(booking_id)
            if not b or b["source"] != "concierge" or b["status"] != "Confirmed":
                raise ToolError("booking_not_payable")
            if b["payment_status"] != "Unpaid":
                raise ToolError("already_paid")
            if not (0 < amount <= b["est_max_pkr"]):
                raise ToolError("amount_above_quote")
            add = 0 if b["session_id"] == self.session_id else amount  # in-session bookings are already counted
            ok, remaining = check_spend(db.session_committed_spend(self.session_id), add)
            if not ok:
                raise GuardrailError("spend_limit", f"remaining {remaining}")
            balance = db.wallet_balance(self.customer_id)
            if balance < amount:
                raise ToolError("insufficient_balance", str(balance))
            n = db.q("SELECT COUNT(*)+1 n FROM charges")[0]["n"]
            cid = f"CH{n:06d}"
            db.x("UPDATE wallets SET balance_pkr=balance_pkr-? WHERE customer_id=?", (amount, self.customer_id))
            db.x("INSERT INTO charges VALUES(?,?,?,?,?,?,?)",
                 (cid, self.customer_id, self.session_id, booking_id, amount, "Sahulat Wallet", db._ts()))
            db.x("UPDATE bookings SET payment_status='Paid (Wallet advance)' WHERE booking_id=?", (booking_id,))
            h["result"] = {"charge_id": cid, "new_balance": balance - amount}
            return {"charge_id": cid, "new_balance": balance - amount}

    def create_handoff(self, kind: str, summary: str) -> dict:
        """Human-in-the-loop: open a ticket for a human support agent."""
        with self.tracer.tool_span(self.agent, "create_handoff", {"kind": kind}) as h:
            n = db.q("SELECT COUNT(*)+1 n FROM handoffs")[0]["n"]
            tid = f"TKT{n:05d}"
            db.x("INSERT INTO handoffs VALUES(?,?,?,?,?,?)",
                 (tid, self.customer_id, kind, summary[:500], "Open - awaiting human agent", db._ts()))
            hr = config.now().hour
            h["result"] = {"ticket_id": tid}
            return {"ticket_id": tid, "human_online": 9 <= hr < 21}
