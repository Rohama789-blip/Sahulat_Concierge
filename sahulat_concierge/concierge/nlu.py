"""Rule-based NLU for English + Roman Urdu: intent, entities, language.

Why rules first: booking/payment paths must be predictable and testable. An optional LLM
(llm.py) is used only as a fallback when the rules return intent='unknown'.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

from . import config
from .data import catalog

# ------------------------------------------------------------------ vocabularies
SERVICE_PATTERNS: list[tuple[str, str]] = [
    ("S001", r"\b(ac|a\.c|air\s*condition\w*)\b"),
    ("S002", r"electrician|wiring|bijli\s*(wala|mistri|ka\s*kaam)|\bswitch(es)?\b"),
    ("S003", r"plumb\w*|nalka|\bpipe\w*|\bleak\w*|\bgeyser\b"),
    ("S004", r"deep\s*clean\w*|\bclean(ing)?\b|safai"),
    ("S005", r"carpent\w*|barhai|furniture|darwaza"),
    ("S006", r"pest|keer(ay|e)|cockroach\w*|deemak|termite\w*|macchar"),
    ("S007", r"\bdoctor\b|\bdr\.?\b|\bgp\b|consultation|physician|\bchecku?p\b|bukhar|tabiyat"),
    ("S008", r"lab\s*test|blood\s*test|\bcbc\b|\blab\b|sample\s*collection"),
    ("S009", r"physio\w*"),
    ("S010", r"dentist|dental|\bdant\b|teeth|tooth"),
]
UNSUPPORTED = re.compile(r"\b(bills?|top-?up|recharge|tutor\w*|tuition|coding\s*class|quran\s*tutor)\b", re.I)
AREA_ALIASES = {"gulshan": "Gulshan-e-Iqbal", "gulshan-e-iqbal": "Gulshan-e-Iqbal", "gulshan e iqbal": "Gulshan-e-Iqbal",
                "johar": "Gulistan-e-Johar", "gulistan": "Gulistan-e-Johar", "gulistan-e-johar": "Gulistan-e-Johar",
                "gulistan e johar": "Gulistan-e-Johar", "fb area": "FB Area", "f.b. area": "FB Area", "f b area": "FB Area",
                "north nazimabad": "North Nazimabad", "n nazimabad": "North Nazimabad", "nazimabad": "Nazimabad",
                "pechs": "PECHS", "p.e.c.h.s": "PECHS", "dha": "DHA", "defence": "DHA", "clifton": "Clifton",
                "saddar": "Saddar", "malir": "Malir", "lyari": "Lyari", "korangi": "Korangi"}
MONTHS = {m: i + 1 for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
ROMAN_URDU_MARKERS = set("""mujhe mujhey chahiye chahiyeh kal aaj kar karo kardo karna karwana karwani do hai hain ka ki ke mein main
 aap apna apni mera meri mere nahi nahin haan han ji jee bhai theek thik paisay paise wapas kitna kitne kitni
 bata batao dikhao subah shaam raat dopehar baje kab kahan se par ko ye yeh wo woh abhi bulao bulana kharab
 shikayat mujhay hoga hogi karen kijiye kijye bilkul zaroor shukriya aaya aya wala wali""".split())

YES_CORE = {"yes", "yeah", "yep", "yup", "ok", "okay", "sure", "confirm", "confirmed", "haan", "han", "ji", "jee",
            "kar", "kardo", "theek", "thik", "bilkul", "zaroor", "y"}
YES_EXTRA = {"please", "hai", "do", "book", "it", "go", "ahead", "karo", "pay"}
NO_CORE = {"no", "nahi", "nahin", "nope", "na", "stop", "mat", "rehne", "ruko", "wait", "nevermind", "cancel", "abort"}
NO_EXTRA = {"karo", "do", "thanks", "it", "mind", "never", "abhi", "rehne", "dont", "don't", "please"}

_ORD = {"first": 1, "1st": 1, "pehla": 1, "pehli": 1, "second": 2, "2nd": 2, "doosra": 2, "dusra": 2, "doosri": 2,
        "third": 3, "3rd": 3, "teesra": 3, "teesri": 3, "fourth": 4, "4th": 4, "chotha": 4}


@dataclass
class Parsed:
    intent: str = "unknown"
    service_id: str | None = None
    area: str | None = None
    date: str | None = None            # ISO date
    date_text: str | None = None       # raw date phrase if it could not be mapped inside the window
    time_range: tuple[int, int] | None = None
    exact_hour: int | None = None
    booking_id: str | None = None
    amount: int | None = None
    choice: int | None = None
    yes: bool = False
    no: bool = False
    skip_confirm: bool = False
    verified_only: bool = False
    is_question: bool = False
    lang: str | None = None            # 'en' | 'ur' if the message itself is decisive, else None
    entities_found: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ helpers
def _words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def detect_lang(text: str) -> str | None:
    """'ur' (Roman Urdu / Urdu script) or 'en' when decisive, None for short ambiguous messages."""
    if re.search(r"[\u0600-\u06FF]", text):
        return "ur"
    ws = _words(text)
    hits = sum(1 for w in ws if w in ROMAN_URDU_MARKERS)
    if hits >= 2 or (hits == 1 and len(ws) <= 3 and ws[0] in ROMAN_URDU_MARKERS and ws[0] not in {"do", "ka", "ki", "ke", "se"}):
        return "ur"
    if len(ws) >= 4 and hits == 0:
        return "en"
    return None


def is_yes(text: str) -> bool:
    ws = re.findall(r"[a-z']+", text.lower())
    return bool(ws) and len(ws) <= 4 and all(w in YES_CORE | YES_EXTRA for w in ws) and any(w in YES_CORE for w in ws)


def is_no(text: str) -> bool:
    ws = re.findall(r"[a-z']+", text.lower())
    return bool(ws) and len(ws) <= 4 and all(w in NO_CORE | NO_EXTRA for w in ws) and any(w in NO_CORE for w in ws)


def find_service(text: str) -> str | None:
    for sid, pat in SERVICE_PATTERNS:
        if re.search(pat, text, re.I):
            return sid
    return None


def find_area(text: str) -> str | None:
    t = text.lower()
    known = set(catalog().areas)
    for alias in sorted(AREA_ALIASES, key=len, reverse=True):
        if re.search(rf"(?<![a-z]){re.escape(alias)}(?![a-z])", t) and AREA_ALIASES[alias] in known:
            return AREA_ALIASES[alias]
    return None


def find_date(text: str, today: date) -> tuple[str | None, str | None]:
    """Return (iso_date, raw_phrase). iso_date is None when no date was given; phrase is kept for messaging."""
    t = text.lower()
    m = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", t)
    if m:
        try:
            d = date(int(m[1]), int(m[2]), int(m[3]))
            return d.isoformat(), m[0]
        except ValueError:
            return None, m[0]
    mon = "|".join(MONTHS) 
    m = re.search(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:of\s+)?({mon})[a-z]*\b", t) or None
    m2 = re.search(rf"\b({mon})[a-z]*\s+(\d{{1,2}})(?:st|nd|rd|th)?\b", t)
    if m or m2:
        day, month = (int(m[1]), MONTHS[m[2]]) if m else (int(m2[2]), MONTHS[m2[1]])
        year = today.year if (month, day) >= (today.month, today.day) else today.year + 1
        try:
            return date(year, month, day).isoformat(), (m or m2)[0]
        except ValueError:
            return None, (m or m2)[0]
    if re.search(r"\b(day\s*after\s*tomorrow|parson|parsoon)\b", t):
        return (today + timedelta(days=2)).isoformat(), "day after tomorrow"
    if re.search(r"\b(tomorrow|tmrw|tomorow|kal|kl)\b", t):
        return (today + timedelta(days=1)).isoformat(), "tomorrow"
    if re.search(r"\b(today|aaj|aj|abhi)\b", t):
        return today.isoformat(), "today"
    for i, wd in enumerate(WEEKDAYS):
        if re.search(rf"\b{wd}\b", t):
            delta = (i - today.weekday()) % 7
            return (today + timedelta(days=delta)).isoformat(), wd
    return None, None


def find_time(text: str) -> tuple[tuple[int, int] | None, int | None]:
    """Return (hour_range, exact_hour). Slots are hourly so '3pm' -> (15,16)."""
    t = text.lower()
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", t)
    if m:
        h = int(m[1]) % 12 + (12 if m[3] == "pm" else 0)
        return (h, h + 1), h
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(?:baje|bje|o'?clock)\b", t)
    if m:
        h = int(m[1])
        h = h + 12 if 1 <= h <= 6 else h        # heuristic: '5 baje' means 17:00, '9 baje' means 09:00
        return (h, h + 1), h
    m = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", t)
    if m:
        h = int(m[1])
        return (h, h + 1), h
    if re.search(r"\b(morning|subah|subha)\b", t):
        return (6, 12), None
    if re.search(r"\b(afternoon|dopehar|dupehar|dopahar)\b", t):
        return (12, 16), None
    if re.search(r"\b(evening|shaam|sham)\b", t):
        return (16, 20), None
    if re.search(r"\b(night|raat)\b", t):
        return (19, 24), None
    return None, None


# ------------------------------------------------------------------ intent rules
_URGENT = re.compile(
    r"\b(emergency|chest\s*pain|heart\s*attack|bleeding|unconscious|behosh|can'?t\s*breathe|saans\s*(nahi|nahin)|ambulance|"
    r"stroke|overdose|gas\s*leak|short\s*circuit|electrocut\w*|sparking|harass\w*|threat\w*|dhamki|molest\w*|unsafe|"
    r"inappropriate\s*touch\w*|chheda|badtameezi)\b", re.I)
_CANCEL = re.compile(r"\bcancel\s+(my|the|this|that|it|last|latest|booking|appointment|sb\d|b\d)|\bcancel\s*(kar|karo|kardo|kr)\b|"
                     r"\bbooking\s*cancel\b|\b(mera|meri)\s+\w*\s*cancel", re.I)
_REFUND = re.compile(r"\brefund\w*\b|paisay?\s*wapas|paise?\s*wapas|money\s*back|wapas\s*chahiye", re.I)
_REFUND_REQ = re.compile(r"\b(i\s*(want|need|would\s*like|demand)|give\s*me|chahiye|dilao|dilwao|dila\s*do|do\s*mujhe|request|"
                         r"mujhe)\b|refund\s*(please|do|karo|kar\s*do)", re.I)
_PAY = re.compile(r"wallet\s*se|from\s*(my\s*)?wallet|with\s*(my\s*)?wallet|charge\s*(my|the)?\s*wallet|pay\s*(now|for|rs|pkr|\d)|"
                  r"pay\s*kar|payment\s*kar|\bpay\s*karo|pay\s*kardo|\badvance\b|\bdeduct\b|charge\s*kar|charge\s*karo", re.I)
_COMPLAINT = re.compile(r"complain\w*|shikayat|overcharg\w*|\brude\b|badtameez\w*|misbehav\w*|didn'?t\s*(show|come|arrive)|"
                        r"never\s*(came|showed|arrived)|nahi\s*aaya|nahi\s*aya|nahin\s*aaya|no[- ]?show|poor\s*work|kharab\s*kaam|"
                        r"cheat\w*|charged\s*(me\s*)?(more|extra)|extra\s*(paisay|paise|charge\w*)", re.I)
_MY_BOOKINGS = re.compile(r"\b(my|meri|mere|mera)\s+(recent\s+|upcoming\s+|all\s+|active\s+)?(bookings?|appointments?)\b|\bshow\b.*\bbookings?\b|"
                          r"bookings?\s*(dikhao|dikha|batao|list|history)|booking\s*history", re.I)
_PRICE = re.compile(r"\b(price|prices|pricing|rate|rates|cost|kitna|kitne|kitni|how\s*much|kharcha|charges)\b", re.I)
_POLICY = re.compile(r"\b(policy|policies|refund\w*|cancel\w*|reschedul\w*|fees?|verified|female|support\s*hours?|human\s*(agent|support)?|"
                     r"raast|jazzcash|easypaisa|payment\s*methods?|accepted|how\s*long|kitne\s*din|kab\s*tak|quote|safety|escalat\w*|"
                     r"working\s*hours|reversed?|deducted|lady|aurat|khatoon|payment\s*fail\w*|kat\s*gaye|kat\s*gaya)\b", re.I)
_BOOK = re.compile(r"\b(book|booking|appointment|schedule|chahiye|need|want|bulana|bulao|karwana|karwani|require|looking\s*for|"
                   r"arrange|send\s*someone)\b", re.I)
_GREET = re.compile(r"^\s*(hi|hello|hey|salam|salaam|assalam\w*|aoa|good\s*(morning|evening|afternoon))\b|how\s*are\s*you|kaise\s*ho|kya\s*haal", re.I)
_THANKS = re.compile(r"\b(thanks|thank\s*you|shukriya|jazak\w*|thx)\b", re.I)
_HELP = re.compile(r"\b(help|what\s*can\s*you\s*do|kya\s*kar\s*sakte|madad|options)\b", re.I)
_SKIP_CONFIRM = re.compile(r"without\s*(asking|confirm\w*)|don'?t\s*(ask|confirm)|no\s*need\s*(to\s*)?(ask|confirm)|"
                           r"bina\s*(pooche|puchay|confirm)|confirm\s*kiye\s*(baghair|bina)|just\s*book|seedha\s*book|auto[- ]?book", re.I)
_INTERROG = re.compile(r"^\s*(can|could|what|how|is|are|do|does|will|when|where|why|kya|kaise|kitna|kab|kyun|kahan)\b", re.I)


def parse(text: str, ctx: dict | None = None) -> Parsed:
    ctx = ctx or {}
    p = Parsed()
    raw = text.strip()
    today = config.now().date()
    p.lang = detect_lang(raw)
    p.yes, p.no = is_yes(raw), is_no(raw)
    p.is_question = "?" in raw or bool(_INTERROG.match(raw))
    p.skip_confirm = bool(_SKIP_CONFIRM.search(raw))
    p.verified_only = bool(re.search(r"verified\s*(only|provider)|only\s*verified", raw, re.I))

    m = re.search(r"\b(SB\d{6}|B\d{6})\b", raw, re.I)
    p.booking_id = m[1].upper() if m else None
    scrub = re.sub(r"\b(SB\d{6}|B\d{6})\b", " ", raw, flags=re.I)

    p.service_id = find_service(scrub)
    p.area = find_area(scrub)
    p.date, p.date_text = find_date(scrub, today)
    p.time_range, p.exact_hour = find_time(scrub)
    if p.service_id: p.entities_found.append("service")
    if p.area: p.entities_found.append("area")
    if p.date or p.date_text: p.entities_found.append("date")
    if p.time_range: p.entities_found.append("time")

    # amounts: a 3-6 digit number that is not part of a time / date
    no_time = re.sub(r"\b\d{1,2}(:\d{2})?\s*(am|pm|baje|bje)\b|\b\d{1,2}:\d{2}\b|\b\d{4}-\d{2}-\d{2}\b", " ", scrub, flags=re.I)
    am = re.search(r"(?:rs\.?|pkr|rupees?)\s*(\d[\d,]*)|(\d[\d,]*)\s*(?:rs\.?|pkr|rupees?|rupay|rupaye)", no_time, re.I) \
        or re.search(r"\b(\d{3,6})\b", no_time)
    if am:
        p.amount = int(next(g for g in am.groups() if g).replace(",", ""))

    # choice among listed options
    if ctx.get("awaiting") in {"choice", "slot"}:
        cm = re.match(r"^\s*(?:option\s*|number\s*|no\.?\s*|#)?([1-5])\b(?!\s*(?:am|pm|baje|:|\d))", scrub, re.I) \
            or re.search(r"\b(?:option|number|no\.?|#)\s*([1-5])\b", scrub, re.I)
        if cm:
            p.choice = int(cm[1])
        else:
            for w in _words(scrub):
                if w in _ORD:
                    p.choice = _ORD[w]
                    break
        if ctx.get("awaiting") == "slot" and p.choice is None and p.exact_hour is None and p.time_range is None:
            pass

    # ---------------- intent (ordered, first match wins)
    if _URGENT.search(raw):
        p.intent = "urgent_safety"
    elif p.yes and not p.service_id:
        p.intent = "yes"
    elif p.no and not p.service_id:
        p.intent = "no"
    elif _CANCEL.search(raw) and (not p.is_question or p.booking_id):
        p.intent = "cancel_booking"
    elif _REFUND.search(raw) and (p.booking_id or (_REFUND_REQ.search(raw) and not p.is_question)):
        p.intent = "refund_request"
    elif _PAY.search(raw) and not (p.is_question and not p.booking_id and not p.amount):
        p.intent = "pay"
    elif _MY_BOOKINGS.search(raw):
        p.intent = "my_bookings"
    elif _COMPLAINT.search(raw):
        p.intent = "complaint"
    elif p.service_id and _PRICE.search(raw) and not _BOOK.search(raw):
        p.intent = "price_info"
    elif _POLICY.search(raw) and not (p.service_id and not p.is_question):
        p.intent = "policy_question"
    elif p.service_id or (_BOOK.search(raw) and not UNSUPPORTED.search(raw)):
        p.intent = "book"
    elif UNSUPPORTED.search(raw):
        p.intent = "unsupported_service"
    elif ctx.get("in_flow") and (p.area or p.date or p.date_text or p.time_range or p.choice):
        p.intent = "continue_flow"
    elif _GREET.match(raw):
        p.intent = "greeting"
    elif _THANKS.search(raw):
        p.intent = "thanks"
    elif _HELP.search(raw):
        p.intent = "help"
    elif p.booking_id:
        p.intent = "booking_ref"
    elif p.area:
        p.intent = "set_area"
    else:
        p.intent = "unknown"
    return p
