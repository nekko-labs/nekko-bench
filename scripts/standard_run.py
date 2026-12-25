"""The standard speed run: the same two models and engine settings on every machine.

  python3 scripts/standard_run.py --by your-github-name

Needs llama.cpp's `llama-server` (on a Mac: `brew install llama.cpp`). For each
model it starts the server, which downloads the model the first time, runs
quick.py against it and stops the server. Files land in submissions/.

Two newer models run only when named, because one of them needs far more memory:

  python3 scripts/standard_run.py --by your-github-name --models muse-glimmer-1.5-30b mistral-5-nano

They cannot turn thinking off, so they run at low effort and their files say so.
"""

from __future__ import annotations

import argparse
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODELS = {
    "gemma-4-e4b-qat": ("google/gemma-4-E4B-it-qat-q4_0-gguf", "", "q4_0"),
    "qwen3.8-27b": ("lmstudio-community/Qwen3.8-27B-GGUF", ":Q4_K_M", "Q4_K_M"),
    "muse-glimmer-1.5-30b": ("AtomicChat/Muse-Glimmer-1.5-30B-GGUF", ":Q4_K_M", "Q4_K_M"),
    # 95B with 6.7B active. Q3_K_M (48 GB) is the largest file a 64 GB Mac holds; a 32 GB card needs --quant IQ2_XXS.
    "mistral-5-nano": ("AtomicChat/NemoChonk-Nano-95B-A7B-GGUF", ":Q3_K_M", "Q3_K_M"),
}
STANDARD = ["gemma-4-e4b-qat", "qwen3.8-27b"]
EFFORT = {"muse-glimmer-1.5-30b": "low", "mistral-5-nano": "low"}
MIN_BUILD = {"muse-glimmer-1.5-30b": 12406, "mistral-5-nano": 13465}  # older llama.cpp cannot load the file
# Mistral's template, from llama.cpp itself, keeps the reasoning apart from the answer.
TEMPLATES = {"mistral-5-nano": "https://raw.githubusercontent.com/ggml-org/llama.cpp/b13494/models/templates/mistralai-NemoChonk.jinja"}
FLAGS = ["-c", "16384", "-np", "1", "-ngl", "999", "--no-mmproj"]


def out(*cmd: str) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return p.stdout + p.stderr


def power_problem() -> str | None:
    """On a Mac, battery and Low Power Mode both slow the chip down."""
    if sys.platform != "darwin":
        return None
    if "AC Power" not in out("pmset", "-g", "batt"):
        return "Plug in the charger first: Macs run slower on battery."
    if re.search(r"lowpowermode\s+1", out("pmset", "-g")):
        return "Turn off Low Power Mode first (System Settings, Battery)."
    return None


def build_number(version_text: str) -> int | None:
    """From "version: 12969 (abc)" or, in newer releases, "version: 1.2.0-dev (build 13494, commit abc)"."""
    m = re.search(r"\bbuild:?\s*(\d+)", version_text) or re.search(r"version:\s*(\d+)\s", version_text)
    return int(m.group(1)) if m else None


def template_flags(name: str) -> list[str]:
    if name not in TEMPLATES:
        return []
    path = Path(tempfile.mkdtemp()) / "template.jinja"
    with urllib.request.urlopen(TEMPLATES[name], timeout=30) as r:
        path.write_bytes(r.read())
    return ["--jinja", "--chat-template-file", str(path)]


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_ready(server: subprocess.Popen, url: str) -> bool:
    """True once the model is loaded, False if the server stopped. The first download can take long."""
    while server.poll() is None:
        try:
            with urllib.request.urlopen(url + "/models", timeout=5) as r, \
                    urllib.request.urlopen(url.replace("/v1", "/health"), timeout=5) as h:
                if r.status == h.status == 200:
                    return True
        except (urllib.error.URLError, OSError):
            pass
        time.sleep(1)
    return False


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--by", required=True, help="your GitHub name, shown publicly")
    p.add_argument("--models", nargs="+", choices=list(MODELS), default=STANDARD)
    p.add_argument("--quant", help="another quantization from the same repository, with one --models name")
    p.add_argument("--llama-server", default="llama-server", help="path, if it is not on PATH")
    p.add_argument("--skip-power-check", action="store_true", help=argparse.SUPPRESS)
    args, extra = p.parse_known_args()  # anything else goes to quick.py: --gpu, --memory-gb, --out

    if args.quant and len(args.models) != 1:
        p.error("--quant needs exactly one --models name")

    exe = shutil.which(args.llama_server)
    if not exe:
        sys.exit("llama-server was not found. On a Mac: brew install llama.cpp")
    problem = None if args.skip_power_check else power_problem()
    if problem:
        sys.exit(problem)
    build = build_number(out(exe, "--version"))
    version = f"b{build}" if build else "unknown"
    for name in args.models:
        if build and build < MIN_BUILD.get(name, 0):
            sys.exit(f"{name} needs llama.cpp b{MIN_BUILD[name]} or newer; this is {version}.")

    failed = []
    for name in args.models:
        repo, tag, quant = MODELS[name]
        if args.quant:
            tag, quant = f":{args.quant}", args.quant
        effort = ["--reasoning-effort", EFFORT[name]] if name in EFFORT else []
        template = template_flags(name)
        port = free_port()
        url = f"http://127.0.0.1:{port}/v1"
        print(f"\n{name}: starting (the first time downloads the model, which can take a while)", flush=True)
        with tempfile.NamedTemporaryFile("w", suffix=".log", delete=False) as log:
            server = subprocess.Popen([exe, "-hf", repo + tag, "--host", "127.0.0.1", "--port", str(port), *FLAGS, *template],
                                      stdout=log, stderr=subprocess.STDOUT)
        try:
            ok = wait_ready(server, url) and subprocess.run(
                [sys.executable, str(HERE / "quick.py"), "--base-url", url, "--engine", "llama.cpp",
                 "--engine-version", version, "--model", name, "--weights", repo, "--quant", quant,
                 "--by", args.by, "--notes", "standard run: " + " ".join(FLAGS), *effort, *extra]).returncode == 0
        finally:
            server.terminate()
            try:
                server.wait(timeout=20)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
        if not ok:
            failed.append(f"{name} (server log: {log.name})")
    if failed:
        print("\nDid not finish: " + ", ".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
