"""Validate results/index.json against the schema contract.

Checks:
- schema field equals "nekko-bench/results/1"
- required top-level keys are present
- every result's combo exists in combos
- every result's hardware class is its GPU's class as the app computes it
- every model-specific pick's combo ids exist in combos
- for picks with model "*", recommended/fastest/reliable are engine ids (not combo ids)
- file size is at most 512 KB
- index.json is up to date with what results_index.py would generate (in CI)

Usage:
  python scripts/check_results.py              # validate results/index.json
  python scripts/check_results.py --check-fresh  # also regenerate and diff (CI mode)

Exit code 0: valid. Exit code 1: invalid.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT / "results"
INDEX_PATH = RESULTS_DIR / "index.json"
SCHEMA = "nekko-bench/results/1"
MAX_SIZE_BYTES = 512 * 1024  # 512 KB

REQUIRED_KEYS = {"schema", "generatedAt", "commit", "models", "combos", "results", "picks"}
REQUIRED_RESULT_KEYS = {"combo", "hardware", "workload", "run", "date"}
REQUIRED_HARDWARE_KEYS = {"gpu", "class", "vramGb", "os"}
VALID_WORKLOADS = {"website", "chat", "code-edit", "agents"}
VALID_ENGINES = {"llama", "flyx", "basalt", "mlx"}


def hardware_class_of(gpu_name: str) -> str:
    """Nekko Agent's `hardwareClassOf`: 'NVIDIA GeForce RTX 5090' -> 'nvidia-rtx-5090'."""
    name = re.sub(r"\b(geforce|radeon)\b", "", gpu_name.lower())
    return re.sub(r"[^a-z0-9]+", "-", name).strip("-")


def check(index_path: Path = INDEX_PATH) -> list[str]:
    """Return a list of error strings, or [] if valid."""
    errors: list[str] = []

    # Size check.
    size = index_path.stat().st_size
    if size > MAX_SIZE_BYTES:
        errors.append(f"File size {size} bytes exceeds 512 KB limit")

    try:
        data = json.loads(index_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as e:
        errors.append(f"Cannot parse JSON: {e}")
        return errors

    # Schema.
    if data.get("schema") != SCHEMA:
        errors.append(f"schema is {data.get('schema')!r}, expected {SCHEMA!r}")

    # Required top-level keys.
    missing = REQUIRED_KEYS - set(data.keys())
    if missing:
        errors.append(f"Missing top-level keys: {sorted(missing)}")

    combos = data.get("combos", {})
    results = data.get("results", [])
    picks = data.get("picks", [])

    # Every combo id must follow the <model>/<engine>/<drafter> pattern.
    for combo_id in combos:
        parts = combo_id.split("/")
        if len(parts) != 3:
            errors.append(f"Combo id {combo_id!r} does not match <model>/<engine>/<drafter>")

    # Every result must have required keys and a combo that exists.
    for i, result in enumerate(results):
        missing = REQUIRED_RESULT_KEYS - set(result.keys())
        if missing:
            errors.append(f"results[{i}] missing keys: {sorted(missing)}")
        combo = result.get("combo", "")
        if combo and combo not in combos:
            errors.append(f"results[{i}] combo {combo!r} not in combos")
        hw = result.get("hardware", {})
        missing_hw = REQUIRED_HARDWARE_KEYS - set(hw.keys())
        if missing_hw:
            errors.append(f"results[{i}] hardware missing keys: {sorted(missing_hw)}")
        elif hw["class"] != hardware_class_of(hw["gpu"]):
            errors.append(
                f"results[{i}] hardware class {hw['class']!r} should be {hardware_class_of(hw['gpu'])!r} "
                f"for GPU {hw['gpu']!r} (the app looks results up by that class)"
            )
        workload = result.get("workload", "")
        if workload and workload not in VALID_WORKLOADS:
            errors.append(f"results[{i}] unknown workload {workload!r}")

    # Picks validation.
    for i, pick in enumerate(picks):
        model = pick.get("model", "")
        if model == "*":
            # engine-level pick: recommended/fastest/reliable are engine ids
            for field in ("recommended", "fastest", "reliable"):
                val = pick.get(field)
                if val is not None and val not in VALID_ENGINES:
                    errors.append(
                        f"picks[{i}] model='*' {field}={val!r} is not a known engine id "
                        f"({sorted(VALID_ENGINES)})"
                    )
        else:
            # model-specific pick: recommended/fastest/reliable are combo ids
            for field in ("recommended", "fastest", "reliable"):
                val = pick.get(field)
                if val is not None and val not in combos:
                    errors.append(
                        f"picks[{i}] model={model!r} {field}={val!r} not in combos"
                    )

    return errors


def check_fresh() -> list[str]:
    """Regenerate index.json in a temp file and diff against committed version."""
    errors: list[str] = []
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        result = subprocess.run(
            [sys.executable, "-I", str(ROOT / "scripts" / "results_index.py"), "--out", str(tmp_path)],
            capture_output=True, text=True, cwd=ROOT,
        )
        if result.returncode != 0:
            errors.append(f"results_index.py failed:\n{result.stderr}")
            return errors
        committed = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        generated = json.loads(tmp_path.read_text(encoding="utf-8"))
        # Ignore generatedAt and commit (they change every run).
        for key in ("generatedAt", "commit"):
            committed.pop(key, None)
            generated.pop(key, None)
        if committed != generated:
            errors.append(
                "results/index.json is stale: re-run `python scripts/results_index.py` "
                "and commit the result."
            )
    finally:
        tmp_path.unlink(missing_ok=True)
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check-fresh", action="store_true",
                        help="also regenerate and diff (CI mode)")
    args = parser.parse_args()

    errors = check()
    if args.check_fresh:
        errors.extend(check_fresh())

    if errors:
        print(f"FAIL: {len(errors)} error(s):")
        for e in errors:
            print(f"  {e}")
        sys.exit(1)
    else:
        index = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
        size_kb = INDEX_PATH.stat().st_size / 1024
        print(
            f"OK: schema={index.get('schema')!r}, "
            f"{len(index.get('results', []))} results, "
            f"{len(index.get('combos', {}))} combos, "
            f"{len(index.get('picks', []))} picks, "
            f"{size_kb:.1f} KB"
        )


if __name__ == "__main__":
    main()
