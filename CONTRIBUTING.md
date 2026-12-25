# Contributing

## Share a quick speed run (any GPU or Mac)

The easiest way is the standard run, which starts the engine for you:
[step by step](submissions/README.md#the-standard-run-step-by-step-on-a-mac). To test an engine you
already use, follow the rest of this section.

Start any engine with an OpenAI-compatible server and one model loaded, then run:

```
python scripts/quick.py --base-url http://127.0.0.1:8080/v1 \
    --engine llama.cpp --engine-version b12900 --model qwen3.8-27b \
    --weights lmstudio-community/Qwen3.8-27B-GGUF --quant Q4_K_M --by your-github-name
python scripts/speed_index.py
```

It needs Python 3.9 or newer and nothing else. Open a pull request with the new file in
`submissions/` and the updated `results/speed.json`. See [submissions/README.md](submissions/README.md).

## Adding a run

A run is a folder under `runs/` produced by `scripts/bench.py`. Add yours by PR.

**What is accepted:**

- A run that follows all the benchmark rules (distinct prompts, GPU idle check, complete replies, stable speed, one engine at a time). The run folder's `manifest.json` records whether the run passed.
- A new hardware profile: include the GPU, VRAM, CPU, RAM, OS, driver in the manifest.
- A run on hardware already measured, so we have a second data point.

**What is not accepted:**

- Runs with fabricated numbers or missing machine facts.
- Runs on hardware that is not reproducibly identifiable (the GPU model must be clear).
- Runs that failed the benchmark's validity checks (they belong in `exploratory-kept/` with a note, not in `runs/`).

**Steps:**

1. Clone the repo and run the benchmark:
   ```
   git clone https://github.com/nekko-labs/nekko-bench
   cd nekko-bench
   python scripts/bench.py --approach website --engines llama-server,nekko --model qwen3.8-27b
   ```
   (Substitute the engines you measured. See `python scripts/bench.py --list` for options.)

2. Scrub your run to remove home paths and process lists before sharing:
   ```
   python scripts/scrub.py runs/<your-run-folder>
   ```

3. If your run maps to a known combo id (see `results/combos.json`), regenerate the feed and validate:
   ```
   python scripts/results_index.py
   python scripts/check_results.py
   ```
   Include the updated `results/index.json` in your PR.

4. Open a PR. Title: `Add run: <approach> on <GPU>, <date>`. Include:
   - The run folder (with the scrubbed manifest).
   - The updated `results/index.json` if applicable.
   - A short description of the machine and what you measured.

## Adding a prompt set or approach

Prompt sets live in `prompts/`, approaches in `approaches/`. Each is a JSON file following the schema in README.md.

1. Copy an existing file and change `name`, `author`, `description`, and the prompts or steps.
2. Validate it without the GPU:
   ```
   python scripts/bench.py --approach <file> --prompts <file> --engines nekko --model qwen3.8-27b --dry-run
   python -m unittest discover -s scripts -p "test_promptsets.py"
   ```
3. Open a PR with the new file and a short description of what it measures and why.

## Credit

The first prompt in `prompts/chat-throughput.json` is from Alex Ziskind's [llama-throughput-lab](https://github.com/alexziskind1/llama-throughput-lab) (MIT License, Copyright (c) 2025 Alex Ziskind). Credit is in the prompt set's `description` field.

The runtime measurement scripts use [llama-benchy](https://github.com/alexziskind1/llama-benchy) (MIT) at a pinned commit through `uvx`. It is not vendored.

## CI

All PRs run the unit tests and validate `results/index.json`. CI must pass before merge.
