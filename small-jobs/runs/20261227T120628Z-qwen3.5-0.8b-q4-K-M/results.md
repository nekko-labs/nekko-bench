## qwen3.5-0.8b-q4_K_M

| Job | Passed | 95% range | English | Japanese | Median s | p95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| routing | 53/60 | 78% to 94% | 27/30 | 26/30 | 0.97 | 1.24 |
| commands | 25/36 | 53% to 82% | 12/18 | 13/18 | 1.4 | 1.53 |
| titles | 8/16 | 28% to 72% | 4/8 | 4/8 | 0.77 | 0.97 |
| suggestions | 0/12 | 0% to 24% | 0/6 | 0/6 | 3.43 | 4.47 |

Routing: length 13/20, plain 20/20, trap 20/20. Hard requests sent to the small model: 7 of 30.

routing, what went wrong: chose quick (7).

commands, what went wrong: chose open_docs_page (7), chose clarify (3), chose start_comparison (1).

titles, what went wrong: misses the subject (17), does not lead with the number (6), not 2 to 4 words (1).

suggestions, what went wrong: copies the prompt's example (10), no suggestion (8), not JSON (6), off topic (6), not 2 or 3 options (4), wrong language (3), repeats something settled (2), repeated option (2), option too long (1).

Titles were rerun at 2026-12-27T12:30:11+00:00 after two title cases were found to repeat the example numbers in the app's prompt. The other jobs are from the first run.
