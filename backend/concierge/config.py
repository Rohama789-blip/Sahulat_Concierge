"""Central configuration. Everything can be overridden with environment variables."""
import os
from datetime import datetime, date, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("SAHULAT_DATA_DIR", ROOT / "data"))
DB_PATH = Path(os.getenv("SAHULAT_DB", ROOT / "storage" / "sahulat.db"))
LOG_PATH = Path(os.getenv("SAHULAT_LOG", ROOT / "logs" / "concierge.log"))

# Guardrail: maximum committed spend (bookings' worst-case estimate + wallet charges) per session.
SESSION_SPEND_LIMIT_PKR = int(os.getenv("SESSION_SPEND_LIMIT_PKR", "15000"))
WALLET_START_BALANCE_PKR = int(os.getenv("WALLET_START_BALANCE_PKR", "20000"))

# Availability data only covers 6-12 Dec 2026, so "now" is anchored inside that window.
WINDOW_START = date(2026, 12, 6)
WINDOW_END = date(2026, 12, 12)


def now() -> datetime:
    """Current time used by the app. SAHULAT_NOW='2026-12-06 10:00' pins it (used by the eval)."""
    pinned = os.getenv("SAHULAT_NOW")
    if pinned:
        return datetime.strptime(pinned, "%Y-%m-%d %H:%M")
    real = datetime.now()
    if WINDOW_START <= real.date() <= WINDOW_END:
        return real
    return datetime.combine(WINDOW_START, time(8, 0))  # outside the window: demo anchor


# Optional LLM (hybrid mode). Disabled unless a provider AND key are present.
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "none").lower()      # none | groq
LLM_API_KEY = os.getenv("GROQ_API_KEY", "")                   # never commit keys; use env / .env
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")
LLM_PRICE_PER_1K_TOKENS_USD = float(os.getenv("LLM_PRICE_PER_1K_TOKENS_USD", "0.0001"))  # assumption, edit to taste
