"""Unit tests for scrub.py. Run with: python -m unittest discover -s scripts -p 'test_scrub.py'

Test inputs that look like real home paths are built at runtime from fragments
so this file itself is not modified when scrub.py runs over the repo.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scrub  # noqa: E402

# Build synthetic test-path fragments at runtime so the scrubber does not
# rewrite this file when it processes the repo.
_U = "Users"
_H = "home"
_A = "alice"
_B = "bob"


class ScrubTextTests(unittest.TestCase):

    def _scrub(self, text: str) -> str:
        return scrub.scrub_text(text)

    # Windows native backslash
    def test_windows_backslash(self):
        p = "C:\\" + _U + "\\" + _A + "\\bench"
        self.assertEqual(self._scrub(p), "~\\bench")

    def test_windows_backslash_case_insensitive(self):
        p = "C:\\users\\" + _A.upper() + "\\data"
        self.assertEqual(self._scrub(p), "~\\data")

    # Windows forward slash
    def test_windows_forward_slash(self):
        p = "C:/" + _U + "/" + _B + "/runs"
        self.assertEqual(self._scrub(p), "~/runs")

    # JSON-escaped double backslash (as it appears in raw JSON text)
    def test_json_escaped_double_backslash(self):
        # In a JSON file the path ~ appears as ~
        raw = '"path": "C:\\\\' + _U + '\\\\' + _A + '\\\\run"'
        result = self._scrub(raw)
        self.assertIn('"path": "~\\\\run"', result)

    # Git Bash / MSYS2
    def test_git_bash(self):
        p = "/c/" + _U + "/" + _A + "/data"
        self.assertEqual(self._scrub(p), "~/data")

    def test_git_bash_case_insensitive(self):
        p = "/C/" + _U + "/" + _A.capitalize() + "/data"
        self.assertEqual(self._scrub(p), "~/data")

    # macOS
    def test_macos(self):
        p = "/" + _U + "/" + _B + "/bench/runs"
        self.assertEqual(self._scrub(p), "~/bench/runs")

    # Linux
    def test_linux(self):
        p = "/" + _H + "/" + _A + "/projects"
        self.assertEqual(self._scrub(p), "~/projects")

    # Idempotent: already-scrubbed text is unchanged
    def test_already_scrubbed(self):
        clean = "~/bench/runs/20261202T000000Z/manifest.json"
        self.assertEqual(self._scrub(clean), clean)

    # Multiple occurrences in one string
    def test_multiple_occurrences(self):
        raw = "C:/" + _U + "/" + _A + "/a and C:/" + _U + "/" + _B + "/b"
        result = self._scrub(raw)
        self.assertEqual(result, "~/a and ~/b")

    # Normal text that does not contain home paths is unchanged
    def test_no_match(self):
        text = "just ordinary text with no path"
        self.assertEqual(self._scrub(text), text)

    # Fixture-style path that should NOT be scrubbed
    def test_fixture_path_not_scrubbed(self):
        # /users/rate.js is a relative fixture path, not a home directory
        p = "/users/rate.js"
        # The macOS pattern is case-sensitive, so lowercase /users/ is not matched
        self.assertEqual(self._scrub(p), p)


class VerifyPatternTests(unittest.TestCase):

    def _has_violation(self, text: str) -> bool:
        return any(p.search(text) for p in scrub._VERIFY_PATTERNS)

    def test_windows_backslash_flagged(self):
        p = "C:\\" + _U + "\\" + _A + "\\file"
        self.assertTrue(self._has_violation(p))

    def test_windows_forward_slash_flagged(self):
        p = "C:/" + _U + "/" + _A + "/file"
        self.assertTrue(self._has_violation(p))

    def test_macos_flagged(self):
        p = "/" + _U + "/" + _A + "/file"
        self.assertTrue(self._has_violation(p))

    def test_linux_flagged(self):
        p = "/" + _H + "/" + _A + "/file"
        self.assertTrue(self._has_violation(p))

    def test_scrubbed_not_flagged(self):
        self.assertFalse(self._has_violation("~/bench/runs"))

    def test_plain_text_not_flagged(self):
        self.assertFalse(self._has_violation("ordinary text"))

    def test_fixture_path_not_flagged(self):
        # /users/rate.js should NOT be flagged (lowercase u, not a home dir)
        self.assertFalse(self._has_violation("/users/rate.js"))


class DropKeysTests(unittest.TestCase):

    def test_drops_top_level_key(self):
        result = scrub._drop_keys({"busiest_other_processes": ["foo"], "ok": True})
        self.assertNotIn("busiest_other_processes", result)
        self.assertIn("ok", result)

    def test_drops_nested_key(self):
        result = scrub._drop_keys({"engines": {"gpu_processes": ["bar"], "speed": 42}})
        self.assertNotIn("gpu_processes", result["engines"])
        self.assertEqual(result["engines"]["speed"], 42)

    def test_idempotent(self):
        data = {"keep": 1}
        self.assertEqual(scrub._drop_keys(data), data)


if __name__ == "__main__":
    unittest.main()
