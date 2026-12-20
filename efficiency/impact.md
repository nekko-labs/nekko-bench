# Optimization scorecard

[Charts and tables](impact-results.md) · [96 local requests](impact.jsonl) · [Runner](impact.py) · [Agent source ledger](https://github.com/nekko-labs/nekko-agent/blob/main/bench/efficiency.md) · [24 approaches and adoption decisions](studies/decision/README.md)

## What changed

**Local, live.** Replacing full instructions with the native optimized wording cut mean input from 4,265 to 2,564 tokens and mean elapsed time from 708 to 503 ms. Output length was unchanged. Mean prompt processing fell from 485 to 292 ms. Decode throughput rose from 134 to 142 tokens/s in this run, but it was short and not isolated enough to attribute small differences to the policy. Raw was fastest, with fewer correctly structured answers. Do not interpret the desktop release's 34% repair savings as universal or as a hosted bill reduction.

**Output quality.** Full and Optimized each scored 14/24 exact and 22/24 after removing trailing spaces on each line. Raw scored 8 and 18 respectively. Every summary failed the strict check despite including the requested values. Markdown hard breaks matter to literal parsers, but not necessarily readers. The line-trimmed grade was added after inspecting these failures. Labels, line count and value presence are diagnostics, not human readability, factual entailment or a guarantee that values are assigned correctly. No response hit the length cap. Report clarity and human preference separately via blinded review.

**Reliability, replayed.** [64 repairs](optimized-trials.md) compare full, optimized, references and one feedback retry. Two extra optimized calls followed rejected operations, not failed tests. In the retry arm, six feedback retries recovered two passes (one distinct bug repeated twice), at the cost of more denied calls. Count every call, not just successful edits. Finished with edit means the last action was accepted, not that tests passed. These are bounded operations, not desktop approval tests.

**Selection, replayed.** The fixed Q3 and Q4 controls use [saved paired measurements](studies/decision/tables.md), one required named symbol per case. An illustrative rule routes only check_reply dispatch to Q4, using the supplied symbol, not the answer. It improved on Q3 by five passes but lost twelve versus Q4. This is a retrospective comparison of logged outcomes, not a live router or independent validation. No loading, routing, switching or concurrent service costs included.

## Technique map

|Approach|Status and evidence|What to compare next|
|---|---|---|
|Raw Engine and native instruction sizing|[Native](optimized-trials.md); [direct controls](workflows.md)|Per-model overrides, project instructions and longer chats|
|Structured filtering and history caps|[Experimental](adaptive-cost.md); focused below|Missing evidence and cost of recovery|
|Exact, lexical, dependency and dense retrieval|[Retrieval](hybrid.md) and [source behavior](native.md)|Index freshness, cross-file edits and lookup time|
|Context fitting, memory checkpoints and masking|[Stack trials](studies/stack/tables.md)|Retained decisions after many turns|
|Tool batching, schemas and optional reads|[Combined effects](studies/decision/tables.md)|Wrong calls, read amplification and wall time|
|Repair verification, retries and permissions|[Controlled edits](bounded-edits.md) and [feedback](optimized-trials.md)|Real repository test outcomes and recovery rate|
|Model choice and routing|Offline comparison above|Held-out requests, model startup and fallback costs|
|Local inference, drafting and caches|[Decode study](studies/decision/tables.md), [engine results](../results/index.json)|Warm/cold, generation vs copy, GPU energy|
|Subscription and API delivery|ChatGPT receives native instructions; no live billing study|Provider-reported input, cached and output units, rate limits, failures and price per pass|
|Alternate agent frameworks and delegation|Not matched here|Same model, permissions, task budget, worker costs and independent tests|

This is a living index, not a claim that every experiment ships. Separate measured effects from proposals. Do not sum improvements from different studies.

## Reproduce and contribute

From efficiency/ use Python 3.11+. Run **python -B impact.py** for the offline Markdown report and **python -B -m unittest discover** to check pairing, grades and recorded results. The runner reads the checked-in repair and retrieval traces, not a paid provider. No private chats or credentials are required.

Live setup: Bench parent 07f644c, Agent 7366600e7 workflow_request capture, Windows RTX 5090, Qwen3 8B Q4_K_M, same llama-server setup as [native trials](optimized-trials.md). Before launch the GPU had about 30% background utilization. Run **python -B impact.py --capture PATH_TO_CAPTURE --rows fresh.jsonl** after starting the local server. Use a new output filename. One warmup, 24 synthetic cases (eight incident, eight corrected summary, eight copy), temperature zero, cache reuse off, 128 output tokens maximum. Four policies rotate through every position twice per family. Raw has no system text, full adds the previous Large wording, optimized replaces it, focused additionally strips recognizable passing lines only from structured incident evidence. Focused is an experiment, not a default. No tools here. Capture hashes pin the system text. Mean times include local request assembly, HTTP and parsing, not Rust capture, UI or model startup. p95 uses nearest rank. Decode rate is total predicted tokens divided by total server decode seconds. Costs per exact answer include all attempts. No pass means unavailable, not zero.

1. Add a named policy to ARMS, prompts and request in a fork. Keep an unchanged baseline, add one technique, then combine it. Add the reverse ablation to test interactions. Use task counts that balance the new order and update test_impact.py. Pin any new capture hashes separately, never rewrite the controls.
2. Use public fixtures, fixed seeds, the same limits and permissions, and separate held-out cases. Provide an independent grader, at least one failure test, and report failed requests. Transport errors abort this runner; incomplete files must not be published as complete results.
3. Submit a PR with a new JSONL and rendered report, model and runtime versions, hardware, a reproduction command, limits, confidence across repeats, and any regressions. Never publish raw user data. For hosted comparisons use a separately authorized budget; record actual usage and costs, never extrapolate from local token counts.
