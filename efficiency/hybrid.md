# Local retrieval vs the recommended context policies

**Keep exact lookup. Retest dense search on unfamiliar queries before combining ranks.** No hosted service was used. This is an alternative to the retrieval part of [Moss](https://github.com/usemoss/moss), not a Moss run or a replacement for its inference service.

## First result accuracy

|Method|Named /48|Plain language /10|Median intent lookup ms|
|---|---:|---:|---:|
|Previously tested SQLite FTS5|45|2|0.164|
|Agent lexical including exact shortcut|48|4|0.164|
|Nomic cosine only|42|7|12.082|
|Agent exact then reciprocal rank fusion|48|4|13.019|

15 public functions with their direct local definitions. 48 queries share five function names, so exact matches are expected. Intent set uses ten existing hand-written queries with a single preferred ID. Embedding took 11.774 ms median; document encoding plus index build took 1.99 seconds. Single local run, not service latency. FTS runs in process, cosine in Python, Agent via debug JSONL subprocess. Hybrid returns exact matches without encoding; the harness still computes a separate dense control. Fusion can boost irrelevant shared words.

## Qwen3 via the native agent loop

48 behavior predictions per row. Same policy as [autonomy](autonomy.md), including constrained answers. Only retrieval sees the plain-language variant; the model always sees the actual function call. Intent rows reuse five of the ten queries. Replay uses the saved first result; elapsed ms excludes lookup. Other GPU work was active, so times are descriptive only.

|Context|Query|Correct|Mean tokens|Mean ms|
|---|---|---:|---:|---:|
|Forced dependencies (prior Q3 leader)|Named|27|254|465|
|FTS5|Named|24|219|273|
|Dense|Named|24|118|242|
|Hybrid|Named|24|142|250|
|FTS5|Intent|10|676|422|
|Dense|Intent|19|188|249|
|Hybrid|Intent|14|264|265|

Better first-hit retrieval did not beat required reads on this model. Do not change defaults.

## Qwen4: paired comparison with the previous leader

Bench f11e3c6, Windows RTX 5090, [native loop and runtime](native.md), 480 decisions. Each row uses 48 questions. Named queries include the function name; intent retrieval uses five repeated descriptions, while the model sees the actual function call in both modes. Choice allows one follow-up read. Gains and losses count individual answers relative to FTS5 plus choice within each mode. Mean tokens include follow-ups. Mean wall milliseconds exclude retrieval because the runner replays saved hits.

|Mode|Policy|Correct|Reads|Gains|Losses|Tokens|ms|
|---|---|---:|---:|---:|---:|---:|---:|
|named|fts|40|0|1|5|241.9|250.1|
|named|dense|37|0|1|8|134.3|230.8|
|named|hybrid|41|0|1|4|159.8|241.4|
|named|fts_choice|44|29|0|0|973.0|476.8|
|named|hybrid_choice|44|30|0|0|702.3|450.8|
|intent|fts|16|0|2|23|730.1|325.8|
|intent|dense|37|0|6|6|209.0|235.1|
|intent|hybrid|27|0|4|14|290.3|240.2|
|intent|fts_choice|37|44|0|0|4293.9|934.2|
|intent|hybrid_choice|33|41|2|6|2578.7|709.8|

For named calls hybrid plus choice produced identical pass/fail outcomes with 27.8% fewer tokens. This path uses exact lookup, not embedding fusion. For intent queries it gained two and lost six answers. Dense alone tied FTS5 plus choice on total correct with six gains and six losses, using 95.1% fewer tokens. Do not enable universal fusion. Retest exact-first routing and dense search with optional reads on unseen descriptions. Regenerate the table with python hybrid_report.py.

## Reproduce

Bench 5c06e7c, Agent ranker 7f76605a098b2ed494fccfbc806f61103fc268b4 (PR 5302). Windows RTX 5090. Same llama-server build and Q3/runtime bridge as [native](native.md). Free [Apache-2.0 Nomic weights](https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF/tree/0188c9bf409793f810680a5a431e7b899c46104c), Q4_K_M, sha256 d4e388894e09cf3816e8b0896d81d265b55e7a9fff9ab03fe8bf4ef5e11295ac. No new Python packages or model downloads by the runner. Build cargo build -p nekko-context --example retrieve in Agent. Run commands below from efficiency in a disposable checkout, using UTF-8 redirection. Stop the embedding server after generating hybrid.jsonl; start the local generation server for the loop. Keep Python assertions enabled.

    llama-server -m MODEL.gguf --embedding --pooling mean -ngl 0 -t 4 -np 1 -c 2048 -b 2048 -ub 2048 --host 127.0.0.1 --port 19865
    python hybrid.py RETRIEVE_EXE > hybrid.jsonl
    python hybrid_loop.py BRIDGE_EXE q3 > hybrid-q3.jsonl
    python -m unittest

Use q4 instead for the Q4 schedule, saving to hybrid-q4.jsonl. Group by method and mode, not only stack. Test on larger workspaces and independent queries before rollout.
