## granite-4.2-3b-q4_K_M

| Job | Passed | 95% range | English | Japanese | Median s | p95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| routing | 56/60 | 84% to 97% | 28/30 | 28/30 | 1.7 | 3.01 |
| commands | 29/36 | 65% to 90% | 15/18 | 14/18 | 1.8 | 2.5 |
| titles | 9/16 | 33% to 77% | 5/8 | 4/8 | 2.14 | 4.73 |
| suggestions | 1/12 | 2% to 35% | 1/6 | 0/6 | 10.5 | 18.45 |

Routing: length 18/20, plain 19/20, trap 19/20. Hard requests sent to the small model: 0 of 30.

routing, what went wrong: chose complex (4).

commands, what went wrong: chose start_comparison (6), chose start_download (1).

titles, what went wrong: not 2 to 4 words (17), misses the subject (1), too long (1).

suggestions, what went wrong: wrong language (11), off topic (10), option too long (9), not JSON (8), repeated option (1).

Titles were rerun at 2026-12-27T12:34:12+00:00 after two title cases were found to repeat the example numbers in the app's prompt. The other jobs are from the first run.
