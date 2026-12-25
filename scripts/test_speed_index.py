"""Tests for quick.py and speed_index.py, with a fake server and no GPU."""

import copy
import json
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import promptsets as ps  # noqa: E402
import speed_index as si  # noqa: E402
import standard_run  # noqa: E402

SAMPLE = {"workload": "chat", "ttftS": 0.1, "decodeTps": 100.0, "wallS": 1.4, "tokens": 128, "joules": 400.0,
          "avgWatts": 300.0, "passed": None}
GOOD = {
    "schema": si.SUBMISSION_SCHEMA, "measuredAt": "2026-12-25T09:00:00Z", "by": "someone",
    "hardware": {"gpu": "NVIDIA GeForce RTX 4090", "class": "nvidia-rtx-4090", "memoryGb": 24, "gpuCount": 1,
                 "os": "linux", "driver": "1"},
    "engine": {"name": "llama.cpp", "version": "b1"},
    "model": {"name": "m", "weights": "a/b", "quant": "Q4_K_M", "drafter": "none"},
    "notes": "", "samples": [SAMPLE] * 3,
}


def changed(path: str, value) -> dict:
    d = copy.deepcopy(GOOD)
    *parents, last = path.split(".")
    at = d
    for p in parents:
        at = at[p]
    at[last] = value
    return d


class CheckSubmission(unittest.TestCase):
    def test_good(self):
        self.assertEqual(si.check_submission(GOOD), [])

    def test_rejected(self):
        cases = {
            "schema": "x", "measuredAt": "today", "by": "a b", "notes": "C:/Users/jane/model.gguf",
            "hardware.class": "nvidia-rtx-5090", "hardware.memoryGb": 0, "model.quant": "",
            "hardware.gpuCores": "40", "samples": [SAMPLE] * 2,
        }
        for path, value in cases.items():
            with self.subTest(path):
                self.assertTrue(si.check_submission(changed(path, value)))

    def test_speed_must_fit_the_time(self):
        slow = {**SAMPLE, "decodeTps": 10.0}
        self.assertIn("does not match", si.check_submission(changed("samples", [slow] * 3))[0])

    def test_rounded_speed_on_a_long_slow_reply_is_fine(self):
        # A real Muse Glimmer 1.5 reply on an M1 Max: 3,534 tokens in 315.36 s is 11.206 tok/s, saved as 11.2.
        real = {**SAMPLE, "ttftS": 31.49, "wallS": 346.85, "tokens": 3535, "decodeTps": 11.2}
        self.assertEqual(si.check_submission(changed("samples", [real] * 3)), [])
        self.assertTrue(si.check_submission(changed("samples", [{**real, "decodeTps": 11.0}] * 3)))

    def test_odd_shapes_do_not_crash(self):
        for d in (None, [], {}, changed("samples", [1]), changed("hardware", 3), changed("samples", {})):
            self.assertTrue(si.check_submission(d))


class Feed(unittest.TestCase):
    def test_energy_and_confirmation(self):
        a = si.rows_of(GOOD, "a")
        self.assertEqual(a[0]["kjPer10kTokens"], 31.2)
        same_person = si.rows_of(changed("by", "Someone"), "b")
        si.mark_confirmed(a + same_person)
        self.assertFalse(a[0]["confirmed"])
        si.mark_confirmed(a + si.rows_of(changed("by", "other"), "c"))
        self.assertTrue(a[0]["confirmed"])

    def test_different_gpu_sizes_do_not_confirm(self):
        a = si.rows_of(changed("hardware.gpuCores", 40), "a")
        b = changed("hardware.gpuCores", 32)
        b["by"] = "other"
        si.mark_confirmed(a + si.rows_of(b, "b"))
        self.assertFalse(a[0]["confirmed"])

    def test_committed_feed_builds(self):
        feed, errors = si.build()
        self.assertEqual(errors, [])
        self.assertGreater(len(feed["rows"]), 0)


class FakeServer(BaseHTTPRequestHandler):
    edits = {p.text: p.ref for p in ps.expand_group(ps.load_prompts("code-edit-rust").data["groups"]["code-edit"])}

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data": [{"id": "served"}]}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        ref = self.edits.get(body["messages"][0]["content"])
        reply = f"```rust\n{ref}\n```" if ref else "Hello there, this is a reply."
        self.send_response(200)
        self.end_headers()
        if body.get("reasoning_effort") == "low":  # a wrong draft while thinking must not count as the answer
            self.wfile.write(b'data: {"choices": [{"delta": {"reasoning_content": "```rust\\nfn wrong() {}\\n```"}}]}\n\n')
            self.wfile.flush()
        third = len(reply) // 3 + 1
        for i in range(0, len(reply), third):
            time.sleep(0.02)
            ev = {"choices": [{"delta": {"content": reply[i:i + third]}}]}
            self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
            self.wfile.flush()
        self.wfile.write(b'data: {"choices": [], "usage": {"completion_tokens": 30}}\n\ndata: [DONE]\n\n')


class Quick(unittest.TestCase):
    def test_writes_a_file_the_feed_accepts(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeServer)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                r = subprocess.run(
                    [sys.executable, str(Path(__file__).parent / "quick.py"), "--base-url",
                     f"http://127.0.0.1:{server.server_port}/v1", "--engine", "llama.cpp", "--engine-version", "b1",
                     "--model", "Test-1B", "--weights", "a/b", "--quant", "Q4_K_M", "--by", "someone",
                     "--gpu", "AMD Radeon RX 9070 XT", "--memory-gb", "16", "--out", tmp],
                    capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                (path,) = Path(tmp).rglob("*.json")
                self.assertEqual(path.parent.name, "amd-rx-9070-xt")
                d = json.loads(path.read_text(encoding="utf-8"))
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(si.check_submission(d), [])
        edit = next(r for r in si.rows_of(d, "x") if r["workload"] == "code-edit")
        self.assertEqual(edit["passed"], "3/3")
        self.assertIsNone(edit["kjPer10kTokens"])


STUB = """#!{python}
import sys
sys.path.insert(0, {scripts!r})
if "--version" in sys.argv:
    print("version: 12900 (abc)", file=sys.stderr); sys.exit()
if any("gemma" in a for a in sys.argv):
    print("cannot download"); sys.exit(1)
from http.server import ThreadingHTTPServer
from test_speed_index import FakeServer
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), FakeServer).serve_forever()
"""


@unittest.skipIf(sys.platform == "win32", "the stand-in engine is a shell script")
class Standard(unittest.TestCase):
    def test_saves_what_worked_and_reports_what_did_not(self):
        here = str(Path(__file__).parent)
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "llama-server"
            stub.write_text(STUB.format(python=sys.executable, scripts=here))
            stub.chmod(0o755)
            r = subprocess.run(
                [sys.executable, here + "/standard_run.py", "--by", "someone", "--llama-server", str(stub),
                 "--gpu", "Apple M5 Max", "--memory-gb", "64", "--out", tmp + "/out", "--skip-power-check"],
                capture_output=True, text=True, timeout=90)
            files = list(Path(tmp, "out").rglob("*.json"))
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertEqual(len(files), 1, r.stdout + r.stderr)
            self.assertIn("gemma-4-e4b-qat", r.stdout)
            self.assertEqual(json.loads(files[0].read_text())["engine"], {"name": "llama.cpp", "version": "b12900"})

    def test_a_model_that_always_thinks_is_judged_on_its_answer(self):
        r, files = self.run_one("--models", "muse-glimmer-1.5-30b", "--quant", "Q6_K")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        d = files[0]
        self.assertEqual(d["model"]["quant"], "Q6_K")
        self.assertTrue(d["notes"].startswith("thinking on, effort low."))
        self.assertEqual([s["passed"] for s in d["samples"] if s["workload"] == "code-edit"], [True] * 3)

    def test_stops_when_llama_cpp_is_too_old_for_the_model(self):
        r, files = self.run_one("--models", "mistral-5-nano")
        self.assertEqual((r.returncode, files), (1, []))
        self.assertIn("needs llama.cpp b13465", r.stderr)

    def run_one(self, *flags: str):
        here = str(Path(__file__).parent)
        with tempfile.TemporaryDirectory() as tmp:
            stub = Path(tmp) / "llama-server"
            stub.write_text(STUB.format(python=sys.executable, scripts=here))
            stub.chmod(0o755)
            r = subprocess.run(
                [sys.executable, here + "/standard_run.py", "--by", "someone", "--llama-server", str(stub), *flags,
                 "--gpu", "Apple M5 Max", "--memory-gb", "64", "--out", tmp + "/out", "--skip-power-check"],
                capture_output=True, text=True, timeout=90)
            return r, [json.loads(p.read_text()) for p in Path(tmp, "out").rglob("*.json")]


class BuildNumber(unittest.TestCase):
    def test_old_and_new_version_lines(self):
        self.assertEqual(standard_run.build_number("version: 12969 (abc1234)\nbuilt with clang"), 12969)
        self.assertEqual(standard_run.build_number("version: 1.2.0-dev (build 13494, commit 22089e2be)"), 13494)
        self.assertIsNone(standard_run.build_number("version: 1.2.0"))


class BuildNumber(unittest.TestCase):
    def test_old_and_new_version_lines(self):
        self.assertEqual(standard_run.build_number("version: 12969 (abc1234)\nbuilt with clang"), 12969)
        self.assertEqual(standard_run.build_number("version: 1.2.0-dev (build 13494, commit 22089e2be)"), 13494)
        self.assertIsNone(standard_run.build_number("version: 1.2.0"))


class LocalCopy(unittest.TestCase):
    def test_only_the_exact_file_is_used(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = "qwen3.8-27b"
            path = Path(tmp) / standard_run.MODELS[name][0] / standard_run.FILES[name][0]
            with mock.patch.object(standard_run, "LM_STUDIO", Path(tmp)):
                self.assertIsNone(standard_run.local_copy(name, None))
                path.parent.mkdir(parents=True)
                path.write_bytes(b"another build")
                self.assertIsNone(standard_run.local_copy(name, None))
                with self.assertRaises(SystemExit):
                    standard_run.local_copy(name, path)
                right = {name: (path.name, standard_run.sha256(path))}
                with mock.patch.object(standard_run, "FILES", right):
                    self.assertEqual(standard_run.local_copy(name, None), path)
                    self.assertEqual(standard_run.local_copy(name, path), path)


if __name__ == "__main__":
    unittest.main()
