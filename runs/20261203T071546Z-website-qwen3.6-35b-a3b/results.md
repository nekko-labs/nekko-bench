website (3 prompts, cap 20000 tokens)

| Engine | tok/s | 3 prompts wall | GPU energy | tokens/J | s / 10k tok | kJ / 10k tok | avg W | ok |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| polystrata | 468 | 36 s | 14 kJ | 1.185 | 21 | 8.4 | 397 | 3/3 |
| llama-server | 249 | 70 s | 23 kJ | 0.752 | 40 | 13.3 | 330 | 3/3 |
| llama-server-mtp | 390 | 45 s | 14 kJ | 1.22 | 26 | 8.2 | 318 | 3/3 |
| nekko | 365 | 50 s | 15 kJ | 1.201 | 28 | 8.3 | 300 | 3/3 |

chat (3 prompts, cap 128 tokens)

| Engine | tok/s | 3 prompts wall | GPU energy | tokens/J | s / 10k tok | kJ / 10k tok | avg W | ok |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| polystrata | 395 | 1 s | 0 kJ | 1.224 | 32 | 8.2 | 256 | n/a |
| llama-server | 251 | 2 s | 0 kJ | 0.822 | 47 | 12.2 | 258 | n/a |
| llama-server-mtp | 260 | 2 s | 0 kJ | 0.85 | 50 | 11.8 | 235 | n/a |
| nekko | 264 | 2 s | 0 kJ | 0.97 | 45 | 10.3 | 230 | n/a |
