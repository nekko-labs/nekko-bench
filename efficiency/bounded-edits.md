# Tool-assisted source repairs

**Keep production defaults unchanged.** Short instructions plus filtering used 91.5% fewer tokens and 64.5% less elapsed time than the native prompt, but both solved only four of eight distinct regressions. The short prompt alone matched those fixes. The 8 ms difference between short and combined is too small to claim a repeatable speed advantage here.

| System and test output | Passed | Mean tokens | Mean ms | Tokens per pass | ms per pass |
|---|---:|---:|---:|---:|---:|
| Native, full | 8/16 | 8625.38 | 1019.36 | 17250.75 | 2038.71 |
| Native, failures only | 6/16 | 8512.13 | 1005.04 | 22699 | 2680.11 |
| Short, full | 8/16 | 849.38 | 369.82 | 1698.75 | 739.63 |
| Short, failures only | 8/16 | 736 | 361.75 | 1472 | 723.51 |

All 64 attempts made one successful inspection and one permitted edit. Each pass requires all 20 behavioral checks. Costs per pass include the failed attempts. The two runs of each bug produced identical grades, not independent evidence of generalization. [Raw actions and costs](bounded-edits.jsonl).

The combined and native policies repaired URL schemes, nonblank string validation, trimming rename output and handling absent references. Both missed HTML case normalization, leading whitespace and both check dispatch names. Filtering with the native prompt additionally lost the trimming fix. Successful tool use does not imply a correct repair.

## Scope and reproduction

Bench fc69564, Agent 51c077120. Inject one of eight mutations into a temporary copy of scripts/promptsets.py. The task names the function and faulty fragment. The model chooses between the original, another fixed alternative and the current fragment (a no-op is refused). The runner writes only preconstructed variants, never model text. Tests verify refusal of wrong paths, extra arguments, early writes and arbitrary replacements. No live calls were denied. This tests the benchmark permission boundary, not the desktop approval UI.

Windows RTX 5090, Qwen3 8B Q4_K_M, same server flags and capture executable as [the text screen](adaptive-cost.md). Use the native fresh-chat system from workflow_request (no tools at capture) or the earlier short instruction. Attach identical inspect and edit schemas in a Python driver, not the production tool catalog. Raw Engine has no tools so is excluded. After one warmup, rotate policy order twice across eight tasks. Temperature zero, 128 output tokens per call, three calls maximum, no cache reuse. Stop at the first accepted edit and check it; no retry after grading. Time includes HTTP, tools and grading, not model startup, capture or initial copy setup.

From efficiency run python -B -m unittest discover and python -B bounded_edits.py to replay the saved choices against trusted tests. For live replication move the saved JSONL aside in a disposable checkout and run python -B bounded_edits.py PATH_TO_CAPTURE. Use only the pinned source. The initial capture executable was absent and rebuilt before sampling; its system digest matched the text study.

Next compare a bounded retry with failing-test feedback and relevant caller context. Count the entire repair cost. Require held-out multi-file tasks, native permissions and mandatory instructions before rollout. This small study is not free-form coding or a general benchmark of agent reliability.
