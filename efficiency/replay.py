"""Offline shell replay. Emit numeric rows only; never run recorded commands."""
import json
import re
import sys
from itertools import permutations
from pathlib import Path


DIAGNOSTIC = re.compile(r'\b(?:error|failed|panic|warning|fatal)\b', re.I)


def transform(text, policy):
    if policy == '01':
        return ''.join(line for line in text.splitlines(True)
                       if not re.match(r'^\s*(?:test .+ \.\.\. ok|PASS .+|\[\d+%\].*)$', line)
                       or DIAGNOSTIC.search(line))
    if policy == '06safe':
        preview = transform(text, '06')
        missing = [line for line in text.splitlines() if DIAGNOSTIC.search(line) and line not in preview]
        candidate = preview + ('\n' + '\n'.join(missing) if missing else '')
        return candidate if len(candidate) < len(text) else text
    if policy == '06':
        return text if len(text) <= 2000 else text[:990] + '\n... omitted ...\n' + text[-990:]
    raise ValueError(policy)


def replay(outputs):
    for i, raw in enumerate(outputs):
        for size in range(3):
            for stack in permutations(['01', '06', '06safe'], size):
                if '06' in stack and '06safe' in stack:
                    continue
                text = raw
                for policy in stack:
                    text = transform(text, policy)
                missing = sum(line not in text for line in set(raw.splitlines()) if DIAGNOSTIC.search(line))
                yield dict(cohort='shell-v1', case=str(i), stack=list(stack),
                           metrics=dict(chars=len(text), missing_lines=missing))


def shell(messages):
    names = {c['id']: c['name'] for m in messages for c in m.get('toolCalls', [])}
    for m in messages:
        result = m.get('toolResult')
        if result and names[result['toolCallId']] in ('Bash', 'PowerShell'):
            yield result['output']


if __name__ == '__main__':
    if len(sys.argv) == 2:
        outputs = shell(json.loads(Path(sys.argv[1]).read_bytes())['messages'])
    else:
        outputs = ['test example ... ok\n' * 150 + 'error: example\n',
                   'x' * 1050 + '\nfatal: missing\n' + 'y' * 1050, 'ok']
    for row in replay(outputs):
        print(json.dumps(row))
