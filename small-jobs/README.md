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
