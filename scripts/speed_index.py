"""Check shared speed runs and build results/speed.json, the public speed feed.

  python scripts/speed_index.py           # check submissions/ and write the feed
  python scripts/speed_index.py --check   # CI: also fail if the feed is out of date

Reads submissions/**/*.json (from quick.py) and the engine rows already in
results/index.json. Figures are computed here from each run's samples, never
taken from a total the submitter typed. results/index.json, the feed the Nekko
Agent app reads, is not changed.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scrub  # noqa: E402
from check_results import hardware_class_of  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SUBMISSIONS = ROOT / "submissions"
FEED = ROOT / "results" / "speed.json"
SUBMISSION_SCHEMA = "nekko-bench/submission/1"
FEED_SCHEMA = "nekko-bench/speed/1"
WORKLOADS = {"chat", "code-edit", "website"}
MIN_SAMPLES = 3
AGREE = 0.15  # runs by different people within 15% confirm each other

TEXT = {"by": 39, "notes": 500}
SHAPE = {
    "hardware": {"gpu": str, "class": str, "memoryGb": int, "gpuCount": int, "os": str},
    "engine": {"name": str, "version": str},
    "model": {"name": str, "weights": str, "quant": str, "drafter": str},
}


def _number(v: object) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and 0 < v < 1e7


def check_submission(d: object) -> list[str]:
    """Why this run cannot be accepted, or []."""
    if not isinstance(d, dict):
        return ["not a JSON object"]
    bad = []
    if d.get("schema") != SUBMISSION_SCHEMA:
        bad.append(f"schema must be {SUBMISSION_SCHEMA}")
    try:
        datetime.strptime(d.get("measuredAt", ""), "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        bad.append("measuredAt must look like 2026-12-25T09:00:00Z")
    for key, limit in TEXT.items():
        if not isinstance(d.get(key), str) or len(d[key]) > limit:
            bad.append(f"{key} must be text of at most {limit} characters")
    if isinstance(d.get("by"), str) and not re.fullmatch(r"[A-Za-z0-9-]+", d["by"]):
        bad.append("by must be a GitHub name")
    for part, fields in SHAPE.items():
        got = d.get(part) if isinstance(d.get(part), dict) else {}
        for field, kind in fields.items():
            v = got.get(field)
            if type(v) is not kind or not v or (kind is str and len(v) > 120) or (kind is int and v < 1):
                bad.append(f"{part}.{field} is missing or invalid")
    cores = d["hardware"].get("gpuCores") if isinstance(d.get("hardware"), dict) else None
    if cores is not None and (type(cores) is not int or cores < 1):
        bad.append("hardware.gpuCores must be a whole number or null")
    if bad:
        return bad
    if d["hardware"]["class"] != hardware_class_of(d["hardware"]["gpu"]):
        bad.append(f"hardware.class should be {hardware_class_of(d['hardware']['gpu'])}")
    if any(p.search(json.dumps(d, ensure_ascii=False)) for p in scrub._VERIFY_PATTERNS):
        bad.append("contains a home folder path")

    samples = d.get("samples")
    if not isinstance(samples, list) or not samples or not all(isinstance(s, dict) for s in samples):
        return bad + ["samples must be a list of requests"]
    counts: dict[str, int] = defaultdict(int)
    for i, s in enumerate(samples):
        if s.get("workload") not in WORKLOADS:
            bad.append(f"samples[{i}]: unknown workload")
            continue
        counts[s["workload"]] += 1
        if not all(_number(s.get(k)) for k in ("ttftS", "decodeTps", "wallS", "tokens")):
            bad.append(f"samples[{i}]: ttftS, decodeTps, wallS and tokens must be positive numbers")
            continue
        if any(s.get(k) is not None and not _number(s[k]) for k in ("joules", "avgWatts")):
            bad.append(f"samples[{i}]: energy must be a positive number or null")
        if s.get("passed") not in (True, False, None):
            bad.append(f"samples[{i}]: passed must be true, false or null")
        # Decoding cannot take longer than the request, with 20 ms for rounding the times. The speed is
        # rounded to 0.1 tok/s, which on a long, slow reply is worth more than a second.
        if (s["tokens"] - 1) / (s["decodeTps"] + 0.05) > s["wallS"] - s["ttftS"] + 0.02:
            bad.append(f"samples[{i}]: the speed does not match the tokens and time")
    bad += [f"{w}: at least {MIN_SAMPLES} requests needed" for w, n in counts.items() if n < MIN_SAMPLES]
    return bad


def rows_of(d: dict, source: str) -> list[dict]:
    by_workload = defaultdict(list)
    for s in d["samples"]:
        by_workload[s["workload"]].append(s)
    out = []
    for workload, ss in by_workload.items():
        tokens = sum(s["tokens"] for s in ss)
        joules = [s.get("joules") for s in ss]
        graded = [s["passed"] for s in ss if s.get("passed") is not None]
        out.append({
            "model": d["model"]["name"], "weights": d["model"]["weights"], "quant": d["model"]["quant"],
            "engine": d["engine"]["name"], "engineVersion": d["engine"]["version"], "drafter": d["model"]["drafter"],
            "gpu": d["hardware"]["gpu"], "hardwareClass": d["hardware"]["class"],
            "memoryGb": d["hardware"]["memoryGb"], "gpuCount": d["hardware"]["gpuCount"],
            "gpuCores": d["hardware"].get("gpuCores"), "os": d["hardware"]["os"],
            "workload": workload,
            "decodeTps": round(statistics.median(s["decodeTps"] for s in ss), 1),
            "ttftS": round(statistics.median(s["ttftS"] for s in ss), 3),
            "kjPer10kTokens": None if None in joules else round(sum(joules) / tokens * 10, 1),
            "passed": f"{sum(graded)}/{len(graded)}" if graded else None,
            "by": d["by"], "date": d["measuredAt"][:10], "source": source,
        })
    return out


def reference_rows(index: dict) -> list[dict]:
    """The engine rows Nekko Labs measured with bench.py, already in the app's feed."""
    out = []
    for r in index["results"]:
        if r["workload"] not in WORKLOADS or r["decodeTps"] is None:
            continue
        model, engine, drafter = r["combo"].split("/")
        repo, quant = index["models"][model]["weights"].rsplit(" ", 1)
        if engine == "basalt":  # serves its own weights, see results/combos.json
            repo, quant = "jesdga/Qwen3.8-27B-Basalt", "NVFP4"
        hw = r["hardware"]
        out.append({
            "model": model, "weights": repo, "quant": quant,
            "engine": "llama.cpp" if engine == "llama" else engine, "engineVersion": r.get("engineVersion"),
            "drafter": drafter, "gpu": hw["gpu"], "hardwareClass": hw["class"], "memoryGb": hw["vramGb"],
            "gpuCount": 1, "gpuCores": None, "os": hw["os"], "workload": r["workload"], "decodeTps": r["decodeTps"], "ttftS": None,
            "kjPer10kTokens": r["kjPer10kTokens"], "passed": None if r["passed"] == "n/a" else r["passed"],
            "by": "nekko-labs", "date": r["date"], "source": f"runs/{r['run']}",
        })
    return out


def mark_confirmed(rows: list[dict]) -> None:
    """A row is confirmed when someone else got within 15% on the same setup."""
    groups = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in ("model", "quant", "engine", "drafter", "hardwareClass", "memoryGb", "gpuCount", "gpuCores",
                                    "workload"))].append(r)
    for group in groups.values():
        for r in group:
            r["confirmed"] = any(o["by"].lower() != r["by"].lower()
                                 and abs(o["decodeTps"] - r["decodeTps"]) <= AGREE * max(o["decodeTps"], r["decodeTps"])
                                 for o in group)


def build(folder: Path = SUBMISSIONS, index_path: Path = ROOT / "results" / "index.json") -> tuple[dict, list[str]]:
    rows, errors = reference_rows(json.loads(index_path.read_text(encoding="utf-8"))), []
    for path in sorted(folder.rglob("*.json")):
        name = path.relative_to(folder).as_posix()
        try:
            d = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            errors.append(f"{name}: not readable JSON ({e})")
            continue
        problems = check_submission(d)
        errors += [f"{name}: {p}" for p in problems]
        if not problems:
            rows += rows_of(d, f"submissions/{name}")
    mark_confirmed(rows)
    rows.sort(key=lambda r: (r["model"], r["hardwareClass"], r["workload"], -r["decodeTps"], r["source"]))
    return {"schema": FEED_SCHEMA, "rows": rows}, errors


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="do not write; fail if results/speed.json is out of date")
    args = p.parse_args()
    feed, errors = build()
    text = json.dumps(feed, indent=1, ensure_ascii=False) + "\n"
    if args.check and not errors and (not FEED.exists() or FEED.read_text(encoding="utf-8") != text):
        errors.append("results/speed.json is out of date: run python scripts/speed_index.py")
    if errors:
        print("FAIL:\n  " + "\n  ".join(errors))
        return 1
    if not args.check:
        FEED.write_text(text, encoding="utf-8")
    print(f"OK: {len(feed['rows'])} rows, {len({r['hardwareClass'] for r in feed['rows']})} kinds of hardware")
    return 0


if __name__ == "__main__":
    sys.exit(main())
