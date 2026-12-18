# Nekko optimization decision record

[50 measured configurations](tables.md) · [Earlier paired effects](../stack/tables.md) · [Retrieval comparisons](../../hybrid.md) · [Tracker](https://github.com/nekko-labs/nekko-bench/issues/4)

**Integrate a reversible local context policy first, not a universal compression pipeline.** Use the current Rust loop and authorization boundaries. Keep the full authorized evidence locally. Select explicit names before search, add direct dependencies, and let stronger models expand. Test in shadow mode first. No production defaults changed. These are constrained probes, not general coding scores.

## Proposed architecture and choices

1. At the tool boundary, validate scope and pin the file revision. Store evidence only inside the permitted chat/workspace. Use opaque handles scoped to that revision; expire on edits, permission change or session deletion. Do not cache secrets. Keep original evidence accessible to human verification.
2. When an unambiguous symbol is known, use an AST span with referenced local definitions. Prefer a language server for imports and overloads; fall back to narrow ranges then full authorized source on uncertainty. Otherwise prefer lexical lookup for identifiers and local Nomic cosine for intent. Do not inject on low confidence; compare against no retrieval. A 15-document study cannot set a production confidence threshold.
3. Start with required evidence for Qwen3-like profiles and bounded optional reads for Qwen4-like profiles. This is a per-model hypothesis, not a capability inferred from size. Preserve pinned providers and offline mode. Batch independent reads from one snapshot; never batch dependent edits. Validate patches on the latest revision. Extract commitments before evicting old observations. Keep safety rules and mandatory evidence intact.
4. Record provider counters, wall time, retries, acceptance and correctness by technique and stack, including workers. Keep user content out of telemetry. Do not rewrite history owned by a subscription harness. Revert to the existing path on scope, lookup or grading failures. Separate engine decoding knobs from context and routing policies.
5. Gate adoption by task class: repeat on unseen repositories with independently graded patches, tail latency and successful-task cost. Report paired regressions, not just net accuracy. Require no safety regressions, no unresolved lost passes, and lower resource use at matched quality. Test flags alone, both orders where meaningful, and leave-one-out from the proposed stack. Never add percentage savings.

## Impact ledger

Rows 01–24 follow the Agent ledger. Unless marked otherwise numbers compare means on the same local fixture. Pilot means worth an opt-in trial, not proven production savings. Earlier results are in the [stack report](../stack/README.md), [native study](../../native.md), [autonomy study](../../autonomy.md) and [repair study](../repairs-v1/README.md).

|ID|Option and evidence|Recommendation|
|---|---|---|
|01|Pass-line filter: Q3 3504 to 71 tokens on noisy logs, 8/8 retained. No gain in the earlier offline shell sample.|Pilot per command, not globally.|
|02|Result handles: public offline fixtures 14887 raw characters vs 4359 search-only with six calls or 10220 combined with two.|Use selective retrieval; test stale references.|
|03|Mask before saving: 0/12 on both models. Q4 save before mask 11/12.|Never mask unresolved evidence.|
|04|Q4 explicit name + optional reads 44/48 at 702 tokens. Q3 exact alone 24/48 vs 20 with choice; earlier required read 27/48.|Pilot exact-first and dependency expansion.|
|05|Batch tool names: 12/12 both, Q3 233 to 122 tokens, Q4 255 to 133. Two calls to one.|Pilot independent reads.|
|06|Preview + full reread 17962 vs raw 14887 characters on public fixtures.|Preserve diagnostics; avoid blanket caps.|
|07|Earlier shortened optional block cut input, but low baseline grades. No instruction-compliance proof.|Lazy references only.|
|08|Centered crops 844 to 172 tokens, 4/4 both, only two unique image pairs.|Require overview and peripheral defect tests.|
|09|Delta only Q3 5/8 vs full 8/8, Q4 8/8.|Only with verified base + dependencies.|
|10|FTS5 2/15 vs Nomic 7/15 on new descriptions. Q4 dense + choice 38/48 at 1765 vs FTS + choice 37 at 2990. Q3 13 vs 17. Earlier 10 intents: universal fusion 4 vs dense 7.|Exact first; semantic fallback trial for Q4. Hosted Moss not measured.|
|11|Q3 stable prefix raised second cached count 5 to 905 without reducing total 1846.|Keep prefix stable; measure billing separately.|
|12|Q4 checkpoint 522 to 43 tokens and 10 to 11/12; Q3 6 to 3/12.|Preserve structured decisions, retest on long tasks.|
|13|Local projection proxy Q4 1253 to 83 tokens at 8/8; Q3 5/8 to 0/8. No live cloud comparison.|Do not infer cloud savings.|
|14|Project connector fields Q4 1253 to 472 at 8/8; Q3 1241 to 462 at 5/8.|Pilot deterministic field selection.|
|15|Lazy schemas alone 12/12 each. With batching Q3 9/12 and Q4 8/12 despite fewer tokens.|Do not combine blindly.|
|16|Earlier Q3 exact log references vs raw: see paired logs table. Only 657 repeated characters in original offline sample.|Hash before filtering; invalidate by version.|
|17|Switch source on retry Q4 4 to 9/12; Q3 both 0/12. Synthetic faults deliberately favor alternate sources on half.|Retry by failure type, cap and log.|
|18|Earlier expression-only Q3 0/8 vs 8/8 full; Q4 6/8. Here Q4 dependency prefill 12/12 at 63 tokens vs 190 self-read and 379 whole; Q3 3/12 all.|Validate patch contracts and tests, not a universal patch default.|
|19|Isolated histories simulated, not parallel workers. With batching one request leaves no worker history to remove.|No adoption claim. Measure real worker overhead.|
|20|Counters added 2.12 ms over 100 passes of about 77 rows in memory.|Instrument first; profile production overhead.|
|21|No matched third-party framework run. Native Rust loop verified with controlled adapter.|Keep native loop. SkyDive deferred pending accessible plugin.|
|22|Historical held-out route 14/28 vs pinned 12/28, 267 vs 187 ms excluding switching.|Do not switch on score alone.|
|23|N-gram copy Q3 226 to 1242 tok/s; Q4 189 to 559. Generation slowed on both. Six copy passes each. Neural DFlash comparison remains confounded.|Pilot copy-heavy work only; require matched neural weights and energy.|
|24|No cloud key, measured invoice, quota mapping or pricing control.|No estimate. Require scoped credentials and approved budget.|

## Protocol and limitations

Base 680f287, Windows RTX 5090, [model/runtime settings](../stack/README.md) and [pinned Rust bridge](../../native.md). 984 live decisions: 576 fresh retrieval, 360 control and 48 decoding. Public data only. Fresh descriptions were written before scoring for the same five known functions, not new repositories. The model still sees a named call. The exact arm is an information advantage, not semantic search. Wall time excludes precomputed lookup. Some controls constrain valid outputs, unlike earlier open-text tasks. Timings are single-machine observations; do not compare across sessions as controlled effects.

From efficiency in a disposable checkout move the decision JSONL outputs aside, or use the committed fresh.jsonl for replay. Run python -B fresh.py with the [Nomic server](../../hybrid.md), then stop it. For each model q3 and q4, run fresh_loop.py BRIDGE MODEL, decision_tests.py MODEL and decode_trial.py MODEL with python -B on direct settings. Restart same model with --spec-type ngram-simple and run decode_trial.py MODEL-ngram. Run python -B decision_report.py and python -B -m unittest. Output creation is exclusive. Do not disable assertions.

Only fresh retrieval uses the native bridge. Controls use loopback inference. The edit probe selects a literal replacement for an in-memory function with up to two reads; it is not unrestricted repository editing. Both coefficients are needed. Partial context can trigger redundant reads. Tool probes select names, not actions. Checkpoint saves the first line by construction. Retry success is checked after each attempt; the alternate is available on attempt two only for odd cases, the original on later attempts for even cases. Decoding alternates exact copying and generating 20 assignments; exact-text grades include formatting. No hosted costs, production reliability, independent readability ratings or power measurements are inferred.
