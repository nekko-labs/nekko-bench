"""Offline evidence cost; never execute shell commands or emit their content."""
import json
import sys
from pathlib import Path

from replay import DIAGNOSTIC, shell, transform


def windows(raw, radius):
    lines = raw.splitlines(keepends=True)
    ranges = []
    for i, line in enumerate(lines):
        if DIAGNOSTIC.search(line):
            lo, hi = max(0, i - radius), i + radius + 1
            if ranges and lo <= ranges[-1][1]:
                ranges[-1] = (ranges[-1][0], hi)
            else:
                ranges.append((lo, hi))
    return [''.join(lines[a:b]) for a, b in ranges]


def fixtures():
    yield 'done'
    yield 'build\n' * 500
    yield 'error: short\nsee above\n'
    yield 'begin\n' * 300 + 'source\nfatal: bad\ntrace\n' + 'end\n' * 500
    yield 'test\n' * 400 + 'warning: first\nerror: second\n' + 'done\n' * 400
    yield 'error: ' + 'x' * 4000


def study(outputs, radius=1):
    if radius < 0:
        raise ValueError('negative radius')
    for i, raw in enumerate(outputs):
        evidence = windows(raw, radius)
        preview = transform(raw, '06safe')
        for stack in ([], ['06safe'], ['02'], ['06safe', '02']):
            first = preview if '06safe' in stack else ('' if stack else raw)
            stored = bool(stack) and (first != raw or stack == ['02'])
            handle = f'\nresult:{i}\n' if stored else ''
            request = response = ''
            # The handle alone cannot tell us whether there are any hits.
            if stored and (stack == ['02'] or DIAGNOSTIC.search(first)):
                if '02' in stack:
                    request = f'search({i},diagnostics,context={radius})'
                    response = '\n...\n'.join(evidence) or 'no matches'
                else:
                    request = f'read({i})'
                    response = raw
            missing = sum(w not in first and w not in response for w in evidence)
            initial = len(first) + len(handle)
            yield dict(case=str(i), stack=stack, cohort=f'evidence-v1-r{radius}', metrics=dict(
                initial=initial, calls=int(bool(request)), request=len(request),
                response=len(response), total=initial + len(request) + len(response),
                missing_windows=missing))


if __name__ == '__main__':
    data = fixtures() if len(sys.argv) == 1 else shell(json.loads(Path(sys.argv[1]).read_bytes())['messages'])
    for row in study(data):
        print(json.dumps(row))
