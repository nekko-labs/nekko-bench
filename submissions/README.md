# Community speed runs

One JSON file per run, in a folder named after the hardware. `scripts/quick.py` writes them;
please do not write one by hand. [CONTRIBUTING.md](../CONTRIBUTING.md) has the commands.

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

Your GitHub name, the GPU, memory size, operating system, driver version, engine, model, your
notes and the timings. Replies, host names and file paths are not saved.

## What is checked

CI rejects a file when a field is missing, there are fewer than three requests for a workload, the
speed does not fit the tokens and time, or a home folder path is inside. These checks catch mistakes,
not a determined cheat. So a row is **confirmed** only when a different person gets within 15% on the
same model, quant, engine, drafter, hardware and workload.

By opening the pull request you agree to share the file under this repository's MIT license.
