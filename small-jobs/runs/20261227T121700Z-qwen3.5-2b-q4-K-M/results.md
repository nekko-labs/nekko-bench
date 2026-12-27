## qwen3.5-2b-q4_K_M

| Job | Passed | 95% range | English | Japanese | Median s | p95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| routing | 55/60 | 82% to 96% | 28/30 | 27/30 | 2.41 | 2.78 |
| commands | 25/36 | 53% to 82% | 13/18 | 12/18 | 2.42 | 3.06 |
| titles | 7/16 | 23% to 67% | 3/8 | 4/8 | 2.09 | 2.44 |
| suggestions | 4/12 | 14% to 61% | 3/6 | 1/6 | 7.93 | 11.35 |

Routing: length 16/20, plain 20/20, trap 19/20. Hard requests sent to the small model: 1 of 30.

routing, what went wrong: chose complex (4), chose quick (1).

commands, what went wrong: chose open_docs_page (8), chose recommend_models (2), chose open_provider_setup (1).

titles, what went wrong: misses the subject (11), not 2 to 4 words (7), does not lead with the number (4).

suggestions, what went wrong: copies the prompt's example (6), off topic (4), wrong language (4), not 2 or 3 options (2), option too long (2), not JSON (2), repeated option (1).

Titles were rerun at 2026-12-27T12:31:56+00:00 after two title cases were found to repeat the example numbers in the app's prompt. The other jobs are from the first run.
