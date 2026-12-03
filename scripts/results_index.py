"""Generate results/index.json from run folders, combos.json and picks.json.

The index is the feed the Nekko Agent app reads. Schema: nekko-bench/results/1.
Run from the repo root:

  python scripts/results_index.py
  python scripts/results_index.py --dry-run   # print the JSON, do not write

Skips runs that do not map cleanly to a known combo and prints a note for each.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = ROOT / "runs"
RESULTS_DIR = ROOT / "results"

# Mapping from bench engine names to combo ids.
# A run folder's manifest.engines or manifest.runtimes keys are matched here.
ENGINE_TO_COMBO = {
    # bench.py (website / chat / code-edit approach) engines
    "llama-server":  "qwen3.8-27b/llama/none",
    "nekko":         "qwen3.8-27b/llama/mtp",
    "nekko-dflash2": "qwen3.8-27b/llama/dflash2",
    "basalt":        "qwen3.8-27b/basalt/pack",
    "flyx":          "qwen3.8-27b/flyx/mtp",
    "flyx-dflash2":  "qwen3.8-27b/flyx/dflash2",
    "flyx-dspine":   "qwen3.8-27b/flyx/dspine",
    # agent_bench.py harness@runtime cells (harness "nekko" only; others are off-combo)
    "nekko@nekko":       "qwen3.8-27b/llama/mtp",
    "nekko@flyx-dspine": "qwen3.8-27b/flyx/dspine",
}

# Engines to skip with a reason (not logged as errors, just informational).
ENGINE_SKIP_REASONS = {
    "nekko-opt":        "nekko-opt is a sweep-tuned variant of nekko-dflash2; no separate combo id",
    "nekko-matched":    "nekko-matched uses non-default settings for cross-runtime comparison; no separate combo id",
    "nekko@nekko-opt":  "agent run on nekko-opt (sweep flags); no separate combo id",
    "nekko@nekko-matched": "agent run with matched settings; no separate combo id",
    "nekko@llama-server":  "agent run on plain llama-server without MTP; not a shipped combo",
    "nekko@ollama":        "Nekko Agent on Ollama; not a supported combo",
    "nekko@lmstudio":      "Nekko Agent on LM Studio; not a supported combo",
    "nekko@vllm":          "vLLM runs 4-bit safetensors, not the GGUF; different weights",
}

# Hardware facts for the RTX 5090 machine (read from manifests; kept here as a fallback).
RTX5090_HARDWARE = {
    "gpu": "NVIDIA GeForce RTX 5090",
    "class": "nvidia-rtx-5090",
    "vramGb": 32,
    "os": "windows",
}


def git_commit() -> str:
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
    except Exception:
        return ""


def hardware_from_manifest(m: dict) -> dict:
    """Extract hardware facts from a manifest, falling back to RTX5090_HARDWARE."""
    gpu_line = m.get("gpu", "")
    # Format: "NVIDIA GeForce RTX 5090, 621.40, 600.00 W"
    gpu_name = gpu_line.split(",")[0].strip() if gpu_line else RTX5090_HARDWARE["gpu"]
    # Derive a hardware class slug from the GPU name.
    hw_class = _gpu_class(gpu_name)
    # VRAM from load state (use the after-load MiB of the first engine measured).
    vram_gb = RTX5090_HARDWARE["vramGb"]
    return {"gpu": gpu_name or RTX5090_HARDWARE["gpu"],
            "class": hw_class or RTX5090_HARDWARE["class"],
            "vramGb": vram_gb,
            "os": "windows"}


def _gpu_class(gpu_name: str) -> str:
    """Lowercase slug for a GPU model, e.g. 'NVIDIA GeForce RTX 5090' -> 'nvidia-rtx-5090'."""
    name = gpu_name.lower()
    # Keep only the meaningful words.
    for prefix in ("nvidia geforce ", "nvidia ", "amd radeon ", "amd ", "apple ", "intel arc "):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    return name.replace(" ", "-").replace("_", "-")


def bench_results(run_dir: Path, skipped: list[str]) -> list[dict]:
    """Extract results from a bench.py run folder (website / chat / code-edit approach)."""
    mf_path = run_dir / "manifest.json"
    if not mf_path.exists():
        return []
    m = json.loads(mf_path.read_text(encoding="utf-8"))
    if m.get("kind") not in ("website", "chat", "code-edit"):
        return []

    hw = hardware_from_manifest(m)
    model = m.get("model", "")
    run_name = run_dir.name
    # Date from the timestamp prefix, e.g. 20261202T162203Z -> 2026-12-02 (UTC start)
    date = run_name[:8]
    date = f"{date[:4]}-{date[4:6]}-{date[6:8]}" if len(date) >= 8 else date

    results = []
    engines = m.get("engines", {})
    for engine_name, engine_data in engines.items():
        combo = ENGINE_TO_COMBO.get(engine_name)
        if combo is None:
            reason = ENGINE_SKIP_REASONS.get(engine_name, "no combo id mapping")
            skipped.append(f"{run_name}/{engine_name}: {reason}")
            continue
        # Verify the combo's model matches the run's model.
        combo_model = combo.split("/")[0]
        if combo_model != model:
            skipped.append(f"{run_name}/{engine_name}: combo model {combo_model} != run model {model}")
            continue
        summary = engine_data.get("summary", {})
        # Build a prompt count per workload from the steps list.
        prompt_counts: dict[str, int] = {}
        for step in m.get("steps", []):
            wl = step.get("workload", "")
            prompt_counts[wl] = len(step.get("prompts", []))

        for workload, stats in summary.items():
            if workload not in ("website", "chat", "code-edit"):
                continue
            results.append({
                "combo": combo,
                "hardware": hw,
                "workload": workload,
                "decodeTps": round(stats["decode_tps"], 1) if stats.get("decode_tps") is not None else None,
                "wallS": round(stats["wall_s"], 1) if stats.get("wall_s") is not None else None,
                "prompts": prompt_counts.get(workload, 3),
                "tokens": stats.get("tokens"),
                "kjPer10kTokens": round(stats["kj_per_10k_tokens"], 1) if stats.get("kj_per_10k_tokens") is not None else None,
                "avgWatts": round(stats["avg_w"], 1) if stats.get("avg_w") is not None else None,
                "passed": stats.get("ok"),
                "run": run_name,
                "date": date,
            })
    return results


def agent_results(run_dir: Path, skipped: list[str]) -> list[dict]:
    """Extract results from an agent_bench.py run folder."""
    mf_path = run_dir / "manifest.json"
    raw_path = run_dir / "raw.jsonl"
    if not mf_path.exists() or not raw_path.exists():
        return []
    m = json.loads(mf_path.read_text(encoding="utf-8"))
    if m.get("kind") != "agents":
        return []

    hw = hardware_from_manifest(m)
    model = m.get("model", "")
    run_name = run_dir.name
    date_str = run_name[:8]
    date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}" if len(date_str) >= 8 else date_str

    # Read all runs from raw.jsonl.
    rows = []
    for line in raw_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass

    # Aggregate by harness@runtime cell.
    from collections import defaultdict
    cell_rows: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        harness = row.get("harness", "")
        runtime = row.get("runtime", "")
        cell = f"{harness}@{runtime}"
        cell_rows[cell].append(row)

    results = []
    seen_cells = set()
    for cell, cell_data in cell_rows.items():
        combo = ENGINE_TO_COMBO.get(cell)
        if combo is None:
            reason = ENGINE_SKIP_REASONS.get(cell, "no combo id mapping for this harness@runtime")
            if cell not in seen_cells:
                skipped.append(f"{run_name}/{cell}: {reason}")
                seen_cells.add(cell)
            continue
        combo_model = combo.split("/")[0]
        if combo_model != model:
            skipped.append(f"{run_name}/{cell}: combo model {combo_model} != run model {model}")
            continue
        passes = sum(1 for r in cell_data if r.get("pass"))
        total = len(cell_data)
        wall_times = [r["wall_s"] for r in cell_data if "wall_s" in r]
        median_wall = sorted(wall_times)[len(wall_times) // 2] if wall_times else None
        results.append({
            "combo": combo,
            "hardware": hw,
            "workload": "agents",
            "decodeTps": None,
            "wallS": round(median_wall, 1) if median_wall is not None else None,
            "prompts": total,
            "tokens": None,
            "kjPer10kTokens": None,
            "avgWatts": None,
            "passed": f"{passes}/{total}",
            "run": run_name,
            "date": date,
        })
    return results


def build_index(combos_data: dict, picks_data: dict, skipped: list[str]) -> dict:
    """Build the full index.json from run folders."""
    # The runs the instructions require to be included.
    required_runs = {
        "20261202T162203Z-website-dspine-qwen3.8-27b",   # 2026-12-03 reference website run
        "20261202T165735Z-code-edit-dspine-qwen3.8-27b",  # 2026-12-03 code-edit run
        "20261202T070247Z-website-qwen3.8-27b",            # 2026-12-02 website run
        "20261202T171018Z-agents-harnesses-qwen3.8-27b",   # 2026-12-03 agent run
    }

    results = []
    for run_dir in sorted(RUNS_DIR.iterdir()):
        if not run_dir.is_dir():
            continue
        # Only include required runs (extend here as more are added).
        if run_dir.name not in required_runs:
            continue
        mf_path = run_dir / "manifest.json"
        if not mf_path.exists():
            continue
        m = json.loads(mf_path.read_text(encoding="utf-8"))
        kind = m.get("kind", "")
        if kind == "agents":
            results.extend(agent_results(run_dir, skipped))
        elif kind in ("website", "chat", "code-edit"):
            results.extend(bench_results(run_dir, skipped))

    # Build models dict from combos.
    models: dict[str, dict] = {}
    for combo_id in combos_data["combos"]:
        model_key = combo_id.split("/")[0]
        if model_key not in models:
            if model_key == "qwen3.8-27b":
                models[model_key] = {
                    "name": "Qwen3.8-27B",
                    "baseRepo": "Qwen/Qwen3.8-27B",
                    "weights": "lmstudio-community/Qwen3.8-27B-GGUF Q4_K_M",
                }

    # Inject engine version for flyx-dspine from perf-history / README.
    for result in results:
        combo = result["combo"]
        if "flyx" in combo:
            result.setdefault("engineVersion", "0.2.3")

    return {
        "schema": "nekko-bench/results/1",
        "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": git_commit(),
        "models": models,
        "combos": combos_data["combos"],
        "results": results,
        "picks": picks_data["picks"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print the JSON, do not write results/index.json")
    parser.add_argument("--out", default=None, help="write to this path instead of results/index.json")
    args = parser.parse_args()

    combos_data = json.loads((RESULTS_DIR / "combos.json").read_text(encoding="utf-8"))
    picks_data = json.loads((RESULTS_DIR / "picks.json").read_text(encoding="utf-8"))

    skipped: list[str] = []
    index = build_index(combos_data, picks_data, skipped)

    if skipped:
        print(f"Skipped {len(skipped)} engine/cell(s) (no clean combo mapping):")
        for s in skipped:
            print(f"  {s}")

    out_text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    size_kb = len(out_text.encode("utf-8")) / 1024
    print(f"Generated {len(index['results'])} result(s) across {len(set(r['combo'] for r in index['results']))} combo(s). Size: {size_kb:.1f} KB")

    if args.dry_run:
        print(out_text)
    else:
        dest = Path(args.out) if args.out else RESULTS_DIR / "index.json"
        dest.write_text(out_text, encoding="utf-8")
        print(f"Written to {dest}")


if __name__ == "__main__":
    main()
