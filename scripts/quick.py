"""Quick speed test of any OpenAI-compatible server, saved as a file you can share.

Start your engine with a model loaded, then:

  python scripts/quick.py --base-url http://127.0.0.1:8080/v1 \
      --engine llama.cpp --engine-version b12900 --model qwen3.8-27b \
      --weights lmstudio-community/Qwen3.8-27B-GGUF --quant Q4_K_M --by your-github-name

Sends three short chats and three code edits (the shipped approaches), one at a
time. Works on any GPU or Mac. NVIDIA cards and Macs are detected; elsewhere, or
when the server is another machine, pass --gpu and --memory-gb. GPU energy is
recorded for one local NVIDIA card and left empty everywhere else.

Writes submissions/<hardware>/<time>-<engine>-<model>.json. Replies are not saved.
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
import promptsets as ps  # noqa: E402
import speed_index as si  # noqa: E402
import website_bench as wb  # noqa: E402
from check_results import hardware_class_of  # noqa: E402
from workloads import NO_THINK  # noqa: E402

LOOPBACK = {"127.0.0.1", "localhost", "::1"}
OS_NAMES = {"Darwin": "macos", "Windows": "windows", "Linux": "linux"}


class NoPower:
    def window(self, t0: float, t1: float) -> dict:
        return {"avg_w": None, "joules": None, "samples": 0}

    def stop(self) -> None:
        pass


def sh(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def nvidia_cards() -> list[tuple[str, int, str]]:
    out = sh("nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits")
    cards = []
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 3 and parts[1].isdigit():
            cards.append((parts[0], round(int(parts[1]) / 1024), parts[2]))
    return cards


def mac_gpu_cores() -> int | None:
    """Macs with one chip name ship with different GPU sizes, so the name alone is not enough."""
    m = re.search(r"Total Number of Cores:\s*(\d+)", sh("system_profiler", "SPDisplaysDataType"))
    return int(m.group(1)) if m else None


def hardware(args: argparse.Namespace) -> dict:
    """The machine that serves the model. Flags win over detection."""
    local = urlparse(args.base_url).hostname in LOOPBACK
    gpu, memory, count, driver, cores = args.gpu, args.memory_gb, args.gpu_count, None, None
    if not local and not (gpu and memory and args.os):
        sys.exit("The server is not on this machine: pass its --gpu, --memory-gb and --os.")
    if local and not gpu:
        cards = nvidia_cards()
        if cards:
            if len({c[0] for c in cards}) > 1:
                sys.exit("Different GPUs found: pass --gpu, --memory-gb and --gpu-count for the ones in use.")
            gpu, memory, driver = cards[0][0], memory or cards[0][1], cards[0][2]
            count = count or len(cards)
        elif platform.system() == "Darwin":
            gpu = sh("sysctl", "-n", "machdep.cpu.brand_string")
            memory = memory or round(int(sh("sysctl", "-n", "hw.memsize") or 0) / 1024**3)
            cores = mac_gpu_cores()
    if not gpu or not memory:
        sys.exit("Could not detect the hardware: pass --gpu \"AMD Radeon RX 9070 XT\" --memory-gb 16.")
    return {"gpu": gpu, "class": hardware_class_of(gpu), "memoryGb": memory, "gpuCount": count or 1,
            "os": args.os or OS_NAMES.get(platform.system(), "other"), "driver": driver, "gpuCores": cores}


def steps(names: list[str]):
    """(workload, sampling, step, prompts) for each named approach's headline workload."""
    for name in names:
        ap = ps.load_approach(name).data
        groups: dict = {}
        for src in ap["prompt_sets"]:
            groups.update(ps.load_prompts(src).data["groups"])
        step = next(s for s in ap["steps"] if s["workload"] == ap["headline"])
        yield step["workload"], ap["sampling"], step, ps.expand_group(groups[step["group"]])


def measure(args: argparse.Namespace, power) -> list[dict]:
    ep = SimpleNamespace(base_url=args.base_url.rstrip("/"), model_id=args.served_model)
    if args.reasoning_effort:
        extra = {"reasoning_effort": args.reasoning_effort,
                 "chat_template_kwargs": {"reasoning_effort": args.reasoning_effort}}
    else:
        extra = dict(NO_THINK)
        if args.engine in ("ollama", "lm-studio"):
            extra["reasoning_effort"] = "none"
    wb.stream(ep, "Say hi.", 16, power, extra=extra)
    rows = []
    for workload, sampling, step, prompts in steps(args.workloads):
        for prompt in prompts:
            r = wb.stream(ep, prompt.text, step["max_tokens"], power, step.get("temperature", sampling["temperature"]),
                          sampling["seed"], extra)
            if not r["server_counted"]:
                sys.exit("This server does not report token counts when streaming, so its speed cannot be measured fairly.")
            passed = ps.check_reply(step.get("check", "none"), prompt,
                                    r["answer"] if args.reasoning_effort else r["text"])
            rows.append({"workload": workload, "ttftS": r["ttft_s"], "decodeTps": r["decode_tps"], "wallS": r["wall_s"],
                         "tokens": r["tokens"], "joules": r["joules"], "avgWatts": r["avg_w"], "passed": passed})
            print(f"  {workload}: {r['decode_tps']} tok/s, {r['tokens']} tokens, {r['wall_s']} s"
                  + ("" if passed is not False else "  (reply was wrong)"), flush=True)
    return rows


def served_model(base_url: str) -> str:
    with urllib.request.urlopen(base_url.rstrip("/") + "/models", timeout=15) as r:
        ids = [m["id"] for m in json.load(r).get("data", [])]
    if len(ids) != 1:
        sys.exit(f"Pass --served-model, one of: {', '.join(ids) or '(none listed)'}")
    return ids[0]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "-", text.lower()).strip("-.")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--base-url", required=True)
    p.add_argument("--engine", required=True, type=slug, help="llama.cpp, ollama, lm-studio, vllm, mlx-lm, nekko ...")
    p.add_argument("--engine-version", required=True)
    p.add_argument("--model", required=True, type=slug, help="short name, such as qwen3.8-27b")
    p.add_argument("--weights", required=True, help="Hugging Face repo the weights came from")
    p.add_argument("--quant", required=True, help="Q4_K_M, NVFP4, 4bit ...")
    p.add_argument("--drafter", default="none", type=slug, help="speculative decoding in use: mtp, dflash2 ... (default none)")
    p.add_argument("--by", required=True, help="your GitHub name, shown publicly")
    p.add_argument("--served-model", help="model id the server expects (default: the only one it lists)")
    p.add_argument("--workloads", nargs="+", default=["chat", "code-edit"], choices=["chat", "code-edit", "website"])
    p.add_argument("--reasoning-effort", help="for models that cannot turn thinking off: low, high ... (default: thinking off)")
    p.add_argument("--gpu")
    p.add_argument("--memory-gb", type=int, help="VRAM per card, or unified memory")
    p.add_argument("--gpu-count", type=int)
    p.add_argument("--os", choices=sorted(OS_NAMES.values()))
    p.add_argument("--notes", default="", help="launch flags that matter, context size")
    p.add_argument("--out", type=Path, default=si.SUBMISSIONS)
    args = p.parse_args()
    if args.reasoning_effort:
        args.notes = f"thinking on, effort {args.reasoning_effort}. {args.notes}".strip()

    hw = hardware(args)
    args.served_model = args.served_model or served_model(args.base_url)
    sample_power = hw["driver"] and hw["gpuCount"] == 1
    if sample_power and max(wb.gpu_util() for _ in range(3)) > 10:
        sys.exit("The GPU is busy. Close whatever is using it and try again.")
    power = wb.Power() if sample_power else NoPower()
    print(f"{hw['gpu']} ({hw['memoryGb']} GB), {args.engine} {args.engine_version}, {args.model} {args.quant}")
    now = datetime.now(timezone.utc)
    try:
        time.sleep(0.5)
        samples = measure(args, power)
    finally:
        power.stop()

    data = {"schema": si.SUBMISSION_SCHEMA, "measuredAt": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "by": args.by,
            "hardware": hw, "engine": {"name": args.engine, "version": args.engine_version},
            "model": {"name": args.model, "weights": args.weights, "quant": args.quant, "drafter": args.drafter},
            "notes": args.notes, "samples": samples}
    problems = si.check_submission(data)
    if problems:
        # Kept outside submissions/, so a long run is not lost if the check itself is wrong.
        with tempfile.NamedTemporaryFile("w", prefix="nekko-bench-", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        print("This run failed the checks and cannot be shared:\n  " + "\n  ".join(problems) + f"\nThe data is in {f.name}")
        return 1
    dest = args.out / hw["class"] / f"{now:%Y%m%dT%H%M%SZ}-{args.engine}-{args.model}.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {dest}\nTo share it, open a pull request that adds this file.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
