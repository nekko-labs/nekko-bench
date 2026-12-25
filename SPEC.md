---
status: live
last-updated: 2026-12-03
owner: Philip
---

# Spec -- nekko-bench

> **Source of truth for the project.** Describes what we are building and why.

## Vision

A public, reproducible benchmark of local AI engines and agent harnesses. Anyone with an NVIDIA GPU can clone it, rerun it, and add their own numbers by PR. The results feed is a validated JSON file the Nekko Agent app reads live to show users what to expect from each engine on hardware like theirs.

## Why It Exists

Nekko Agent runs local models. Users need to know what they will get: how fast each engine runs, how much energy it uses, and which is best for their use case. The numbers lived inside the nekko-agent repo (bench/), which made them hard to share or contribute to. A public, separately maintained repo:

- Lets anyone rerun the benchmark on their own hardware
- Lets the community contribute hardware profiles by PR
- Gives the app a stable, versioned feed URL it can cache

## Who It's For

- **Nekko Labs**: the benchmark that feeds the app
- **Power users**: people who want to understand the numbers before choosing an engine
- **Contributors**: people who measured on their own hardware and want to share it

## User Journeys

1. A user opens the Nekko Agent model page. The app fetches `results/index.json`, shows tok/s and energy for their hardware class, and labels engines Recommended / Fastest / Most Reliable.
2. A researcher clones the repo, runs `python scripts/bench.py --approach website --engines flyx,llama-server --model qwen3.8-27b`, and opens a PR adding their run folder.
3. An agent reads the `nekko-bench` skill, checks the GPU is idle, runs the benchmark, and reports the table.

## What Success Looks Like

- Feed URL is stable and app reads it on first launch
- CI validates the feed on every PR
- At least one outside contributor adds a run within 60 days of launch

## Feature Set

### Results feed [shipped]

`results/index.json` at `https://raw.githubusercontent.com/nekko-labs/nekko-bench/main/results/index.json`. Schema `nekko-bench/results/1`. Generated from run folders by `scripts/results_index.py`, validated by `scripts/check_results.py`. At most 512 KB. Includes:
- `combos`: curated catalog of run options with label, summary, risks
- `results`: measured numbers per combo, hardware class, workload
- `picks`: Philip's recommended / fastest / reliable choices per model and hardware

### Run harness [shipped]

Standard-library Python 3 (`scripts/bench.py`). No install required. Measures tok/s, wall clock, GPU energy (nvidia-smi), passes completeness checks. Writes a run folder with manifest, raw.jsonl, results.md.

### Scrub [shipped]

`scripts/scrub.py` strips home paths and process command-line lists from run folders so contributors can safely share their data.

### Community speed runs [first version]

A broad, public database of local model speed across many GPUs and Macs. Anyone runs `scripts/quick.py` against the engine they already use and shares one small file by pull request. `scripts/speed_index.py` checks every file, computes the figures from its samples and builds `results/speed.json` (schema `nekko-bench/speed/1`). A row is marked confirmed when a different person gets within 15% on the same setup. The app's feed, `results/index.json`, is separate and unchanged.

`scripts/standard_run.py` can also run Muse Glimmer 1.5 30B and Mistral 5 Nano when they are named. Neither can turn thinking off, so they run at low effort, their notes say so, and edits are judged on the answer without the reasoning.

### CI [shipped]

GitHub Actions: unit tests + feed validation on every PR.

### Agent skill [shipped]

`.agents/skills/nekko-bench/SKILL.md` -- drives the harness from an agent.

## Scope Boundaries

- Not a model quality benchmark (completeness only, not correctness beyond the check)
- Not a hosted API (raw GitHub URL is the first endpoint)
- Full engine comparisons and energy stay Windows/NVIDIA first (Apple Silicon via stream_bench.py); community speed runs work on any hardware

## Open Questions

- When should a run be excluded from the feed? (current: include everything that maps to a known combo)
- Feed signing: should index.json be signed? (deferred)

## Token Efficiency
Contributors compare individual and stacked techniques against the same workloads across cost, speed, quality and reliability. Offline estimates stay separate from measured runs and the engine feed.

Offline evidence trials compare raw, preview, lookup and combined policies including simulated follow-up calls and character costs, separate from model measurements.

The exploratory lab reports local model tokens, latency and held-out patch selection grades separately from offline estimates.

The exploratory stack study reports paired local model trials separately from CPU measurements and routing replays.

The efficiency lab compares optional reads and automatic context against matched controls. External retrieval scoring uses public fixture exports, not automatic uploads.

The lab compares local lexical, vector and hybrid ranking separately from downstream model behavior.

The efficiency lab records an integration decision per technique, separates synthetic controls from native loop results and lists unverified adoption gates.

The efficiency lab pins direct user-only controls separately from versioned native first-request policies, without changing engine recommendations.

Matched tool controls share one synthetic read permission and grade exact output separately from code presence.

The prompt-cost screen compares matched requests with exact grading and charges failed responses to both token and latency cost per correct response. See [adaptive costs](efficiency/adaptive-cost.md).

The bounded edit screen measures matched read and edit calls on disposable source copies, grading behavior without executing generated code. See [repair results](efficiency/bounded-edits.md).

Compare native wording with matched edits, optional references and one verification retry. See [results](efficiency/optimized-trials.md).

The multi-metric [optimization scorecard](efficiency/impact.md) compares paired local requests and reports replayed routing and repair metrics separately. It does not estimate provider bills or alter the feed.
