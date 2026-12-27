# Small jobs: can a small local model run Nekko's side tasks?

Nekko Agent makes small calls beside the real work: naming a chat, suggesting the next
message, choosing how strong a model a prompt needs, and understanding a setup request.
This test shows whether a small local model does them well enough, before anyone spends
time training one. It measures quality first. It does not feed the app's results feed.

```
python scripts/small_jobs.py --baseline word-list     # the rule the app routes with today
python scripts/small_jobs.py --baseline length        # prompt length alone
python scripts/small_jobs.py --base-url http://127.0.0.1:8080/v1 --model <name> \
    --label qwen3.5-4b-q4_K_M --weights "<source and sha256>" --hardware "<machine>" --repeats 3
```

Add `--trial-prompts` to replace the app's wording for titles and suggestions with this test's
own. Comparing the two shows how much a better prompt fixes without training.

Any OpenAI-compatible server works (llama-server, Ollama, LM Studio, Nekko). Standard-library
Python 3, thinking off. Each run writes `runs/<time>-<label>/`: `manifest.json`, `raw.jsonl`
(every reply and what was wrong with it) and `results.md`.

## The four jobs

| Job | Cases | Passes when |
| --- | ---: | --- |
| `routing` | 60 | It says quick or complex, as labelled. A third each are `plain`, `trap` and `length` |
| `commands` | 36 | It picks the right setup command, or `clarify` when nothing fits |
| `titles` | 16 | 2 to 4 words (20 characters in Japanese), names the subject, leads with an issue or PR number, does not copy the request |
| `suggestions` | 12 | Valid JSON with 2 or 3 short options, right language, on topic, nothing already settled, no copy of the example in the prompt |

Half of each job is in Japanese. Titles and suggestions send the app's own prompts, copied from
`crates/nekko-turn` in nekko-agent, with the app's temperature and token limits. Routing and
commands use prompts written for this test, because the app does not ask a model for either today.
Those two constrain the reply to a JSON schema, so the server must support `response_format`.

## Read the numbers with care

- **The word list scores 0 on `trap` by construction.** `word-list.json` is the rule the app uses
  today (from nekko-agent at 0af83c9). Trap prompts were written to fool it: a quick question
  with a word like "design", or hard work with none of the words. They show a weakness, not how
  often it happens to real people.
- **`length` cases are short hard requests and long easy ones.** Without them, prompt length alone
  scored 37 of 40, so a high score could have meant "it counts characters".
- **The sets are small.** Use the 95% range, not only the count. With `--repeats`, a case counts
  as passed only if every repeat passed.
- **The checks are a floor.** They catch bad form and obvious mistakes. A person still has to read
  the titles and suggestions, and a Japanese speaker should review the Japanese cases.
- **Seconds belong to one machine and one build.** Compare them only within the same setup.

## The cases

`cases.json` holds invented examples with no user data. **Use them to measure, never to train.** The
terms of the tool that drafted them forbid training other models on its output, and training on
test cases would make the score meaningless anyway. Keep any training set separate.

## First results, 2026-12-27

Q4_K_M files from Docker Hub's `ai/` images, llama.cpp built from the llama-cpp-python 0.3.38 source,
4-core cloud CPU with no graphics card. Titles and suggestions ran three times and count only if all
three passed. "App" is the app's wording today, "trial" is this test's.

| Model | Routing | Hard sent to small | Commands | Titles, app | Titles, trial | Suggestions, app | Suggestions, trial |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Word list (the app today) | 29/60 | 19/30 | | | | | |
| Prompt length alone | 37/60 | 13/30 | | | | | |
| Qwen3.5-0.8B | 53/60 | 7/30 | 25/36 | 8/16 | | 0/12 | |
| Qwen3.5-2B | 55/60 | 1/30 | 25/36 | 7/16 | 10/16 | 4/12 | 9/12 |
| Granite 4.2 3B | 56/60 | 0/30 | 29/36 | 9/16 | | 1/12 | |
| **Qwen3.5-4B** | **57/60** | 3/30 | **33/36** | **12/16** | **13/16** | **9/12** | **11/12** |

- **Qwen3.5-4B needs no training for these jobs.** With the trial wording its replies also read well,
  though the options are often the same idea said twice.
- **Do not trust Qwen3.5-2B's 9/12 on suggestions.** Read by eye, many passing replies speak as the
  assistant ("I'll compress the images immediately") or make little sense in Japanese.
- **The app's suggestion prompt leaks its example.** The 0.8B and 2B models repeat "Inspect the saved
  PNGs directly" in unrelated chats.
- **The app's prompts do not name a language.** Every model gave many Japanese chats English titles
  or suggestions. Naming the language fixed it for Qwen3.5-4B.
- **The trial wording was written after seeing these cases fail**, so its scores are optimistic until
  it passes new cases. The word list does better than its total on ordinary prompts: it got all 20
  `plain` cases right.
- **Not tested:** the Laya decision model the app already ships, MiniCPM5-2B, and any laptop. The
  seconds in the run folders come from a slow machine and say nothing about a laptop's speed.
