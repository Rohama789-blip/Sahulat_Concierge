"""Sahulat Concierge backend: JSON API (Flask).

Run:  python app.py   ->  http://127.0.0.1:5000
* API only when deployed on its own (set CORS_ORIGINS to the frontend's URL).
* For local development it also serves ../frontend at "/" (set SERVE_FRONTEND=0 to turn that off).
"""
from __future__ import annotations

import json
import os
import threading
import uuid
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from concierge import config, db
from concierge.data import catalog
from concierge.orchestrator import ENGLISH_ONLY, Orchestrator

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
SERVE_FRONTEND = os.getenv("SERVE_FRONTEND", "1") != "0" and FRONTEND_DIR.is_dir()
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]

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


@app.after_request
def add_cors(resp):
    """Allow the separately hosted frontend to call the API. Restrict with CORS_ORIGINS in production."""
    origin = request.headers.get("Origin", "")
    if "*" in CORS_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = "*"
    elif origin in CORS_ORIGINS:
        resp.headers["Access-Control-Allow-Origin"] = origin
        resp.headers["Vary"] = "Origin"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.route("/api/<path:_any>", methods=["OPTIONS"])
def preflight(_any):
    return ("", 204)


@app.get("/api/health")
def health():
    return jsonify({"status": "ok"})


@app.get("/api/config")
def public_config():
    return jsonify({"spend_limit_pkr": config.SESSION_SPEND_LIMIT_PKR})


if SERVE_FRONTEND:
    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/<path:filename>")
    def frontend_file(filename):
        if filename.startswith("api/"):
            return jsonify({"error": "not found"}), 404
        target = (FRONTEND_DIR / filename).resolve()
        if FRONTEND_DIR.resolve() not in target.parents and target != FRONTEND_DIR.resolve():
            return jsonify({"error": "not found"}), 404
        if target.is_dir():
            filename = f"{filename.rstrip('/')}/index.html"
        elif not target.exists() and (FRONTEND_DIR / f"{filename}.html").exists():
            filename = f"{filename}.html"                       # clean URLs: /chat -> chat.html
        if not (FRONTEND_DIR / filename).exists():
            return send_from_directory(FRONTEND_DIR, "index.html"), 404
        return send_from_directory(FRONTEND_DIR, filename)


@app.get("/api/customers")
def customers():
    c = catalog().customers.reset_index().head(40)
    return jsonify([{"id": r.customer_id, "area": r.area, "lang": "English" if r.customer_id in ENGLISH_ONLY else r.preferred_language} for r in c.itertuples()])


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


@app.get("/api/policies")
def policies():
    """The Sahulat help-centre FAQ as sections (read from the same file the Policy agent is grounded in)."""
    sections, cur = [], None
    for line in (config.DATA_DIR / "sahulat_policies_faq.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            cur = {"title": line[3:].strip(), "items": []}
            sections.append(cur)
        elif line.startswith("- ") and cur:
            cur["items"].append(line[2:].strip())
    return jsonify({"sections": sections})


@app.get("/api/wallet")
def wallet():
    cid, sid = request.args.get("customer_id", ""), request.args.get("session_id", "")
    if not db.q("SELECT 1 FROM sessions WHERE customer_id=? LIMIT 1", (cid,)) and cid not in set(catalog().customers.index):
        return jsonify({"error": "Unknown customer ID"}), 400
    return jsonify({"balance": db.wallet_balance(cid), "limit": config.SESSION_SPEND_LIMIT_PKR,
                    "spent": db.session_committed_spend(sid) if sid else 0, "memory": db.mem_get(cid),
                    "charges": db.q("SELECT charge_id,booking_id,amount_pkr,method,created_at FROM charges WHERE customer_id=? ORDER BY created_at DESC", (cid,))})


@app.get("/api/trace")
def trace():
    sid = request.args.get("session_id", "")
    rows = db.q("SELECT ts,kind,agent,name,detail,latency_ms FROM traces WHERE session_id=? ORDER BY id DESC LIMIT 300", (sid,))[::-1]
    for r in rows:
        try:
            r["detail"] = json.loads(r["detail"])
        except (TypeError, ValueError):
            pass
    return jsonify({"events": rows})


@app.get("/api/eval")
def evaluation():
    """Latest 10-scenario evaluation results (written by `python -m eval.run_eval`)."""
    p = Path(__file__).resolve().parent / "eval" / "results.json"
    return jsonify({"results": json.loads(p.read_text(encoding="utf-8")) if p.exists() else []})


@app.get("/api/logs")
def logs():
    p = config.LOG_PATH
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()[-80:] if p.exists() else []
    return jsonify({"lines": lines})


if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=False)
