# Short instructions and narrow filtering: 1,000 local completions

On a Windows RTX 5090, the short instruction plus two targeted filters had the lowest elapsed time and token cost per exact answer. It missed the same one question as the short instruction alone: case 99 returned 166 instead of v166. It did **not** minimize tokens per attempt. Do not replace the full agent prompt: this measures bounded text requests without tools, real chat history or workspace rules.

## Follow-up: same 100 questions per policy

| Policy | Exact | Mean tokens | Mean ms | Tokens per exact | ms per exact |
|---|---:|---:|---:|---:|---:|
|Raw|79|723.35|103.89|915.63|131.50|
|Native prompt|13|4636.84|474.00|35668.00|3646.14|
|Short|99|734.95|92.18|742.37|93.12|
|User-only filtered (adaptive)|79|557.03|94.28|705.10|119.34|
|Short + filtered (combined)|99|568.63|80.12|574.37|80.93|

Per exact = all attempt costs divided by exact successes, not measured retries. Combined used 21% fewer tokens per request than Raw and cut mean elapsed time by 23%. Strict formatting failures count as errors; not a measure of general coding ability.

| Family | Raw exact | Native exact | Combined exact | Short tokens/ms | Combined tokens/ms |
|---|---:|---:|---:|---:|---:|
|Arithmetic|3|0|10|42/45|42/41|
|Failed code|10|0|10|732/98|49/49|
|Pass status|10|3|10|735/85|735/81|
|Lookup|10|0|10|1031/116|51/44|
|Bounds repair|0|0|10|69/35|69/39|
|Dependency|10|0|10|1040/111|1040/122|
|Review|10|10|10|1516/150|1516/149|
|Decision|10|0|10|469/71|469/74|
|Repeated edit|7|0|10|572/82|572/72|
|Cross-repo|9|0|9|1144/128|1144/131|

Each family has ten cases. Short scores matched combined, user-only filtered matched Raw. Only failed-code and lookup prompts changed when filtered. Timing differences elsewhere illustrate noise.

## Initial screen and decision

[Initial rows](adaptive-cost.jsonl): exact / tokens per exact / ms per exact: Raw 79 / 915.63 / 147.66; native 13 / 35668 / 4101.74; short 99 / 742.37 / 100.45; native filtered 13 / 34387.77 / 4040.87; user-only filtered 79 / 705.10 / 129.15. Filtering alone did not fix output adherence. The [follow-up](adaptive-follow.jsonl) replaced native filtered with combined; same prompts, not a held-out evaluation. Compare within runs, not across them. Next test held-out paraphrases, ambiguous evidence and real tool-enabled tasks with permissions and mandatory instructions intact. No production change.

Run the generation command below with --follow for the second run. Move the respective saved JSONL aside in a disposable checkout first. For offline regrading run python -B adaptive_cost.py and python -B adaptive_cost.py --follow. Both use the pinned native system digest.

## Input-only screen

Bench #4. Agent 51c077120, Bench parent 4a9ad4a. Local Qwen3 8B Q4_K_M, 100 synthetic questions per policy. These are templated input counts only, not speed, accuracy or total generation cost.

| Policy | Mean input tokens | Maximum |
|---|---:|---:|
| Raw |716.17|1503|
| Native optimized prompt |4619.17|5406|
| Short instruction |731.17|1518|
| Native with targeted filter |4452.85|5406|
| User-only with targeted filter |549.85|1503|

The native prompt adds 3,903 tokens here. Filtering saves 166.32 on average, not enough to compensate by itself. The user-only candidate is a reference point for bounded tasks, not a replacement for agent safeguards. It has the same input as raw in eight families. Only known failing-code queries and unambiguous numeric lookups are shortened. This is a hand-coded fixture selector, not a learned router.

Ten instances each of arithmetic, failing code, pass status, exact lookup, bounds repair, reference resolution, review, prior decisions, repeated edits and cross-repository manifest lookup. All evidence is in text, including simulated history. These are not actual filesystem edits or autonomous tool use. Exact output after whitespace trimming; no execution of generated code. Fixed 32 output tokens, temperature zero, no retries. Rotate policies so each occupies each position twice per family. Charge every attempt to total tokens and wall time divided by correct responses. No score if none correct. Check losses per family before adopting any policy.

Reproduce in efficiency/ with Python 3.11 and the Rust workflow_request example from cargo build --locked -p nekko-turn --example workflow_request. For input counts only, start llama-server with the above model on loopback port 19865, --device none -ngl 0 -np 1 -c 8192 --reasoning off --cache-ram 0. Run python -B adaptive_inputs.py PATH_TO_CAPTURE. For generation use a fresh output directory and port 19864, CUDA -ngl 99 instead of CPU flags, same remaining options. Run python -B adaptive_cost.py PATH_TO_CAPTURE. Run without an argument to regrade the saved file. Timing includes local filtering and HTTP, not startup, Rust prompt construction, or desktop overhead.
