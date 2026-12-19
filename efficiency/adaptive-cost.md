# Cost per correct response: input screen

Bench #4. Agent 51c077120, Bench parent 4a9ad4a. Local Qwen3 8B Q4_K_M, 100 synthetic questions per policy. These are templated input counts only, not speed, accuracy or total generation cost.

| Policy | Mean input tokens | Maximum |
|---|---:|---:|
| Raw |716.17|1503|
| Native optimized prompt |4619.17|5406|
| Short instruction |731.17|1518|
| Native with targeted filter |4452.85|5406|
| User-only with targeted filter |549.85|1503|

The native prompt adds 3,903 tokens here. Filtering saves 166.32 on average, not enough to compensate by itself. The user-only candidate is a lower bound for bounded tasks, not a replacement for agent safeguards. It has the same input as raw in eight families. Only known failing-code queries and unambiguous numeric lookups are shortened. This is a hand-coded fixture selector, not a learned router.

Ten instances each of arithmetic, failing code, pass status, exact lookup, bounds repair, reference resolution, review, prior decisions, repeated edits and cross-repository manifest lookup. All evidence is in text, including simulated history. These are not actual filesystem edits or autonomous tool use. Exact output after whitespace trimming; no execution of generated code. Fixed 32 output tokens, temperature zero, no retries. Rotate policies so each occupies each position twice per family. Charge every attempt to total tokens and wall time divided by correct responses. No score if none correct. Check losses per family before adopting any policy.

Reproduce in efficiency/ with Python 3.11 and the Rust workflow_request example from cargo build --locked -p nekko-turn --example workflow_request. For input counts only, start llama-server with the above model on loopback port 19865, --device none -ngl 0 -np 1 -c 8192 --reasoning off --cache-ram 0. Run python -B adaptive_inputs.py PATH_TO_CAPTURE. For generation use a fresh output directory and port 19864, CUDA -ngl 99 instead of CPU flags, same remaining options. Run python -B adaptive_cost.py PATH_TO_CAPTURE. Run without an argument to regrade the saved file. Timing includes local filtering and HTTP, not startup, Rust prompt construction, or desktop overhead.
