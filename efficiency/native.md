# 04: Scoped reads through run_agent

Bench 4eea2a5; Agent 1a67cc5c6e47241335a59ef552d275a6455ffaf0. Exploratory, not production performance. Qwen4 with direct dependencies gained four answers and lost one against full context. Qwen3 gained six and lost five. Retest with independently chosen tools and real edits before adoption.

The Rust run_agent executes two live calls and a read per trial. Bench supplies ModelClient and ToolRunner: grammar forces READ and the adapter maps it to read_file on one allowlisted fixture. It checks the returned text, serializes the history as a single prompt and constrains the prediction to True/False/None. This tests the actual loop, not shipping provider serialization, autonomous tool choice, or the production filesystem tool. Trusted promptsets functions grade output. Costs include both server token counts, local HTTP, selection and bridge round trips, excluding warmup and server load. Gained/lost compare paired answers to file. Five functions in one file, no independent replications. Only check_reply and rename_correct have extra local definitions selected. Neither strategy resolves imports. No user data.

From efficiency/ with Python 3.11 and Rust 2024, build with python build_bridge.py AGENT_CHECKOUT NEW_EMPTY_DIRECTORY (offline Cargo dependency cache required). Use [stack study runtime](studies/stack/README.md), one model at a time, Windows RTX 5090. Run python -B native.py PATH_TO_DEBUG_BRIDGE q3 then q4 with the corresponding server. Redirect each to a separate fresh UTF-8 JSONL file. Run without Python optimization: protocol checks are assertions. Published native-q3.jsonl and native-q4.jsonl feed native_report.py and unittest. Cases shuffled with seed 51; temperature zero. Means per case.

## q3

|Function|Scope|Correct|Gained|Lost|Tokens|ms|
|---|---|---:|---:|---:|---:|---:|
|all|file|30/48|0|0|3212.6|361.0|
|all|symbol|31/48|6|5|139.9|126.1|
|all|deps|31/48|6|5|202.1|132.6|
|_is_str|file|6/8|0|0|3197.4|332.2|
|_is_str|symbol|7/8|1|0|101.4|87.5|
|_is_str|deps|7/8|1|0|101.4|83.4|
|check_reply|file|9/16|0|0|3229.5|431.6|
|check_reply|symbol|8/16|0|1|162.5|190.8|
|check_reply|deps|8/16|0|1|329.5|207.7|
|html_complete|file|4/8|0|0|3199.9|326.5|
|html_complete|symbol|5/8|3|2|107.9|93.1|
|html_complete|deps|5/8|3|2|107.9|96.0|
|is_url|file|6/8|0|0|3199.6|319.1|
|is_url|symbol|5/8|0|1|105.6|94.3|
|is_url|deps|5/8|0|1|105.6|91.3|
|rename_correct|file|5/8|0|0|3219.6|324.9|
|rename_correct|symbol|6/8|2|1|199.6|99.9|
|rename_correct|deps|6/8|2|1|238.6|109.5|

## q4

|Function|Scope|Correct|Gained|Lost|Tokens|ms|
|---|---|---:|---:|---:|---:|---:|
|all|file|42/48|0|0|3430.9|754.7|
|all|symbol|41/48|2|3|165.8|380.0|
|all|deps|45/48|4|1|231.3|381.9|
|_is_str|file|8/8|0|0|3416.4|725.9|
|_is_str|symbol|8/8|0|0|126.4|337.7|
|_is_str|deps|8/8|0|0|126.4|334.2|
|check_reply|file|13/16|0|0|3446.6|780.8|
|check_reply|symbol|12/16|1|2|188.6|417.2|
|check_reply|deps|15/16|3|1|364.6|438.7|
|html_complete|file|8/8|0|0|3418.9|754.0|
|html_complete|symbol|8/8|0|0|132.9|336.5|
|html_complete|deps|8/8|0|0|132.9|321.5|
|is_url|file|8/8|0|0|3418.6|722.7|
|is_url|symbol|8/8|0|0|130.6|365.3|
|is_url|deps|8/8|0|0|130.6|371.3|
|rename_correct|file|5/8|0|0|3438.6|764.3|
|rename_correct|symbol|5/8|1|1|227.6|405.9|
|rename_correct|deps|6/8|1|0|268.6|387.1|
