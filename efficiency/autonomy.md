# Optional reads: model-specific optimization candidates

Bench 524f3f3, [native bridge and pinned Agent](native.md), same Windows RTX 5090 and two runtimes. 600 predictions. **Do not enable globally.** On Q4 preloading the top result before allowing a read cut tokens 70% and elapsed time 42% vs choice alone, gaining five correct. Index alone was cheaper but lost four correct in aggregate vs combined. Q3 never requested a read without preloaded evidence on standard cases. Required dependencies led Q3. Combining choice and index was worse than index alone on Q3. Reads on supplied controls can still change predictions, so they are not necessarily waste.

## Method

One native run per prediction. 48 standard questions from native.py plus 12 repeats seeded with the relevant source as controls, not additional independent cases. Same grammar-constrained answer set throughout. Choice permits a direct answer or one FILE, SYMBOL or DEPS action; Bench translates that action into the pinned bridge's READ, supplies the chosen scope, then requires an answer. Forced means DEPS. Index injects a local warm SQLite FTS5 BM25 top-1 function with direct dependencies, without a model request. It skips supplied controls. No arbitrary tool names, paths, repeated reads or real edits. Each policy changes prompt content; the choice instruction itself can affect scores. Counts of wrong direct answers do not prove that reading would fix them.

Correct and read counts are out of 48 standard or 12 supplied. Gain/loss relative to paired none. Tokens and ms are per prediction, including follow-up and retrieval but excluding index construction and server start. Read columns exclude automatic injection.

|Model|Set|Policy|Correct|File|Symbol|Deps|Wrong without tool|Gain|Loss|Tokens|ms|
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|q3|standard|none|22|0|0|0|26|0|0|32.3|84.7|
|q3|standard|forced|27|0|0|48|0|7|2|254.5|165.8|
|q3|standard|choice|17|0|0|0|31|1|6|61.3|69.9|
|q3|standard|index|24|0|0|0|24|3|1|218.8|98.4|
|q3|standard|index+choice|21|3|0|0|27|2|3|448.7|124.5|
|q3|supplied|none|6|0|0|0|6|0|0|141.6|99.7|
|q3|supplied|forced|8|0|0|12|0|2|0|473.2|238.9|
|q3|supplied|choice|5|2|0|0|7|0|1|706.8|158.3|
|q3|supplied|index|6|0|0|0|6|0|0|141.6|100.2|
|q3|supplied|index+choice|5|2|0|0|7|0|1|706.8|157.7|
|q4|standard|none|24|0|0|0|24|0|0|43.3|233.2|
|q4|standard|forced|35|0|0|48|0|13|2|284.3|501.2|
|q4|standard|choice|39|45|0|0|2|17|2|3269.4|889.2|
|q4|standard|index|40|0|0|0|8|17|1|241.9|262.1|
|q4|standard|index+choice|44|7|20|2|1|20|0|973.0|514.4|
|q4|supplied|none|8|0|0|0|4|0|0|159.6|264.5|
|q4|supplied|forced|10|0|0|12|0|3|1|516.2|529.9|
|q4|supplied|choice|11|1|5|1|0|3|0|621.3|445.7|
|q4|supplied|index|8|0|0|0|4|0|0|159.6|263.4|
|q4|supplied|index+choice|11|1|5|1|0|3|0|621.3|451.4|

## Retrieval comparison and Moss

[usemoss/moss](https://github.com/usemoss/moss) supports hybrid search and co-located inference. [SDK retrieval](https://github.com/usemoss/moss/blob/main/docs/retrieval.md) can be evaluated independently. **Moss was not run**: its documented setup requires a project ID/key. Check SDK and binary license terms before product use. Do not send private files.

15 public function documents. Exact name match: 48/48 named queries; FTS5: 45/48 (three is_url misses). FTS5 found only 2/10 on the separate hand-authored intent queries. This tiny retrieval-only set has a single expected ID per query, not graded semantic relevance. Use exact matches first when explicit, then compare hybrid vs lexical fallback. Warm index time excludes build; samples in fts.jsonl, exact.jsonl, intent.jsonl.

## Repeat from efficiency/

Use native.md bridge instructions and one model at a time. Run python -B autonomy.py BRIDGE_PATH q3 and repeat for q4; save stdout separately in UTF-8. Do not use -O. Seed 58 for schedule, temperature zero. Run python auto_report.py and python -m unittest on published rows; compare.py accepts each model separately.

Run python retrieval_eval.py export [--intent] for documents and queries, local or exact instead of export for baseline result rows. For an approved Moss project create a fresh disposable index using the public documents, load, query each text with top_k=1, map the returned document to its fixture ID. Save one JSON line per query with integer id, hit (document name or null), ns (integer wall nanoseconds including SDK overhead). Run python retrieval_eval.py PATH [--intent] for top-1 counts, median and p95. Record version, settings, cold load and build separately. Compare retrieval alone first, then hold model and prompt constant to measure downstream effects. Moss Inference is a separate deployment comparison.
