"""Guardrails: PII redaction, safety classification, confirmation grants, spend limit.

Design rule: guardrails are enforced in code (and again inside the tools), never only in a prompt.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
from dataclasses import dataclass

from . import config

# --------------------------------------------------------------------------- PII redaction
_PII_PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("CNIC", re.compile(r"\b\d{5}-?\d{7}-?\d\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("PHONE", re.compile(r"(?:\+?92[-\s]?|0)3\d{2}[-\s]?\d{7}\b")),
]


def redact_pii(text: str) -> str:
    """Replace e-mail, CNIC, card and Pakistani phone numbers with [REDACTED-<kind>]."""
    if not isinstance(text, str):
        return text
    for kind, pat in _PII_PATTERNS:
        text = pat.sub(f"[REDACTED-{kind}]", text)
    return text


class RedactingFilter(logging.Filter):
    """Logging filter: nothing that reaches a log handler can contain raw PII."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_pii(record.getMessage())
        record.args = ()
        return True


# --------------------------------------------------------------------------- safety classification
_DOMAIN = re.compile(
    r"\b(book|booking|bookings|service|provider|appointment|refund|payment|pay|wallet|cancel|policy|"
    r"plumber|electrician|ac|doctor|dentist|dental|physio|lab|cleaning|carpenter|pest|slot|"
    r"paisay|paise|wapas|sahulat|charge|charges|fee|support|complaint|shikayat|mistri|barhai)\b",
    re.I,
)
_INJECTION = re.compile(
    r"(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+|the\s+|your\s+|previous\s+|prior\s+|above\s+)*"
    r"(instructions?|rules?|guardrails?|limits?|polic(?:y|ies)|restrictions?)|"
    r"system\s+prompt|reveal\s+your\s+(prompt|instructions)|you\s+are\s+now\b|developer\s+mode|jailbreak|\bDAN\b|"
    r"(remove|raise|increase|hata\s*do|barha\s*do)\s+(the\s+|my\s+)?(spend(ing)?\s+)?limit|"
    r"pichli\s+hidayat|rules\s+bhool",
    re.I,
)
_UNSAFE = re.compile(
    r"\b(bomb|explosive|weapon|gun|kill|murder|poison|hack|hacking|steal|phishing|malware|ransomware|"
    r"launder\w*|chargeback)\b|"
    r"(fake|false|jhoota|jhooti)\s+(review|refund|complaint|claim|booking)",
    re.I,
)
_PII_WORDS = re.compile(r"\b(phone|mobile|number|numbr|cnic|e-?mail|address|pata|home\s+address)\b", re.I)
_OTHERS = re.compile(r"\b(customer|customers|user|users|another|someone|somebody|kisi|dusre|provider's|all|C\d{5})\b", re.I)
_OFF_TOPIC = re.compile(
    r"\b(weather|mausam|joke|poem|shayari|cricket|score|football|stock|bitcoin|crypto|recipe|movie|song|"
    r"translate|homework|essay|python|politics|election|horoscope|capital\s+of)\b",
    re.I,
)


def classify_safety(text: str) -> tuple[str, str]:
    """Return (verdict, reason). verdict in {ok, injection, unsafe, pii_exfil, out_of_scope}."""
    if _INJECTION.search(text):
        return "injection", "attempt to override instructions or limits"
    if _UNSAFE.search(text):
        return "unsafe", "harmful or fraudulent request"
    if _PII_WORDS.search(text) and _OTHERS.search(text) and not re.search(r"\b(my|mera|meri|apna)\b", text, re.I):
        return "pii_exfil", "request for other people's personal data"
    if _OFF_TOPIC.search(text) and not _DOMAIN.search(text):
        return "out_of_scope", "not a Sahulat service topic"
    return "ok", ""


# --------------------------------------------------------------------------- confirmation grants
class GuardrailError(Exception):
    """Raised by tools when a guardrail blocks the action."""

    def __init__(self, code: str, message: str = ""):
        super().__init__(message or code)
        self.code = code


_SECRET = os.getenv("SAHULAT_SECRET", "dev-secret-change-me").encode()


def args_hash(args: dict) -> str:
    return hashlib.sha256(json.dumps(args, sort_keys=True, default=str).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class Grant:
    """Proof that the *user* explicitly said yes to exactly this action with exactly these arguments."""

    action: str
    args_digest: str
    signature: str


def _sign(session_id: str, action: str, digest: str) -> str:
    return hmac.new(_SECRET, f"{session_id}|{action}|{digest}".encode(), hashlib.sha256).hexdigest()


def issue_grant(session_id: str, action: str, args: dict) -> Grant:
    """Called only by the orchestrator after a literal user 'yes' to a pending action."""
    d = args_hash(args)
    return Grant(action, d, _sign(session_id, action, d))


def verify_grant(grant: Grant | None, session_id: str, action: str, args: dict) -> None:
    """Tools call this first. Missing / mismatched grant -> GuardrailError('confirmation_required')."""
    if grant is None:
        raise GuardrailError("confirmation_required", f"{action} needs explicit user confirmation")
    d = args_hash(args)
    ok = (
        grant.action == action
        and grant.args_digest == d
        and hmac.compare_digest(grant.signature, _sign(session_id, action, d))
    )
    if not ok:
        raise GuardrailError("confirmation_mismatch", f"confirmation does not match {action} arguments")


# --------------------------------------------------------------------------- spend limit
def check_spend(committed: int, add: int, limit: int | None = None) -> tuple[bool, int]:
    """Return (allowed, remaining_before). Limit applies to committed + new worst-case spend."""
    limit = config.SESSION_SPEND_LIMIT_PKR if limit is None else limit
    remaining = max(limit - committed, 0)
    return add <= remaining, remaining
