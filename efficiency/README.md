# Token Efficiency lab

[Technique IDs and controls](https://github.com/nekko-labs/nekko-agent/blob/main/bench/efficiency.md). Separate from engine recommendations and the results feed. Python 3.11+, from this directory:

    python -m unittest
    python replay.py > sample.jsonl
    python compare.py sample.jsonl

Synthetic smoke test, not model performance. Optionally pass replay.py a local Agent session JSON with Bash/PowerShell results instead. Never upload private sessions or their rows. This offline experiment measures characters and unique diagnostic-looking lines missing per result (heuristic, not correctness). 01 filters conventional passing/progress lines, 06 keeps head/tail under 2,000 characters. Neither affects the app.

## Add an experiment

Open a Token Efficiency issue. Predeclare hypothesis, comparator, primary metric, failure threshold and review rubric. Add a runner emitting JSONL, one row per task/seed/repetition and ordered stack:

    {"cohort":"demo-v1","case":"edit-01.seed1.rep1","stack":[],"metrics":{"passed":1,"seconds":8,"retries":0}}

Repeat with ["A"], ["B"], ["A","B"] and ["B","A"]. For longer ladders include all prefixes and singles. None means all experimental switches off, not disabling safety or built-in infrastructure. Use identical cases and metrics, including failures. Missing data is not zero. Separate cohorts for changes to fixed variables. Randomize execution order across repetitions, reset state, split cold/warm cache, pin workload revision, hardware, driver, engine, model, quantization, decoding, tools and budget unless under test. Record these and per-arm routing choices in a manifest.

Mean over paired cases; bars scale to largest mean per metric. Delta vs none is total; vs prefix is incremental. Interaction subtracts the last technique's standalone delta from its incremental delta. Positive means more, not necessarily better. Never add savings percentages. Inspect task-level variation and repeat across workload classes before deciding.

Track binary passed (independent task tests), reliable (no infrastructure failures), retries, wall seconds, first token ms, generated tokens per decode second, prefill rate, input/output/cache reads/writes separately, joules, peak VRAM MB, cost with price date, model selection accuracy vs predeclared eligible oracle, and blind readability 1–5 (1 unclear, 3 usable, 5 easy to review). Count all workers. Use separate reports for metrics unavailable on failures and disclose exclusions; keep failures in completion rates.

Submit a PR under efficiency/studies/<id>/ with public fixture, runner command, reviewed non-sensitive rows, manifest, generated comparison and decision (reject, retest or propose adoption). No prompts from users, secrets, machine identifiers or raw logs. Keep exploratory results separate from validated engine runs. Require repeatable wins with no safety regression and acceptable quality and reliability under the combined stack before proposing a default.

06safe restores diagnostic-like lines outside the preview (or returns raw if shorter). It may exceed the nominal cap; neighboring context can still be lost. Test retrieval and actual repairs before adoption.

## Follow-up cost (02 × 06safe)

    python retrieval.py > evidence.jsonl
    python compare.py evidence.jsonl

Run from this directory using Python 3.11 and UTF-8 output. Optional local session path as for replay.py. Character counts include handle, literal mock request and response. Calls count only follow-ups. No provider framing, model reasoning, tools latency or tokenization. For each result seek all diagnostic lines with one line of context on each side; merge overlapping or adjacent ranges. Scoring checks for each contiguous block in preview or response, not unique positions. Matching uses the same regex as retrieval; zero missed blocks does not establish real task success.

Six deterministic public fixtures (totals, not per-case means):

|Policy|Characters|Extra calls|Missing blocks|
|---|---:|---:|---:|
|Raw|14887|0|0|
|02: handle and always search|4359|6|0|
|06safe: preview then full reread|17962|2|0|
|06safe + 02: preview then search|10220|2|0|

Both preview arms reread only changed results with visible diagnostic markers. This models a policy, not observed agent behavior. Full rereads can exceed raw; search alone minimizes text here but adds four calls versus the combined policy. These are alternative delivery strategies, not commutative filters. Retest with independently graded tasks, latency and actual provider counters before adoption.

[Live repair selection: three paired cohorts](studies/repairs-v1/README.md)

[Stack study: measurements and outstanding validation by ID](studies/stack/README.md)
