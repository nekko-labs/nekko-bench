# Nekko Optimized: native wording and feedback

Agent [7366600e7](https://github.com/nekko-labs/nekko-agent/pull/5440), Bench 2da9bf4. Windows RTX 5090, Qwen3 8B Q4_K_M. The concise production candidate used 34.3% fewer tokens and 23.8% less time per attempt than the same revision's explicit Large wording. Both fixed cases 0, 1, 2 and 7. This is not the one-line experimental prompt and not an end-to-end desktop timing.

| Policy | Passing | Mean tokens | Mean ms | Tokens/pass | ms/pass | Denied calls |
|---|---:|---:|---:|---:|---:|---:|
| Full |8/16|8855.38|1089.10|17710.75|2178.20|0|
| Optimized |8/16|5814.12|829.81|11628.25|1659.63|2|
| Optimized + references |8/16|5830.50|828.92|11661.00|1657.83|2|
| Optimized + verification retry |10/16|6905.88|999.45|11049.40|1599.12|6|

[64 traces](optimized-trials.jsonl). Each condition repeated the same eight mutations twice. All 64 read the function. Full made 16 accepted edits, optimized and references each 14, retry 16 including corrections. The gate refused invalid calls; traces do not distinguish the cause of denial. The reference experiment appended up to four in-file lines containing the function call, not semantic retrieval. The retry experiment supplied failing labels after an accepted edit and allowed one correction within the original three-call limit. It recovered case 4, leading whitespace handling. It cost more per attempt than Optimized but less per pass. Neither experiment is a shipping default. Validate more cases, unrestricted patch quality, other models and native approval workflows before broadening.

Use the [bounded repair setup](bounded-edits.md) with full test output. The harness takes fresh-chat system text from the Rust capture with and without --optimized and attaches the same two constrained tools. It does not run the entire daemon. The model sees the target fragment and fixed alternatives. No generated code is executed. Time includes HTTP, edits and grading. All attempts count. Regrade from efficiency with python -B optimized_trials.py. To reproduce, move the JSONL aside in a disposable checkout, start the same local server and pass the absolute workflow_request executable as an argument. Both system hashes must match.
