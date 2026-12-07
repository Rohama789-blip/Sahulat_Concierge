"""Shared test environment: one temporary DB/log, a pinned clock and no live LLM. Must run before `concierge` is imported."""
import os
import tempfile

_TMP = tempfile.mkdtemp()
os.environ.update(SAHULAT_NOW="2026-12-06 10:00", SAHULAT_DB=f"{_TMP}/test.db", SAHULAT_LOG=f"{_TMP}/test.log", LLM_PROVIDER="none")
