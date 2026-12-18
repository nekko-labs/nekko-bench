# Stack study: which shortcuts retain the answer?

[Paired tables](tables.md) · [Issue 4](https://github.com/nekko-labs/nekko-bench/issues/4). Exploratory synthetic study, not Agent release qualification. 772 live observations; 150 lookup, 20 observer and 84 routing rows are CPU measurements or replays. Do not pool. No app changes.

## Decisions by experiment ID

|IDs|Finding and next test|
|---|---|
|01,06,16|On deliberately noisy passing-test logs with a changed final ticket, filtering alone cut Q3 mean tokens 3504 to 71 and retained 8/8; Q4 improved 2/8 to 8/8. Not a general savings estimate. Check lost markers after preview and dedup in both orders. Hash raw before lossy processing to avoid conflating changed versions.|
|02,10|5,000 synthetic records; last 30 targeted. Warm FTS5 mean lookup 2.9 microseconds versus 278 linear with exact hits. Excludes index build. Handle proxy sends only match; stale references not tested.|
|03,07,12|Synthetic histories: deleting before extracting loses the ticket. Both raw baselines failed strict output grading. Retest with better prompts before choosing masking or rule loading.|
|04,09,18|Generated Python cost functions graded on four inputs with restricted arithmetic. Symbol span includes new constants: 8/8 both models, 520 fewer tokens. Delta alone Q3 5/8, Q4 8/8. Expression-only Q3 0/8, Q4 6/8. Two Q3 spot checks referenced variables instead of required literals. Not a repository patch test; retest with dependency changes and human review.|
|05,15,19|Batched tool selection, oracle-limited schemas, isolated message histories (not worker processes). Raw strict tool names 0/8 both. Short responses can truncate. Reject speed conclusions pending native loop validation.|
|08,16|Q4 centered-color test: crop 844 to 172 tokens, 4/4 each. Two unique image pairs repeated. No proof for peripheral defects; require real UI tasks.|
|11|Stable local prefix Q3 second cached tokens 5 to 905; total 1846 unchanged. Reused single slot; first call not guaranteed cold. Poor strict OK grades preclude adoption.|
|13,14|Local record filtering proxy only; projected fields Q4 1253 to 472 tokens and 8/8, Q3 5/8 both. No cloud or joule measurement.|
|17|Injected transient versus alternate-source records. Raw and intervention both 0/8 per model; inconclusive. Recheck with response traces.|
|20|In-memory counter aggregation added 2.12 ms per 100 passes over about 77 rows; totals reconciled. Not runtime profiler overhead.|
|21|No external framework versus native Agent run in this study. Requires matched adapters. SkyDive attribution unresolved.|
|22|Offline: choose best baseline per family on first four cases, ties Q3, score remaining four. 14/28 versus Q3 12/28; 267 vs 187 ms. Excludes model switching. Not production routing.|
|23|Historical only: [burst run](../../../runs/20261127T182234Z-burst-code-edit-nekko-dflash2-vs-llama-server-qwen38-27b/raw.jsonl), six non-warmups per label, mean decode 71.76 vs 12.99 tok/s. Different servers; cannot attribute to drafter alone. Retest matched weights with energy and grading.|
|24|No live cloud run. Needs scoped API access, cache counters and spend limit. Local cache is not a substitute.|

## Reproduce

Windows, RTX 5090, Python 3.11, base 6cae6d4, same runtime as [repairs](../repairs-v1/). Same llama-server command, one model at a time. q3 uses that Qwen3 8B file. q4 uses unsloth Qwen4-35B-A3B-UD-IQ2_XXS first shard and --mmproj mmproj-BF16.gguf. Temperature zero, shuffled schedule seed 109. From efficiency in a fresh copy move studies/stack JSONL aside first (exclusive creation). Run python campaign.py q3 then python policies.py q3; repeat with q4 then python screens.py. Stop server. Run python offline.py, python observer.py, python stack_report.py and python -m unittest. Use compare.py on each JSONL for relative bars and every metric. No secrets or user data required.

ms includes policy assembly, local HTTP and grading where applicable. tokens sums server totals over calls. Missing cached detail defaults to zero. Grade is exact response unless otherwise stated. No raw responses retained. One observation per case and configuration, small fixtures, no confidence bounds. IDs denote simplified treatments, not code paths in the shipping agent. Some switches commute by construction. Baselines are unoptimized within each workload, not equal across workloads. Recheck with real tasks before adoption.
