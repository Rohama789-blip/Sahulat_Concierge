"""HTTP-level tests for the Flask API (normal, invalid and edge cases). Run: python -m pytest -q"""
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import app as app_module  # noqa: E402
from concierge import db  # noqa: E402


class ApiTests(unittest.TestCase):
    def setUp(self):
        Path(os.environ["SAHULAT_DB"]).unlink(missing_ok=True)
        db.init_db()
        app_module._SESSIONS.clear()
        self.c = app_module.app.test_client()
        self.cid = self.c.get("/api/customers").get_json()[0]["id"]

    def session(self):
        return self.c.post("/api/session", json={"customer_id": self.cid}).get_json()["session_id"]

    def chat(self, sid, msg):
        return self.c.post("/api/chat", json={"session_id": sid, "customer_id": self.cid, "message": msg})

    def test_frontend_served_in_dev_and_health_config(self):
        self.assertEqual(self.c.get("/").status_code, 200)
        self.assertEqual(self.c.get("/js/core.js").status_code, 200)
        self.assertEqual(self.c.get("/css/app.css").status_code, 200)
        self.assertEqual(self.c.get("/api/health").get_json(), {"status": "ok"})
        self.assertGreater(self.c.get("/api/config").get_json()["spend_limit_pkr"], 0)

    def test_clean_urls_unknown_paths_and_no_traversal(self):
        self.assertEqual(self.c.get("/chat").status_code, 200)               # /chat -> chat.html
        self.assertEqual(self.c.get("/help.html").status_code, 200)
        self.assertEqual(self.c.get("/definitely-missing").status_code, 404)
        self.assertEqual(self.c.get("/api/definitely-missing").status_code, 404)
        self.assertEqual(self.c.get("/%2e%2e/app.py").status_code, 404)      # cannot read backend source via the static route

    def test_cors_headers_and_preflight(self):
        r = self.c.options("/api/chat", headers={"Origin": "https://example.com"})
        self.assertIn(r.status_code, (200, 204))
        self.assertIn("POST", r.headers["Access-Control-Allow-Methods"])
        self.assertIn("Access-Control-Allow-Origin", self.c.get("/api/health").headers)

    def test_customers_listed(self):
        rows = self.c.get("/api/customers").get_json()
        self.assertTrue(rows and {"id", "area", "lang"} <= rows[0].keys())

    def test_unknown_customer_rejected(self):
        r = self.c.post("/api/session", json={"customer_id": "NOPE"})
        self.assertEqual(r.status_code, 400)

    def test_empty_and_overlong_messages_rejected(self):
        sid = self.session()
        self.assertEqual(self.chat(sid, "   ").status_code, 400)
        self.assertEqual(self.chat(sid, "x" * 601).status_code, 400)

    def test_chat_returns_reply_trace_and_snapshot(self):
        sid = self.session()
        j = self.chat(sid, "AC repair tomorrow afternoon").get_json()
        self.assertIn("AC Repair", j["reply"])
        self.assertTrue(any(e["kind"] == "tool" for e in j["events"]))
        self.assertIn("spent_committed", j["snapshot"])

    def test_booking_needs_yes_then_persists_across_restart(self):
        sid = self.session()
        self.chat(sid, "AC repair tomorrow afternoon")
        j = self.chat(sid, "1").get_json()
        self.assertTrue(j["pending"])                                   # waiting for explicit confirmation
        self.assertEqual(self.c.get(f"/api/bookings?customer_id={self.cid}").get_json()["bookings"], [])
        self.chat(sid, "yes")
        self.assertEqual(len(self.c.get(f"/api/bookings?customer_id={self.cid}").get_json()["bookings"]), 1)
        app_module._SESSIONS.clear()                                    # simulate an app restart
        r = self.c.get(f"/api/session/{sid}").get_json()
        self.assertTrue(r["messages"])
        self.assertEqual(len(self.c.get(f"/api/bookings?customer_id={self.cid}").get_json()["bookings"]), 1)

    def test_unknown_session_404(self):
        self.assertEqual(self.c.get("/api/session/doesnotexist").status_code, 404)

    def test_logs_endpoint_and_no_raw_pii(self):
        sid = self.session()
        self.chat(sid, "my phone is 0300-1234567 and email a@b.com")
        lines = "\n".join(self.c.get("/api/logs").get_json()["lines"])
        self.assertNotIn("1234567", lines)
        self.assertNotIn("a@b.com", lines)


if __name__ == "__main__":
    unittest.main()
