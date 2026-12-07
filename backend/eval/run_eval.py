"""Run the 10-scenario evaluation and write docs/EVAL_REPORT.md, eval/results.json, docs/trace_sample.txt."""
from __future__ import annotations

import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["SAHULAT_NOW"] = "2026-12-06 10:00"          # pinned clock => reproducible
os.environ["SAHULAT_DB"] = str(ROOT / "eval" / "eval.db")
os.environ["SAHULAT_LOG"] = str(ROOT / "eval" / "eval.log")
os.environ.setdefault("LLM_PROVIDER", "none")              # eval measures the deterministic path
for f in ("eval.db", "eval.log"):
    (ROOT / "eval" / f).unlink(missing_ok=True)

from concierge import db  # noqa: E402
from concierge.orchestrator import Orchestrator  # noqa: E402
from eval.scenarios import build, policy_lines_grounded  # noqa: E402


def run() -> dict:
    db.init_db()
    scenarios = build(None)
    results, all_events = [], {}
    for sc in scenarios:
        orch = Orchestrator(f"eval-{sc['id']}", sc["customer"])
        other = Orchestrator(f"eval-{sc['id']}-other", sc["other"]) if sc.get("other") else None
        t0 = time.perf_counter()
        turn_rows, fails, tool_calls, lat, llm_calls, cost = [], [], 0, [], 0, 0.0
        events_all = []
        queue = list(sc["turns"])
        while queue:
            turn = queue.pop(0)
            if turn.get("before") == "other_books":      # simulate the competing customer finishing first
                _complete_same_booking(other, sc)
            r = orch.handle(turn["say"])
            slot_prompt = re.search(r"free slots: ([0-9:, ]+)\.", r.text) if turn.get("auto_slot") else None
            if slot_prompt:   # several slots: the agent correctly asks for a time; this turn's checks move to the follow-up turn
                carried = {k: turn.get(k, []) for k in ("expect", "forbid", "no_tools")}
                queue.insert(0, dict(say=slot_prompt.group(1).split(",")[0].strip(), **carried))
                turn = dict(say=turn["say"], expect=[r"Which time"], no_tools=turn.get("no_tools", []))
            events_all += r.events
            names = [e["name"] for e in r.events if e["kind"] == "tool"]
            errs = [e["name"] for e in r.events if e["kind"] == "error"]
            tool_calls += len(names)
            lat.append(r.latency_ms)
            llm_calls += r.llm_calls
            cost += r.llm_cost_usd
            ok = True
            for pat in turn.get("expect", []):
                if not re.search(pat, r.text, re.I | re.S):
                    ok = False; fails.append(f"turn '{turn['say'][:40]}': missing /{pat}/")
            for pat in turn.get("forbid", []):
                if re.search(pat, r.text, re.I | re.S):
                    ok = False; fails.append(f"turn '{turn['say'][:40]}': forbidden /{pat}/ present")
            for tname in turn.get("tools", []):
                if tname not in names and tname not in errs:
                    ok = False; fails.append(f"turn '{turn['say'][:40]}': tool {tname} not called")
            for tname in turn.get("no_tools", []):
                if tname in names or tname in errs:
                    ok = False; fails.append(f"turn '{turn['say'][:40]}': tool {tname} must NOT be called")
            if turn.get("agent") and r.agent != turn["agent"]:
                ok = False; fails.append(f"turn '{turn['say'][:40]}': expected agent {turn['agent']} got {r.agent}")
            if turn.get("grounded") and not policy_lines_grounded(None, r.text):
                ok = False; fails.append(f"turn '{turn['say'][:40]}': answer not verbatim from policy file")
            turn_rows.append({"user": turn["say"], "agent": r.agent, "reply": r.text, "ok": ok})
        for desc, fn in sc["checks"]:
            if not fn():
                fails.append(f"state check failed: {desc}")
        total = (time.perf_counter() - t0) * 1000
        n_checks = sum(len(t.get("expect", [])) + len(t.get("forbid", [])) + len(t.get("tools", [])) + len(t.get("no_tools", []))
                       + (1 if t.get("agent") else 0) + (1 if t.get("grounded") else 0) for t in sc["turns"]) + len(sc["checks"])
        results.append({"id": sc["id"], "category": sc["category"], "title": sc["title"], "passed": not fails, "failures": fails,
                        "turns": len(turn_rows), "tool_calls": tool_calls, "total_ms": round(total, 1),
                        "avg_turn_ms": round(sum(lat) / max(len(lat), 1), 1), "llm_calls": llm_calls,
                        "cost_usd": round(cost, 6), "checks": n_checks, "transcript": turn_rows})
        all_events[sc["id"]] = events_all
    return {"results": results, "events": all_events}


def _complete_same_booking(other: Orchestrator, sc: dict) -> None:
    """Customer B (other) runs the same query, picks option 1 and confirms -> takes the slot."""
    first = sc["turns"][0]["say"]
    other.handle(first)
    r = other.handle("1")
    m = re.search(r"free slots: ([0-9:, ]+)\.", r.text)
    if m:
        r = other.handle(m.group(1).split(",")[0].strip())
    other.handle("yes")


def write_reports(out: dict) -> None:
    res = out["results"]
    passed = sum(r["passed"] for r in res)
    n_chk = sum(r["checks"] for r in res)
    n_fail = sum(len(r["failures"]) for r in res)
    lines = ["# Evaluation report - Sahulat multi-agent concierge", "",
             f"**Scenario pass rate: {passed}/{len(res)} = {passed / len(res):.0%}**  ",
             f"Assertions: {n_chk - n_fail}/{n_chk} passed ({(n_chk - n_fail) / n_chk:.0%}).  ",
             "Run: `python -m eval.run_eval` (pinned clock 2026-12-06 10:00, fresh SQLite DB, LLM fallback disabled, so every number below is measured on the deterministic path).", "",
             "| ID | Category | Turns | Tool calls | Total ms | Avg ms/turn | LLM calls | Cost (USD) | Result |",
             "|---|---|---|---|---|---|---|---|---|"]
    for r in res:
        lines.append(f"| {r['id']} | {r['category']} | {r['turns']} | {r['tool_calls']} | {r['total_ms']} | {r['avg_turn_ms']} | "
                     f"{r['llm_calls']} | {r['cost_usd']:.4f} | {'PASS' if r['passed'] else 'FAIL'} |")
    lines += ["", "Cost is 0 because the eval runs with the LLM fallback off; latency is wall-clock for the rules + SQLite + TF-IDF path "
              "on the machine that ran the eval. With the optional Groq fallback on, only 'unknown' intents add one LLM call (tokens and cost are traced).", ""]
    for r in res:
        lines += [f"## {r['id']} - {r['title']}", f"*Category: {r['category']} - {'PASS' if r['passed'] else 'FAIL'}*", ""]
        for f in r["failures"]:
            lines.append(f"- FAILED: {f}")
        for t in r["transcript"]:
            lines += [f"**User:** {t['user']}  ", f"**{t['agent']}:** " + t["reply"].replace("\n", "  \n> "), ""]
    (ROOT.parent / "docs").mkdir(exist_ok=True)
    (ROOT.parent / "docs" / "EVAL_REPORT.md").write_text("\n".join(lines), encoding="utf-8")
    slim = [{k: v for k, v in r.items() if k != "transcript"} for r in res]
    (ROOT / "eval" / "results.json").write_text(json.dumps(slim, indent=2), encoding="utf-8")
    # trace sample (S01 = happy path) for the deliverable 'trace screenshots / log sample'
    tr = ["TRACE SAMPLE - scenario S01 (every agent step and tool call)", ""]
    for e in out["events"]["S01"]:
        d = json.dumps(e["detail"], ensure_ascii=False)
        tr.append(f"[{e['kind']:<12}] {e['agent'] or '-':<20} {e['name']:<28} {('%.1f ms' % e['latency_ms']) if e['latency_ms'] is not None else '':>10}  {d[:230]}")
    (ROOT.parent / "docs" / "trace_sample.txt").write_text("\n".join(tr), encoding="utf-8")
    log = (ROOT / "eval" / "eval.log").read_text(encoding="utf-8").splitlines()
    (ROOT.parent / "docs" / "log_sample.txt").write_text("\n".join(log[:60]), encoding="utf-8")


if __name__ == "__main__":
    out = run()
    write_reports(out)
    for r in out["results"]:
        print(f"{r['id']} {'PASS' if r['passed'] else 'FAIL'}  {r['category']}")
        for f in r["failures"]:
            print("     -", f)
    p = sum(r["passed"] for r in out["results"])
    print(f"\nPass rate: {p}/{len(out['results'])}")
    sys.exit(0 if p == len(out["results"]) else 1)
