"""Live bounded patch selection. Only fixed, trusted candidates are graded."""
import json
import random
import time
import sys
import urllib.request

from replay import transform
from retrieval import windows


CHOICES = ['x + 1', 'x - 1', '2 * x', 'x // 2', 'abs(x)', 'max(0, x)', 'min(10, x)', 'x * x']
FUNCTIONS = [lambda x: x + 1, lambda x: x - 1, lambda x: 2*x, lambda x: x//2,
             abs, lambda x: max(0, x), lambda x: min(10, x), lambda x: x*x]
# Output for unseen inputs -3, 0, 12. No model text is evaluated.
EXPECTED = [(-2, 1, 13), (-4, -1, 11), (-6, 0, 24), (-2, 0, 6),
            (3, 0, 12), (0, 0, 12), (-3, 0, 10), (9, 0, 144)]
SAMPLES = ['4 -> 5', '4 -> 3', '4 -> 8', '4 -> 2', '-4 -> 4', '-4 -> 0', '15 -> 10', '4 -> 16']
ARMS = [[], ['02'], ['06safe'], ['06safe', '02']]


def fixture(i):
    noise = ''.join(f'PASS module {n} validation complete\n' for n in range(45))
    clue = 'Required input -> output: ' + SAMPLES[i] + '\n'
    failure = 'error: incorrect return value\n'
    if i < 3:
        return noise + failure + clue + noise
    if i < 6:
        return noise + clue + 'running suite\n' * 4 + failure + noise
    if i == 6:
        return clue + noise + failure + noise
    return noise + clue + noise  # no marker


def grade(i, answer):
    if answer not in list('ABCDEFGH'):
        return 0
    fn = FUNCTIONS[ord(answer) - 65]
    return int(tuple(fn(x) for x in (-3, 0, 12)) == EXPECTED[i])


def infer(messages, seed):
    payload = dict(messages=messages, temperature=0.2, seed=seed, max_tokens=12,
                   cache_prompt=False, chat_template_kwargs={'enable_thinking': False})
    req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',
                                 json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as response:
        data = json.load(response)
    return data['choices'][0]['message']['content'].strip(), data['usage']


def trial(i, rep, stack, automatic=False, structured=False):
    raw = fixture(i)
    start = time.perf_counter()
    first = '' if stack == ['02'] else transform(raw, '06safe') if stack else raw
    method = 'SEARCH' if '02' in stack else 'READ'
    options = ', '.join(f'{k}: {v}' for k, v in zip('ABCDEFGH', CHOICES))
    prompt = ('Repair def f(x): return x. Pick the expression matching the required example. '
              'When the example is visible respond with only the option letter A-H. ' + options + '\n')
    if automatic:
        if stack and (stack == ['02'] or 'error:' in first):
            extra = raw if method == 'READ' else '\n...\n'.join(windows(raw, 1)) or 'no matches'
            first += '\nRetrieved evidence:\n' + extra
        if structured and '02' in stack:
            first += '\n' + '\n'.join(line for line in raw.splitlines() if line.startswith('Required input -> output:'))
        first += '\nFinal answer: one letter A-H only. Options: ' + options
    elif stack:
        prompt += f'If no Required input -> output line appears below, DO NOT guess. Reply only {method} to fetch more from result 1.\n'
    messages = [dict(role='user', content=prompt + 'Test log:\n' + first)]
    answer, usage = infer(messages, 100 + rep)
    counts = [usage]
    if not automatic and stack and answer == method:
        extra = raw if method == 'READ' else '\n...\n'.join(windows(raw, 1)) or 'no matches'
        messages.extend([dict(role='assistant', content=answer),
                         dict(role='user', content=extra + '\nFinal answer: one letter A-H only.')])
        answer, usage = infer(messages, 100 + rep)
        counts.append(usage)
    passed = grade(i, answer)
    ms = round(1000*(time.perf_counter() - start), 3)
    tokens = {k: sum(c[k] for c in counts) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
    return dict(cohort='schema-v1' if structured else 'auto-v1' if automatic else 'repairs-v1', case=f't{i}.r{rep}', stack=stack,
                fetched=len(counts) == 2, answer=answer if answer in list('ABCDEFGH') else 'invalid',
                metrics=dict(**tokens, calls=len(counts), passed=passed, ms=ms))


if __name__ == '__main__':
    infer([dict(role='user', content='Reply OK')], 99)
    schedule = [(i, rep, stack) for i in range(8) for rep in range(3) for stack in ARMS]
    random.Random(42).shuffle(schedule)
    for item in schedule:
        print(json.dumps(trial(*item, automatic="--auto" in sys.argv or "--schema" in sys.argv, structured="--schema" in sys.argv)), flush=True)
