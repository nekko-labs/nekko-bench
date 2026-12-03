"""Unit tests for check_results.py. Run with unittest discover."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_results as cr  # noqa: E402

VALID_INDEX = {
    "schema": "nekko-bench/results/1",
    "generatedAt": "2026-12-03T12:00:00Z",
    "commit": "abc123",
    "models": {"qwen3.8-27b": {"name": "Qwen3.8-27B", "baseRepo": "Qwen/Qwen3.8-27B", "weights": "..."}},
    "combos": {
        "qwen3.8-27b/flyx/dspine": {
            "model": "qwen3.8-27b", "engine": "flyx", "drafter": "dspine",
            "label": "flyx + DSpine", "summary": "...", "risks": [],
        }
    },
    "results": [
        {
            "combo": "qwen3.8-27b/flyx/dspine",
            "hardware": {"gpu": "NVIDIA GeForce RTX 5090", "class": "nvidia-rtx-5090", "vramGb": 32, "os": "windows"},
            "workload": "website",
            "decodeTps": 397.1, "wallS": 104.9, "prompts": 3, "tokens": 41919,
            "kjPer10kTokens": 13.6, "avgWatts": 545.2, "passed": "3/3",
            "run": "20261202T162203Z-website-dspine-qwen3.8-27b", "date": "2026-12-02",
        }
    ],
    "picks": [
        {
            "model": "qwen3.8-27b", "hardwareClass": "nvidia-rtx-50",
            "recommended": "qwen3.8-27b/flyx/dspine", "fastest": "qwen3.8-27b/flyx/dspine",
            "reliable": "qwen3.8-27b/flyx/dspine",
            "why": {"recommended": "fastest", "reliable": "stable"},
        },
        {
            "model": "*", "hardwareClass": "nvidia-rtx",
            "recommended": "flyx", "fastest": "flyx", "reliable": "llama",
        },
    ],
}


def _write_index(data: dict) -> Path:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
        f.flush()
        return Path(f.name)


class CheckResultsTests(unittest.TestCase):

    def test_valid_index_passes(self):
        path = _write_index(VALID_INDEX)
        try:
            errors = cr.check(path)
            self.assertEqual(errors, [])
        finally:
            path.unlink(missing_ok=True)

    def test_wrong_schema_fails(self):
        data = {**VALID_INDEX, "schema": "wrong/schema"}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("schema" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_missing_top_level_key_fails(self):
        data = {k: v for k, v in VALID_INDEX.items() if k != "models"}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("models" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_result_with_unknown_combo_fails(self):
        result = {**VALID_INDEX["results"][0], "combo": "unknown/engine/drafter"}
        data = {**VALID_INDEX, "results": [result]}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("unknown/engine/drafter" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_model_specific_pick_with_unknown_combo_fails(self):
        pick = {**VALID_INDEX["picks"][0], "recommended": "not/a/combo"}
        data = {**VALID_INDEX, "picks": [pick, VALID_INDEX["picks"][1]]}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("not/a/combo" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_star_pick_with_invalid_engine_fails(self):
        pick = {**VALID_INDEX["picks"][1], "recommended": "not-an-engine"}
        data = {**VALID_INDEX, "picks": [VALID_INDEX["picks"][0], pick]}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("not-an-engine" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_star_pick_with_valid_engines_passes(self):
        path = _write_index(VALID_INDEX)
        try:
            errors = cr.check(path)
            self.assertEqual(errors, [])
        finally:
            path.unlink(missing_ok=True)

    def test_result_with_unknown_workload_fails(self):
        result = {**VALID_INDEX["results"][0], "workload": "unknown"}
        data = {**VALID_INDEX, "results": [result]}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("unknown" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_result_missing_required_key_fails(self):
        result = {k: v for k, v in VALID_INDEX["results"][0].items() if k != "combo"}
        data = {**VALID_INDEX, "results": [result]}
        path = _write_index(data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("combo" in e for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_hardware_class_must_match_the_app(self):
        """The app looks results up by hardwareClassOf(gpu); a vendorless class is never found."""
        self.assertEqual(cr.hardware_class_of("NVIDIA GeForce RTX 5090"), "nvidia-rtx-5090")
        self.assertEqual(cr.hardware_class_of("Apple M5 Max"), "apple-m5-max")
        self.assertEqual(cr.hardware_class_of("AMD Radeon RX 9070 XT"), "amd-rx-9070-xt")
        hw = {**VALID_INDEX["results"][0]["hardware"], "class": "rtx-5090"}
        result = {**VALID_INDEX["results"][0], "hardware": hw}
        path = _write_index({**VALID_INDEX, "results": [result]})
        try:
            errors = cr.check(path)
            self.assertTrue(any("'nvidia-rtx-5090'" in e for e in errors), errors)
        finally:
            path.unlink(missing_ok=True)

    def test_file_too_large_fails(self):
        # Build a padded index over 512 KB
        big_data = {**VALID_INDEX, "padding": "x" * (600 * 1024)}
        path = _write_index(big_data)
        try:
            errors = cr.check(path)
            self.assertTrue(any("512 KB" in e or "size" in e.lower() for e in errors))
        finally:
            path.unlink(missing_ok=True)

    def test_actual_index_passes(self):
        """The committed results/index.json must pass all checks."""
        index_path = Path(__file__).resolve().parents[1] / "results" / "index.json"
        if not index_path.exists():
            self.skipTest("results/index.json not found")
        errors = cr.check(index_path)
        self.assertEqual(errors, [], f"Committed index.json has errors: {errors}")


if __name__ == "__main__":
    unittest.main()
