"""Flask UI + JSON API for the Sahulat concierge.   Run:  python app.py   ->  http://127.0.0.1:5000"""
from __future__ import annotations

import threading
import uuid

from flask import Flask, jsonify, render_template, request

from concierge import config, db
from concierge.data import catalog
from concierge.orchestrator import Orchestrator

app = Flask(__name__)
_SESSIONS: dict[str, Orchestrator] = {}
_LOCKS: dict[str, threading.Lock] = {}
db.init_db()


def get_orch(sid: str, cid: str) -> Orchestrator:
    key = f"{sid}"
    if key not in _SESSIONS or _SESSIONS[key].cid != cid:
        _SESSIONS[key] = Orchestrator(sid, cid)      # rebuilds state from SQLite if the session already exists
        _LOCKS.setdefault(key, threading.Lock())
    return _SESSIONS[key]


@app.get("/")
def index():
    return render_template("index.html", limit=config.SESSION_SPEND_LIMIT_PKR)


@app.get("/api/customers")
def customers():
    c = catalog().customers.reset_index().head(40)
    return jsonify([{"id": r.customer_id, "area": r.area, "lang": r.preferred_language} for r in c.itertuples()])


@app.post("/api/session")
def new_session():
    cid = (request.json or {}).get("customer_id", "")
    try:
        sid = uuid.uuid4().hex[:10]
        o = get_orch(sid, cid)
    except ValueError:
        return jsonify({"error": "Unknown customer ID"}), 400
    return jsonify({"session_id": sid, "snapshot": o.snapshot()})


@app.get("/api/session/<sid>")
def restore(sid):
    s = db.load_session(sid)
    if not s:
        return jsonify({"error": "no such session"}), 404
    o = get_orch(sid, s["customer_id"])
    msgs = db.q("SELECT role, text FROM messages WHERE session_id=? ORDER BY id", (sid,))
    return jsonify({"customer_id": s["customer_id"], "messages": msgs, "snapshot": o.snapshot()})


@app.post("/api/chat")
def chat():
    body = request.json or {}
    sid, cid, msg = body.get("session_id", ""), body.get("customer_id", ""), (body.get("message") or "").strip()
    if not msg:
        return jsonify({"error": "Empty message"}), 400
    if len(msg) > 600:
        return jsonify({"error": "Message too long (max 600 characters)"}), 400
    try:
        o = get_orch(sid, cid)
    except ValueError:
        return jsonify({"error": "Unknown customer ID"}), 400
    with _LOCKS[sid]:
        r = o.handle(msg)
    return jsonify({"reply": r.text, "agent": r.agent, "events": r.events, "pending": r.pending,
                    "latency_ms": round(r.latency_ms, 1), "snapshot": o.snapshot()})


@app.get("/api/bookings")
def bookings():
    cid = request.args.get("customer_id", "")
    return jsonify({"bookings": db.q("SELECT booking_id,service_name,area,scheduled_date,slot,est_min_pkr,est_max_pkr,status,payment_status "
                                     "FROM bookings WHERE customer_id=? ORDER BY created_at DESC", (cid,)),
                    "tickets": db.q("SELECT ticket_id,kind,status FROM handoffs WHERE customer_id=? ORDER BY created_at DESC", (cid,)),
                    "charges": db.q("SELECT charge_id,booking_id,amount_pkr,method FROM charges WHERE customer_id=? ORDER BY created_at DESC", (cid,))})


@app.get("/api/logs")
def logs():
    p = config.LOG_PATH
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()[-80:] if p.exists() else []
    return jsonify({"lines": lines})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
