## qwen3.5-4b-q4_K_M

| Job | Passed | 95% range | English | Japanese | Median s | p95 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| routing | 57/60 | 86% to 98% | 29/30 | 28/30 | 4.83 | 5.79 |
| commands | 33/36 | 78% to 97% | 16/18 | 17/18 | 7.87 | 8.27 |
| titles | 12/16 | 50% to 90% | 6/8 | 6/8 | 5.76 | 6.4 |
| suggestions | 9/12 | 47% to 91% | 6/6 | 3/6 | 17.08 | 22.77 |

Routing: length 17/20, plain 20/20, trap 20/20. Hard requests sent to the small model: 3 of 30.

routing, what went wrong: chose quick (3).

commands, what went wrong: chose clarify (3).

titles, what went wrong: misses the subject (3), not 2 to 4 words (3).

suggestions, what went wrong: wrong language (2), off topic (2), not 2 or 3 options (1).
