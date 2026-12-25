# Community speed runs

One JSON file per run, in a folder named after the hardware. `scripts/quick.py` writes them;
please do not write one by hand. [CONTRIBUTING.md](../CONTRIBUTING.md) has the commands.

## The standard run, step by step on a Mac

This runs the same two models (Gemma 4 E4B and Qwen3.8-27B) with the same settings as everyone
else, so machines can be compared. You need [Homebrew](https://brew.sh), about 25 GB of free disk space
and a Mac with 32 GB of memory or more. With less, add `--models gemma-4-e4b-qat` to run only the small one.

1. Plug in the charger. Close other heavy apps, and stop any other local model.
2. In Terminal, install llama.cpp and get this repository:
   ```
   brew install llama.cpp
   git clone https://github.com/nekko-labs/nekko-bench
   cd nekko-bench
   ```
3. Start the run with your own GitHub name. The first time, it downloads the models,
   except any that LM Studio already has as the exact same file.
   ```
   caffeinate -i python3 scripts/standard_run.py --by your-github-name
   ```
4. Leave the Mac alone until it finishes. It prints `Saved ...` for each model.
5. Open a pull request with the new files in `submissions/`, or send them to whoever asked you for the run.

If a model does not finish, the last line names a log file. Send that too.

On Windows or Linux, install a llama.cpp build for your GPU so that `llama-server` is on your PATH,
then run `python scripts/standard_run.py --by your-github-name`.

## What it measures

Three short chats and three code edits, one request at a time, with thinking off. For each
request: time to first token, decode speed, total time, tokens, and whether the edit was right.
One local NVIDIA card also gets GPU energy. Add `--workloads chat code-edit website` for the long
website test.

- Close other GPU programs first.
- Restart the engine before a second run. Some engines remember earlier replies and look faster.
- Pass `--drafter mtp` (or `dflash2` and so on) if speculative decoding is on. It changes the result a lot.
- If the server is another machine, pass that machine's `--gpu`, `--memory-gb` and `--os`.

## What becomes public

Your GitHub name, the GPU and its core count on a Mac, memory size, operating system, driver version, engine, model, your
notes and the timings. Replies, host names and file paths are not saved.

## What is checked

CI rejects a file when a field is missing, there are fewer than three requests for a workload, the
speed does not fit the tokens and time, or a home folder path is inside. These checks catch mistakes,
not a determined cheat. So a row is **confirmed** only when a different person gets within 15% on the
same model, quant, engine, drafter, hardware and workload.

By opening the pull request you agree to share the file under this repository's MIT license.
