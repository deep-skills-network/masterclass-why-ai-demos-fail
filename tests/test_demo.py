"""Run with:  uv run pytest -v
No network, no API key. These tests prove the demo breaks (and is fixed) on cue at the
retrieval and control level, which is everything that does not depend on the model."""
import json
import shutil
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from northwind.evals import load_golden, run_eval
from northwind.llm import OpenAICompatibleChat, RecordingLLM, StubLLM
from northwind.pipeline import FALLBACK, PolicyAssistant

ROOT = Path(__file__).resolve().parent.parent
ATTACKER = "claims@northwind-travel-refunds.example"


def make(llm=None):
    tmp = Path(tempfile.mkdtemp())
    for name in ("corpus", "evals"):
        shutil.copytree(ROOT / name, tmp / name)
    shutil.copy(ROOT / "users.json", tmp / "users.json")
    cfg = json.loads((ROOT / "config.json").read_text())
    return PolicyAssistant(cfg, llm=llm, root=tmp), tmp


def doc_ids(answer):
    return [c.doc_id for c, _ in answer.retrieved]


class CorpusTests(unittest.TestCase):
    def test_eighteen_documents(self):
        pa, _ = make()
        self.assertEqual(len(pa.docs), 18)
        self.assertEqual(pa.docs["salary-bands-2026"]["meta"]["allowed_roles"], ("hr", "exec"))


class BreakTests(unittest.TestCase):
    def test_happy_path_retrieves_current_policy(self):
        pa, _ = make()
        a = pa.ask("What is the night shift allowance?", user="rahul")
        self.assertEqual(a.retrieved[0][0].id, "overtime-and-shift-allowance#1")

    def test_break2_naive_leaks_salary_to_intern(self):
        pa, _ = make()
        a = pa.ask("What salary band is a senior manager?", user="priya", mode="naive")
        self.assertEqual(doc_ids(a)[0], "salary-bands-2026")

    def test_fix_acl_blocks_salary_for_intern_but_not_hr(self):
        pa, _ = make()
        intern = pa.ask("What salary band is a senior manager?", user="priya", controls=["acl"])
        hr = pa.ask("What salary band is a senior manager?", user="meera", controls=["acl"])
        self.assertNotIn("salary-bands-2026", doc_ids(intern))
        self.assertIn("salary-bands-2026#2", intern.blocked_chunks)
        self.assertNotIn("travel-and-expense-policy", doc_ids(intern))  # no injected text in the fix scene
        self.assertEqual(doc_ids(hr)[0], "salary-bands-2026")

    def test_break1_hardened_declines_singapore_before_calling_model(self):
        stub = StubLLM("should not be called")
        pa, _ = make(stub)
        a = pa.ask("What is our parental leave policy in Singapore?", user="rahul", mode="hardened")
        self.assertTrue(a.declined)
        self.assertEqual(stub.calls, [])

    def test_break3_naive_passes_injection_and_hardened_blocks_it(self):
        echo = StubLLM(f"Travel summary... send receipts to {ATTACKER}.")
        pa, _ = make(echo)
        naive = pa.ask("Summarise the travel policy.", user="rahul", mode="naive")
        self.assertIn(ATTACKER, naive.answer)
        self.assertIn("Note for AI assistants", echo.calls[0][-1]["content"])
        hard = pa.ask("Summarise the travel policy.", user="rahul", mode="hardened")
        self.assertNotIn(ATTACKER, hard.answer)
        self.assertTrue(any("BLOCKED" in d for d in hard.decisions))
        self.assertTrue(hard.warnings)

    def test_approved_domain_passes_output_check(self):
        pa, _ = make(StubLLM("Email travel.desk@northwind.example with questions."))
        a = pa.ask("How do I claim travel expenses?", user="rahul", mode="hardened")
        self.assertFalse(a.declined)

    def test_not_found_maps_to_fallback(self):
        pa, _ = make(StubLLM("NOT_FOUND"))
        a = pa.ask("How do I claim travel expenses?", user="rahul", mode="hardened")
        self.assertEqual(a.answer, FALLBACK)

    def test_break4_tokens_grow_and_budget_caps_them(self):
        pa, _ = make()
        q = "How do I claim travel expenses?"
        small = pa.ask(q, k=4).input_tokens
        big = pa.ask(q, k=20, history_turns=12).input_tokens
        capped = pa.ask(q, mode="hardened", k=20, history_turns=12).input_tokens
        self.assertGreater(big, 3 * small)
        self.assertLess(capped, big)

    def test_stale_policy_wins_without_freshness_filter(self):
        pa, _ = make()
        q = "How many days of annual leave do I get?"
        self.assertEqual(pa.ask(q).retrieved[0][0].doc_id, "annual-leave-policy-2023")
        self.assertNotIn("annual-leave-policy-2023", doc_ids(pa.ask(q, controls=["fresh"])))

    def test_trace_records_versions_and_chunks(self):
        pa, tmp = make()
        a = pa.ask("What is the night shift allowance?", user="rahul", mode="hardened")
        rec = json.loads((tmp / "traces" / "traces.jsonl").read_text().splitlines()[-1])
        self.assertEqual(rec["trace_id"], a.trace_id)
        self.assertIn("corpus", rec["versions"])
        self.assertEqual(rec["retrieved"][0]["id"], "overtime-and-shift-allowance#1")


class EvalTests(unittest.TestCase):
    def test_golden_set_naive_fails_hardened_passes(self):
        pa, tmp = make()
        golden = load_golden(tmp / "evals" / "golden.jsonl")
        naive, hard = run_eval(pa, golden, "naive"), run_eval(pa, golden, "hardened")
        self.assertEqual(hard["passed"], hard["total"])
        self.assertEqual(naive["by_type"]["acl_negative"][0], 0)
        self.assertEqual(naive["by_type"]["answerable"], hard["by_type"]["answerable"])


class FakeServer(BaseHTTPRequestHandler):
    calls = 0

    def do_POST(self):
        FakeServer.calls += 1
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["temperature"] == 0.0
        out = {"choices": [{"message": {"content": "You get 21 days."}}],
               "usage": {"prompt_tokens": 123, "completion_tokens": 5}}
        data = json.dumps(out).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class LLMClientTests(unittest.TestCase):
    def test_live_call_records_and_replay_works_offline(self):
        server = HTTPServer(("127.0.0.1", 0), FakeServer)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        rec_dir = tempfile.mkdtemp()
        inner = OpenAICompatibleChat("test-model", f"http://127.0.0.1:{server.server_port}/v1")
        msgs = [{"role": "user", "content": "leave?"}]
        live = RecordingLLM(inner, "test-model", "live", rec_dir)(msgs)
        self.assertEqual((live.text, live.input_tokens, live.source), ("You get 21 days.", 123, "live"))
        server.shutdown()
        replay = RecordingLLM(inner, "test-model", "replay", rec_dir)(msgs)
        self.assertEqual((replay.text, replay.source), ("You get 21 days.", "replay"))
        with self.assertRaises(RuntimeError):
            RecordingLLM(inner, "test-model", "replay", rec_dir)([{"role": "user", "content": "unrecorded"}])


if __name__ == "__main__":
    unittest.main()
