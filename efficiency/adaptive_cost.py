"""Single-request screen. No model output is executed or used for selection."""
import hashlib
import json
import re
import subprocess
import sys
import time
from pathlib import Path

from workflow_control import measure

POLICIES = ['raw', 'native', 'short', 'filtered', 'adaptive']
FOLLOW = ['raw', 'short', 'adaptive', 'combined', 'native']
SHORT = 'Answer exactly as requested. Use only supplied evidence.'
OUT = Path(__file__).with_name('adaptive-cost.jsonl')


def cases():
    for i in range(10):
        key = (37*i+13) % 100
        code = f'E{710+i}'
        log = [f'test_{j}: ok' for j in range(100)]
        log[key] = f'test_{key}: FAILED {code}'
        records = [f'pkg{j}.limit = {101+3*j}' for j in range(100)]
        yield 'simple', f'Return only the sum of {32+i} and 9.', [], str(41+i)
        yield 'failure', 'Return only the failed error code.', log, code
        query = (key + i%2) % 100
        yield 'pass', f'Did test_{query} pass? Return only yes or no.', log, 'yes' if i%2 else 'no'
        yield 'lookup', f'Return only the integer value of pkg{key}.limit.', records, str(101+3*key)
        yield 'repair', (f'Fix the off-by-one bug: valid indexes are 0 through {key-1}. '
                         f'Given 0 <= i <= {key}, replace only the upper bound. Return only the new integer.'), [], str(key-1)
        yield 'dependency', ('Return only the value of client.limit after resolving its reference.'), [
            f'client.limit = pkg{key}.limit', *records], str(101+3*key)
        yield 'review', ('Which file introduces a division by zero? Return only the filename.'), [
            f'lib{j}.py: x = 42 / {abs(j-key)}' for j in range(100)], f'lib{key}.py'
        yield 'history', 'Return only the most recent approved region.', [
            f'approved region: zone{key}', *[f'proposal only: zone{j}' for j in range(60)],
            f'approved region: zone{key+5}', 'proposal only: zone99'], f'zone{key+5}'
        yield 'repeat', 'Return only the last edited value of retries.', [
            f'edit {j}: retries = {j+i}' for j in range(50)], str(49+i)
        yield 'cross-repo', 'Return only the API version required by web in the services repo.', [
            f'web/manifest: services = pkg{key}', *[f'services/pkg{j}: API v{120+j}' for j in range(100)]], f'v{120+key}'


def focus(question, evidence):
    # Only structured fixture context can shrink; never rewrite the user's text.
    if question == 'Return only the failed error code.':
        return [s for s in evidence if not re.fullmatch(r'test_\w+: ok', s)]
    match = re.fullmatch(r'Return only the integer value of (\w+\.\w+)\.', question)
    if match:
        hits = [s for s in evidence if s.startswith(match[1]+' = ')]
        if len(hits) == 1 and hits[0].split(' = ')[-1].isdigit():
            return hits
    return evidence


def prepare(policy, question, evidence, native):
    lines = focus(question, evidence) if policy in ('filtered', 'adaptive', 'combined') else evidence
    system = native if policy in ('native', 'filtered') else SHORT if policy in ('short', 'combined') else ''
    return '\n'.join([question, *lines]), system


def capture(exe):
    inputs = ['@workflow '+name+'\nprobe' for name in ('baseline-v1', 'recommended')]
    result = subprocess.run([exe], input=''.join(json.dumps(x)+'\n' for x in inputs),
                            text=True, capture_output=True, check=True)
    raw, native = map(json.loads, result.stdout.splitlines())
    assert raw['messages'] == native['messages'] == [{'role':'user','content':'probe'}]
    assert not raw['tools'] and not native['tools'] and not raw['system'] and native['system']
    return native['system']


def schedule(policies=POLICIES):
    for i, (family, question, evidence, truth) in enumerate(cases()):
        offset = (i//10+i) % len(policies)
        for policy in policies[offset:]+policies[:offset]:
            yield i, family, policy, question, evidence, truth


def run(exe, policies, out_path):
    native = capture(exe)
    measure(0, 'Reply OK', 'OK')
    with out_path.open('x', newline='\n') as out:
        for i, family, policy, q, evidence, truth in schedule(policies):
            start = time.perf_counter()
            prompt, system = prepare(policy, q, evidence, native)
            row = measure(i, prompt, truth, system)
            row.update(family=family, policy=policy, elapsed=round(1000*(time.perf_counter()-start), 3))
            print(json.dumps(row), file=out, flush=True)


def audit(rows, policies=POLICIES):
    for row, (i, family, policy, q, evidence, truth) in zip(rows, schedule(policies), strict=True):
        assert (row['i'], row['family'], row['policy']) == (i, family, policy)
        assert row['passed'] == (row['answer'].strip() == truth)
        prompt, system = prepare(policy, q, evidence, 'native')
        assert hashlib.sha256(prompt.encode()).hexdigest() == row['sha256']
        if system == 'native':
            assert row['system_hash'] == '94628c14bc040db617051ff926d5c0e8fac0b752a06c2e4d387a326f42a23e08'
        else:
            assert (hashlib.sha256(system.encode()).hexdigest() if system else None) == row['system_hash']
        assert row['tokens'] > 0 and row['elapsed'] > 0
    for name in policies:
        group = [r for r in rows if r['policy'] == name]
        wins = sum(r['passed'] for r in group)
        print(name, wins, len(group), *(round(sum(r[k] for r in group)/wins, 2) if wins else None
                                      for k in ('tokens', 'elapsed')))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('exe', nargs='?')
    parser.add_argument('--follow', action='store_true')
    args = parser.parse_args()
    policies = FOLLOW if args.follow else POLICIES
    output = OUT.with_name('adaptive-follow.jsonl') if args.follow else OUT
    if args.exe:
        run(args.exe, policies, output)
    audit([json.loads(line) for line in output.read_text().splitlines()], policies)
