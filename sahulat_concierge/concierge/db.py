"""SQLite persistence: bookings, per-customer memory, wallet, charges, handoffs, traces, sessions."""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime

from . import config

_LOCK = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings(
  booking_id TEXT PRIMARY KEY, customer_id TEXT, provider_id TEXT, service_id TEXT, service_name TEXT,
  category TEXT, area TEXT, scheduled_date TEXT, slot TEXT, est_min_pkr INTEGER, est_max_pkr INTEGER,
  status TEXT, payment_status TEXT, session_id TEXT, created_at TEXT, cancelled_at TEXT, cancel_fee_pkr INTEGER DEFAULT 0);
CREATE UNIQUE INDEX IF NOT EXISTS uq_slot ON bookings(provider_id, scheduled_date, slot) WHERE status='Confirmed';
CREATE TABLE IF NOT EXISTS memory(customer_id TEXT, key TEXT, value TEXT, updated_at TEXT, PRIMARY KEY(customer_id,key));
CREATE TABLE IF NOT EXISTS wallets(customer_id TEXT PRIMARY KEY, balance_pkr INTEGER);
CREATE TABLE IF NOT EXISTS charges(
  charge_id TEXT PRIMARY KEY, customer_id TEXT, session_id TEXT, booking_id TEXT, amount_pkr INTEGER,
  method TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS handoffs(
  ticket_id TEXT PRIMARY KEY, customer_id TEXT, kind TEXT, summary TEXT, status TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS traces(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, ts TEXT, kind TEXT, agent TEXT, name TEXT,
  detail TEXT, latency_ms REAL);
CREATE TABLE IF NOT EXISTS sessions(session_id TEXT PRIMARY KEY, customer_id TEXT, state TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, ts TEXT, role TEXT, text TEXT);
"""


@contextmanager
def conn():
    with _LOCK:
        config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        c = sqlite3.connect(config.DB_PATH, timeout=10)
        c.row_factory = sqlite3.Row
        try:
            yield c
            c.commit()
        finally:
            c.close()


def init_db() -> None:
    with conn() as c:
        c.executescript(SCHEMA)


def _ts() -> str:
    return datetime.now().isoformat(timespec="seconds")


def q(sql: str, params: tuple = ()) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]


def x(sql: str, params: tuple = ()) -> None:
    with conn() as c:
        c.execute(sql, params)


# ----- memory (per customer, survives restarts)
def mem_set(customer_id: str, key: str, value: str) -> None:
    x("INSERT INTO memory VALUES(?,?,?,?) ON CONFLICT(customer_id,key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
      (customer_id, key, value, _ts()))


def mem_get(customer_id: str) -> dict:
    return {r["key"]: r["value"] for r in q("SELECT key,value FROM memory WHERE customer_id=?", (customer_id,))}


# ----- wallet
def wallet_balance(customer_id: str) -> int:
    with conn() as c:
        c.execute("INSERT OR IGNORE INTO wallets VALUES(?,?)", (customer_id, config.WALLET_START_BALANCE_PKR))
        return c.execute("SELECT balance_pkr FROM wallets WHERE customer_id=?", (customer_id,)).fetchone()[0]


# ----- spend ledger (derived from bookings + charges so it survives restarts)
def session_committed_spend(session_id: str) -> int:
    b = q("SELECT COALESCE(SUM(est_max_pkr),0) s FROM bookings WHERE session_id=? AND status='Confirmed'", (session_id,))[0]["s"]
    c = q("""SELECT COALESCE(SUM(amount_pkr),0) s FROM charges WHERE session_id=? AND (booking_id IS NULL OR booking_id NOT IN
             (SELECT booking_id FROM bookings WHERE session_id=? AND status='Confirmed'))""", (session_id, session_id))[0]["s"]
    return int(b) + int(c)


# ----- session state
def save_session(session_id: str, customer_id: str, state: dict) -> None:
    x("INSERT INTO sessions VALUES(?,?,?,?) ON CONFLICT(session_id) DO UPDATE SET state=excluded.state, updated_at=excluded.updated_at",
      (session_id, customer_id, json.dumps(state, default=str), _ts()))


def load_session(session_id: str) -> dict | None:
    r = q("SELECT customer_id, state FROM sessions WHERE session_id=?", (session_id,))
    return {"customer_id": r[0]["customer_id"], "state": json.loads(r[0]["state"])} if r else None


def add_message(session_id: str, role: str, text: str) -> None:
    x("INSERT INTO messages(session_id,ts,role,text) VALUES(?,?,?,?)", (session_id, _ts(), role, text))
