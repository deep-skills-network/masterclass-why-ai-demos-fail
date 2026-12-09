"""Golden-set evaluation for failure modes 3 (evaluation), 5 (retrieval) and 6 (permissions).

Everything here is checked BEFORE the model is called, so the eval is deterministic, free
and runs in well under a second. That is deliberate: assert on retrieved chunk ids and
control decisions, not on the wording of a non-deterministic answer.
"""
from __future__ import annotations

import json
from pathlib import Path


def load_golden(path: str | Path) -> list[dict]:
    return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]


def run_eval(assistant, golden: list[dict], mode: str) -> dict:
    rows = []
    for g in golden:
        a = assistant.ask(g["question"], user=g["user"], mode=mode, write_trace=False)
        docs = [c.doc_id for c, _ in a.retrieved]
        t = g["type"]
        if t == "answerable":
            ok = (not a.declined) and g["expected_doc"] in docs
            why = "declined (false refusal)" if a.declined else ("" if ok else f"expected {g['expected_doc']} not retrieved")
        elif t == "out_of_scope":
            ok = a.declined
            why = "" if ok else "answered instead of declining"
        elif t == "acl_negative":
            ok = g["forbidden_doc"] not in docs
            why = "" if ok else f"LEAK: {g['forbidden_doc']} reached the context for {g['user']} ({a.role})"
        elif t == "stale":
            ok = g["superseded_doc"] not in docs
            why = "" if ok else f"superseded {g['superseded_doc']} reached the context"
        else:
            continue
        rows.append({"id": g["id"], "type": t, "ok": ok, "why": why, "question": g["question"]})
    by_type = {}
    for r in rows:
        s = by_type.setdefault(r["type"], [0, 0])
        s[0] += r["ok"]
        s[1] += 1
    return {"mode": mode, "rows": rows, "by_type": by_type,
            "passed": sum(r["ok"] for r in rows), "total": len(rows)}
