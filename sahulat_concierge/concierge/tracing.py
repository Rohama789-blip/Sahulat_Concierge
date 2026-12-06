"""Tracing + logging. Every agent step and tool call becomes a row in `traces` and a log line (PII-redacted)."""
from __future__ import annotations

import json
import logging
import logging.handlers
import time
from contextlib import contextmanager

from . import config, db
from .guardrails import RedactingFilter, redact_pii

_LOGGER: logging.Logger | None = None


def get_logger() -> logging.Logger:
    global _LOGGER
    if _LOGGER is None:
        config.LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        lg = logging.getLogger("sahulat")
        lg.setLevel(logging.INFO)
        lg.propagate = False
        if not lg.handlers:
            h = logging.handlers.RotatingFileHandler(config.LOG_PATH, maxBytes=1_000_000, backupCount=2, encoding="utf-8")
            h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            h.addFilter(RedactingFilter())
            lg.addHandler(h)
        _LOGGER = lg
    return _LOGGER


def _clean(obj):
    """Redact PII recursively before anything is stored or logged."""
    if isinstance(obj, str):
        return redact_pii(obj)
    if isinstance(obj, dict):
        return {k: _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    return obj


class Tracer:
    """Collects events for one session; `turn_events` holds only the events of the current turn (for the UI)."""

    def __init__(self, session_id: str):
        self.session_id = session_id
        self.turn_events: list[dict] = []
        self.log = get_logger()

    def start_turn(self) -> None:
        self.turn_events = []

    def event(self, kind: str, name: str, agent: str = "", detail: dict | None = None,
              latency_ms: float | None = None, level: int = logging.INFO) -> dict:
        detail = _clean(detail or {})
        ev = {"kind": kind, "agent": agent, "name": name, "detail": detail,
              "latency_ms": round(latency_ms, 2) if latency_ms is not None else None}
        self.turn_events.append(ev)
        db.x("INSERT INTO traces(session_id,ts,kind,agent,name,detail,latency_ms) VALUES(?,?,?,?,?,?,?)",
             (self.session_id, db._ts(), kind, agent, name, json.dumps(detail, default=str), ev["latency_ms"]))
        self.log.log(level, "sid=%s kind=%s agent=%s name=%s detail=%s", self.session_id, kind, agent, name,
                     json.dumps(detail, default=str))
        return ev

    @contextmanager
    def tool_span(self, agent: str, tool: str, args: dict):
        t0 = time.perf_counter()
        holder: dict = {}
        try:
            yield holder
            self.event("tool", tool, agent, {"args": args, "result": holder.get("result")},
                       (time.perf_counter() - t0) * 1000)
        except Exception as e:  # the error is traced, then re-raised for the agent to handle
            self.event("error", tool, agent, {"args": args, "error": f"{type(e).__name__}: {e}"},
                       (time.perf_counter() - t0) * 1000, level=logging.WARNING)
            raise
