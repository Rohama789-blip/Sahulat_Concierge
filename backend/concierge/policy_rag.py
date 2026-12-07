"""Grounded policy retrieval over sahulat_policies_faq.md.

Extractive on purpose: the assistant can only return sentences that exist in the policy file,
so it cannot invent a policy. TF-IDF + cosine; Roman Urdu terms are mapped to English policy terms.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .data import catalog

MIN_SCORE = 0.12
# Words that appear in many policy lines and therefore make unrelated questions ("home loans") look relevant.
_GENERIC = {"home", "service", "services", "provider", "providers", "customer", "customers", "sahulat", "offer",
            "give", "does", "happens", "happen", "want", "like", "app"}
STOP_WORDS = sorted(set(ENGLISH_STOP_WORDS) | _GENERIC)

_EXPAND = {
    "paisay": "refund money", "paise": "refund money", "paisa": "refund money", "wapas": "refund", "wapsi": "refund",
    "mansookh": "cancellation cancel", "fees": "fee", "charges": "fee charge", "kharcha": "price",
    "nahi aaya": "no-show provider does not arrive", "nahi aya": "no-show provider does not arrive",
    "late": "late cancellation", "dair": "late", "aurat": "female provider", "khatoon": "female provider",
    "lady": "female provider", "female": "female provider", "insaan": "human support", "human": "human support",
    "agent": "human support", "kab tak": "support hours", "raat": "hours", "ghalat": "overcharge price quote",
    "zyada": "above quote charging price", "kata": "deducted payment failed", "kat gaye": "deducted payment failed",
    "deducted": "deducted payment failed reversed", "bheej": "payment", "jazzcash": "JazzCash payment",
    "easypaisa": "Easypaisa payment", "raast": "Raast payment", "card": "card payment",
    "show up": "arrive no-show", "shows up": "arrive no-show", "showed up": "arrive no-show", "didn't come": "arrive no-show",
    "did not come": "arrive no-show", "doesn't come": "arrive no-show", "never came": "arrive no-show", "nahi aaya": "arrive no-show",
    "how long": "within working days", "take to": "within working days", "come back": "go back original payment method",
    "kat gaye": "deducted payment failed auto-reversed", "kat gaya": "deducted payment failed auto-reversed",
    "failed": "payment failed", "fail": "payment failed",
    "accept": "accepted payment", "methods": "accepted payment", "method": "accepted payment", "cash": "cash on service accepted payment",
}


@dataclass
class Chunk:
    section: str
    text: str


def _load_chunks() -> list[Chunk]:
    chunks, section = [], ""
    for line in catalog().policy_text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line[3:].strip()
        elif line.startswith("- "):
            chunks.append(Chunk(section, line[2:].strip()))
    return chunks


class PolicyIndex:
    def __init__(self):
        self.chunks = _load_chunks()
        self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words=STOP_WORDS)
        self.matrix = self.vec.fit_transform([f"{c.section} {c.text}" for c in self.chunks])

    def expand(self, query: str) -> str:
        q = query.lower()
        extra = [v for k, v in _EXPAND.items() if re.search(rf"\b{re.escape(k)}\b", q)]
        return q + " " + " ".join(extra)

    def search(self, query: str, k: int = 2) -> list[dict]:
        sims = cosine_similarity(self.vec.transform([self.expand(query)]), self.matrix)[0]
        order = sims.argsort()[::-1][:k]
        return [{"section": self.chunks[i].section, "text": self.chunks[i].text, "score": round(float(sims[i]), 3)}
                for i in order if sims[i] >= MIN_SCORE]


_INDEX: PolicyIndex | None = None


def index() -> PolicyIndex:
    global _INDEX
    if _INDEX is None:
        _INDEX = PolicyIndex()
    return _INDEX
