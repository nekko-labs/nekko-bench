---
status: live
last-updated: 2026-12-03
owner: Philip
---

# Tasks -- nekko-bench

---

# Part 1 -- Plan

## Stack

- **Language:** Python 3.11+ (standard library only for the runner; json/pathlib/subprocess)
- **CI:** GitHub Actions (ubuntu-latest)
- **License:** MIT

## Architecture Overview

```
/
  scripts/          Python runner and feed tools
    bench.py        main entry point
    runtimes.py     runtime control (env vars for all paths)
    agent_bench.py  agent tier (env vars for AGENT_BENCH_SHARED)
    results_index.py  generates results/index.json from run folders
    check_results.py  validates results/index.json
    scrub.py         strips private paths from run folders
    test_*.py        unit tests
  approaches/        approach JSON (website, chat, code-edit)
  prompts/           prompt set JSON
  runs/              measurement run folders
  results/
    index.json       generated feed (validated in CI)
    combos.json      curated combo catalog (source of truth)
    picks.json       recommended/fastest/reliable picks per hardware
  .github/workflows/validate.yml  CI
  .agents/skills/nekko-bench/SKILL.md
```

## Coding Conventions

- Standard library only in runner scripts (no pip installs)
- All absolute paths in scripts come from env vars with documented defaults
- `scrub.py` must be re-runnable and idempotent
- Tests pass with `python -m unittest discover -s scripts -p "test_*.py"`

## Constraints

- `results/index.json` <= 512 KB
- Schema must be `nekko-bench/results/1`
- Every combo in results must exist in combos.json

---

# Part 2 -- Tasks

## Done / Shipped

- [x] **T1** -- Create `nekko-labs/nekko-bench` repo (public, MIT) and scaffold obsurdian workspace. Done: 2026-12-03
- [x] **T2** -- Import bench/ from nekko-agent (commit e679558+) with scrub: home paths -> `~`, drop process lists, fix agent_bench SHARED and runtimes .scratch defaults to env vars. Done: 2026-12-03
- [x] **T3** -- Fix `test_injection_summary.py` encoding (pass `encoding="utf-8"` to file reads). Done: 2026-12-03
- [x] **T4** -- Create `results/combos.json` (curated catalog) and `results/picks.json` (Philip's picks). Done: 2026-12-03
- [x] **T5** -- Write `scripts/results_index.py` (generates results/index.json from run folders). Done: 2026-12-03
- [x] **T6** -- Write `scripts/check_results.py` (schema validation + size check) with unit tests. Done: 2026-12-03
- [x] **T7** -- Write `.github/workflows/validate.yml` (run tests, validate feed, fail if index.json is stale). Done: 2026-12-03
- [x] **T8** -- Write README.md, CONTRIBUTING.md, .agents/skills/nekko-bench/SKILL.md. Done: 2026-12-03
- [x] **T9** -- Push initial import to main. Done: 2026-12-03
- [x] **T10** -- nekko-agent PR #3990: delete bench/, update docs/benchmarks.md, fix all references. Done: 2026-12-03
- [x] **T13** -- Add PolyStrata as a what-if engine (`polystrata` in `runtimes.py`) and the `qwen3.6-35b-a3b` model (Unsloth UD-Q4_K_M, the GGUF PolyStrata's setup downloads). Chat, website and code-edit runs on the RTX 5090 against llama-server, llama-server-mtp and Nekko default. Done: 2026-12-03. Notes: no combos/picks yet, so the runs do not reach the app feed (T14).

- [x] **T15** -- Community speed runs: `quick.py`, `standard_run.py`, `submissions/`, `speed_index.py` and `results/speed.json`, checked in CI. Done: 2026-12-25
- [x] **T16** -- Muse Glimmer 1.5 30B and Mistral 5 Nano in `standard_run.py`: `--quant`, `--reasoning-effort` in `quick.py`, a minimum llama.cpp build per model, and build numbers read from the new `--version` format. First results: M1 Max, 64 GB. Done: 2026-12-25

## Backlog / Planned

- [ ] **T14** -- Curate `qwen3.6-35b-a3b` combos (polystrata, nekko, llama-server-mtp) in `results/combos.json` so the 2026-12-03 runs reach the feed. Added: 2026-12-03
- [ ] **T11** -- App-side reader: fetch results/index.json live, cache it, bundled snapshot (#3987 work item 6). Added: 2026-12-03
- [ ] **T12** -- Run options on the model page: show combos with their numbers and risks (#3987 work item 7). Added: 2026-12-03

- [x] Token Efficiency: paired metrics and offline shell replay, see efficiency/README.md (#2, 2026-12-04).

- [x] Token Efficiency #4: replay retrieval cost and diagnostic context coverage (2026-12-18).

- [x] Token Efficiency #4: compare live delivery strategies in efficiency/studies/repairs-v1 (2026-12-18).

- [x] #4: publish local synthetic stack study and limitations in efficiency/studies/stack (2026-12-18).

- [x] #4: optional reads, automatic retrieval and external scoring protocol; see efficiency/autonomy.md.

- [x] #4: local retrieval and Q3 comparison; see efficiency/hybrid.md.

- [x] #4: publish decision study and 24-item evidence ledger, see efficiency/studies/decision.

- [x] #4: Compare pre-change direct prompts with native workflow captures (efficiency/workflows.md).

- [x] #4: compare matched read-only tool prompts and record formatting separately.

- [x] #4: Compare paired prompt and filtering costs on ten synthetic families (efficiency/adaptive-cost.md).

- [x] #4: Regrade paired tool edits and compare time and tokens per passing repair.

- [x] #4: Audit the native optimized prompt, caller references and a verification retry.

- [x] #4: Measure prompt processing, generation, strict and layout quality, retry outcomes and offline model selection.
