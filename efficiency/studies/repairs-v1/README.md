# Repair selection: where did the evidence go?

**Retest field extraction; do not ship a default.** Local exploratory study for #4, not engine rankings. 8 synthetic expression repairs × 3 seeds × 4 delivery policies × 3 cohorts. 288 decisions, 335 inference calls. Each option is a fixed expression graded on three unseen inputs. These are not repository edits. Repetitions are not 24 independent tasks.

## Measurements

Mean server-reported prompt + completion tokens (including any repeated history), mean wall milliseconds from policy assembly through local HTTP and grading, and number passing out of 24. Failures included. Compare within each column only.

|Policy|Model requests evidence: tokens / ms / pass|Automatic: tokens / ms / pass|Automatic + explicit field: tokens / ms / pass|
|---|---:|---:|---:|
|Raw log|826.6 / 100.6 / 6|890.1 / 93.2 / 21|890.1 / 90.1 / 21|
|02 search only|294.4 / 83.7 / 6|194.7 / 58.0 / 9|202.8 / 44.4 / 24|
|06safe preview + full|1851.8 / 192.0 / 12|1261.5 / 122.7 / 15|1261.5 / 125.0 / 15|
|06safe + 02 preview + search|583.0 / 73.3 / 3|651.6 / 98.9 / 9|659.0 / 84.7 / 21|

- **Raw:** retain as control. Large sensitivity to instructions. Automatic cohorts repeat choices at the end and omit tool instructions; differences between columns do not isolate model agency.
- **Search:** model requested SEARCH 24/24. ±1 line around diagnostic markers excludes distant examples. Automatic delivery with the exact Required input/output field used 77.2% fewer tokens and 50.7% less wall time than its raw control. This exploratory variant knows the synthetic schema and was designed after seeing failures. Not an estimate for arbitrary logs.
- **Preview + full:** kept head, tail and diagnostics. Model asked for READ 23/24; repeated evidence was expensive. Automatic mode appends raw on visible errors. Not recommended here.
- **Preview + search:** model never requested SEARCH and always answered H. Reject apparent speedup. Automatic mode searches on visible errors. Adding the field even without markers recovered raw accuracy but cost 456 more tokens per decision than field-aware search alone. In that cohort adding search to preview saved 602.5 tokens versus 687.4 alone: 84.8 tokens less benefit than additive prediction. These are conditional policies, not interchangeable filters.

## Run manifest and replication

Windows x64, RTX 5090, driver 621.47, Nekko bundled llama-server build 12974 (72a780e6a), llm-qwen3-8b-q4_k_m.gguf SHA256 120307ba529eb2439d6c430d94104dabd578497bc7bfe7e322b5d9933b449bd4. Base d361334. One warm-up per cohort, serialized, one slot, 8192 context, thinking off, temperature 0.2, seeds 100–102, shuffled order 42. Excluded pilot exposed guessing; clarified fetch instructions before recording. No production traffic or user logs in fixtures. Timing is host-specific; no cache hit or energy claim.

From efficiency/ with Python 3.11, run server separately, redirect stdout to UTF-8:

    llama-server -m MODEL.gguf -ngl 99 -np 1 -c 8192 --host 127.0.0.1 --port 19864 --cache-ram 0 --reasoning off
    python repairs.py > requested.jsonl
    python repairs.py --auto > automatic.jsonl
    python repairs.py --schema > structured.jsonl
    python compare.py requested.jsonl
    python -m unittest

Use compare.py separately on each file. Published rows.jsonl, auto.jsonl and schema.jsonl respectively include case, stack, answer, model-requested fetch flag (not automatic delivery), prompt and completion counts, elapsed time and grade. Next: preregister unfamiliar log formats, shuffle candidate positions, test generated patches with independent repository tests and multiple models. No provider or production change.
