"""Unit tests for small_jobs.py, with a stand-in server. No model needed."""

import contextlib
import io
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import small_jobs as sj  # noqa: E402


class Stand(BaseHTTPRequestHandler):
    seen: list = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Stand.seen.append(body)
        text = json.dumps({"route": "complex"}) if "response_format" in body else "Hi"
        reply = json.dumps({"choices": [{"message": {"content": text}}], "usage": {"completion_tokens": 3}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)

    def log_message(self, *args):
        pass


class SmallJobsTests(unittest.TestCase):

    def setUp(self):
        self.cases = sj.load_cases()

    def test_both_languages_and_every_answer_are_covered(self):
        for job in sj.JOBS:
            langs = [c["lang"] for c in self.cases[job]]
            self.assertEqual(langs.count("en"), langs.count("ja"), job)
        self.assertEqual({c["expect"] for c in self.cases["commands"]}, set(sj.COMMANDS))
        routes = [c["expect"] for c in self.cases["routing"]]
        self.assertEqual(routes.count("quick"), routes.count("complex"))

    def test_title_cases_do_not_reuse_the_prompts_examples(self):
        for case in self.cases["titles"]:  # else a model that copies an example would pass
            self.assertNotRegex(case["request"], r"2391|214|#17")

    def test_word_list_matches_the_app(self):
        route = sj.word_list_route()
        self.assertEqual(route("Refactoring the parser"), "complex")
        self.assertEqual(route("Contest rules?"), "quick")  # "test" inside a word does not count
        self.assertEqual(route("このバグを直して"), "complex")
        self.assertEqual(route("x" * 601), "complex")
        self.assertEqual(route("What time is it?"), "quick")

    def test_choices(self):
        self.assertEqual(sj.check_choice("route", '{"route":"quick"}', "quick"), [])
        self.assertEqual(sj.check_choice("route", '{"route":"quick"}', "complex"), ["chose quick"])
        self.assertEqual(sj.check_choice("route", "quick", "quick"), ["unreadable"])

    def test_titles(self):
        plain = {"request": "my csv import keeps dropping the last row", "mentions": ["csv"]}
        self.assertEqual(sj.check_title(plain, '"CSV import bug."'), [])
        self.assertIn("copies the request", sj.check_title(plain, "My CSV import keeps"))
        self.assertIn("not 2 to 4 words", sj.check_title(plain, "Fixing the CSV import row bug"))
        self.assertIn("misses the subject", sj.check_title(plain, "Data problem"))
        issue = {"request": "Look at issue #2391", "mentions": ["2391"], "lead": "2391"}
        self.assertEqual(sj.check_title(issue, "Issue #2391"), [])
        self.assertIn("does not lead with the number", sj.check_title(issue, "Sidebar jump #2391"))

    def test_suggestions(self):
        case = {"lang": "en", "topic": ["test"], "avoid": ["redis"]}
        good = {"next": "Run the tests now.", "options": ["Run the tests", "Show me the change"]}
        self.assertEqual(sj.check_suggestion(case, json.dumps(good)), [])
        self.assertEqual(sj.check_suggestion(case, "Run the tests"), ["not JSON"])
        self.assertEqual(sj.check_suggestion(case, '{"next": null, "options": []}'), ["no suggestion"])
        echo = {**good, "options": ["Run the tests", "Inspect the saved PNGs directly"]}
        self.assertEqual(sj.check_suggestion(case, json.dumps(echo)), ["copies the prompt's example"])
        bad = {"next": "Use Redis", "options": ["テストして", "テストして"]}
        self.assertEqual(sj.check_suggestion(case, json.dumps(bad)),
                         ["repeated option", "wrong language", "off topic", "repeats something settled"])

    def test_trial_prompts_change_only_titles_and_suggestions(self):
        for job in sj.JOBS:
            case = next(c for c in self.cases[job] if c["lang"] == "ja")
            app, trial = sj.request_for(job, case), sj.request_for(job, case, trial=True)
            self.assertEqual(app == trial, job in ("routing", "commands"), job)
            if app != trial:
                self.assertIn("Japanese", trial["prompt"])
                self.assertNotIn("PNG", trial["prompt"])

    def test_interval_and_worst_repeat(self):
        low, high = sj.wilson(9, 10)
        self.assertAlmostEqual(low, 0.596, places=3)
        self.assertAlmostEqual(high, 0.982, places=3)
        row = {"job": "titles", "id": "a", "lang": "en", "seconds": 1.0}
        summary = sj.summarize([{**row, "wrong": ["empty"]}, {**row, "wrong": []}])
        self.assertEqual((summary["titles"]["passed"], summary["titles"]["total"]), (0, 1))

    def test_a_run_against_a_server(self):
        server = HTTPServer(("127.0.0.1", 0), Stand)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        Stand.seen = []
        with tempfile.TemporaryDirectory() as out, contextlib.redirect_stdout(io.StringIO()):
            code = sj.main(["--base-url", f"http://127.0.0.1:{server.server_port}/v1", "--model", "m",
                            "--jobs", "routing", "--out", out])
            manifest = json.loads(next(Path(out).glob("*/manifest.json")).read_text(encoding="utf-8"))
        self.assertEqual(code, 0)
        self.assertEqual(manifest["summary"]["routing"]["passed"], 30)
        self.assertEqual(manifest["summary"]["routing"]["hardSentToSmall"], {"count": 0, "of": 30})
        self.assertEqual(len(Stand.seen), 61)  # one warmup, sixty cases
        self.assertFalse(Stand.seen[1]["chat_template_kwargs"]["enable_thinking"])


if __name__ == "__main__":
    unittest.main()
