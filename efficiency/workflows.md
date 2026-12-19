# Native workflow request controls

Windows RTX 5090, local Qwen3 8B Q4_K_M. Bench 9623695, Agent da8dccf75 before edits and [5986ade57](https://github.com/nekko-labs/nekko-agent/pull/5339) for capture. Twelve synthetic failing-test logs, one failing line among 159 passes, strict code only after trimming. Control was collected before Agent edits directly against llama-server, not against a previous desktop release. Rotate the order of three native request policies after one warm-up. Fixed zero temperature, 32 output tokens, no thinking or cache reuse in replay. Mean HTTP time includes response parsing, not native request construction, startup or desktop latency.

| Policy | Exact | Tokens | ms |
|---|---:|---:|---:|
| Direct before edits | 12/12 | 1197 | 139.4 |
| baseline-v1 | 12/12 | 1197 | 128.2 |
| recommended | 0/12 | 5065.6 | 479.4 |
| failures-v1 | 12/12 | 35 | 50.6 |

Baseline and direct matched hashes, answers and token counts. Do not interpret timing noise between identical payloads as an improvement. Seven recommended answers contained the expected code; none followed the strict format. The general system prompt was costly here. The specialized filter saved 97% of tokens and about 61% of time versus the paired baseline. It cannot answer questions about passing tests. No general advantage over another harness follows. This is not an end-to-end or multi-tool score. Only compare tool-capable harnesses with equal tools and permissions.

## Reproduction

Use a disposable checkout without the two output JSONL files. Start the bundled Windows CUDA llama-server on 127.0.0.1:19864 with llm-qwen3-8b-q4_k_m.gguf, -ngl 99 -np 1 -c 8192 --cache-ram 0 --reasoning off. From efficiency run python -B workflow_control.py before any changes. Build cargo build --locked -p nekko-turn --example workflow_request in Agent. Run python -B workflow_pairs.py PATH_TO_WORKFLOW_REQUEST then python -B -m unittest discover. With no argument workflow_pairs.py summarizes the saved results. Never overwrite an existing control; record a new revision for changed settings.

The capture example uses the actual Rust workflow selector, turn prompt and loop with a fresh chat, no tools or workspace; it stops at the first model request. Python replays the messages against the same server under fixed decoding settings. No installed plugin, provider transport, sideband requests or retry path is timed. Keep experimental data separate from engine recommendations.

## Same tool, same permissions

Run python -B matched_tools.py to summarize, or supply the same capture executable in a clean output directory for a live run. Same model as above, 96 output tokens per call, one read_log tool, no other permissions, one read and at most two model calls. Each case changes the returned error code; twelve cases per policy in rotating order. Time includes both HTTP calls and fixture handling, not native prompt construction. Measured on Agent 5986ade57. Direct baseline remains tool-free, so the bare control here is a separate minimal tool loop.

|System policy|Completed read|Contains code|Exact only|Total tokens (mean)|ms (mean)|
|---|---:|---:|---:|---:|---:|
|Bare|12/12|12/12|2/12|370|182.8|
|Recommended|12/12|12/12|0/12|8105.2|913.0|
|Compact v1|12/12|12/12|0/12|8105.2|919.5|

The Python driver adds the same synthetic schema after native fresh-chat system prompt capture, not a full desktop tool catalog. Compact and Recommended intentionally have identical inputs with no history to trim. All replies contained the right code; overhead and formatting favored the bare control. Not evidence for long conversations, external harnesses or edits.
