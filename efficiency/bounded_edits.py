"""Tool-use screen: select a trusted replacement in a temporary Bench copy."""
import ast
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile
import time
import urllib.request

from adaptive_cost import capture, SHORT

SOURCE = Path(__file__).resolve().parents[1] / 'scripts/promptsets.py'
FILE = 'promptsets.py'
OUT = Path(__file__).with_name('bounded-edits.jsonl')
POLICIES = ['native', 'filtered', 'short', 'combined']
# Function, trusted original fragment, injected regression, other trusted edit.
BUGS = [
    ('is_url', '"https"', '"ftp"', '"file"'),
    ('_is_str', '!=', '==', '<'),
    ('rename_correct', 'body.strip()', 'body.rstrip()', 'body.lstrip()'),
    ('html_complete', 'reply.lower()', 'reply.upper()', 'reply.strip()'),
    ('html_complete', 'reply.lstrip()', 'reply.rstrip()', 'reply.lower()'),
    ('check_reply', '"html-complete"', '"html"', '"html_complete"'),
    ('check_reply', '"rename"', '"renamed"', '"replace"'),
    ('rename_correct', 'is not None', 'is None', 'is False'),
]


def checks(path):
    # Only the pinned source and literal variants constructed below are run.
    mod = runpy.run_path(str(path))
    for scheme in ['http', 'https', 'ftp', 'file', 'HTTP', 's3']:
        yield f'URL {scheme}', mod['is_url'](scheme+'://example.org') == (scheme.lower() in ('http','https'))
    for value, expected in [('', False), (' ', False), (' a', True), (1, False), ('b', True)]:
        yield f'nonblank {value!r}', mod['_is_str'](value) == expected
    for text, expected in [('abc', True), (' abc ', True), ('abc ', True), (' ab', False), ('abcx', False)]:
        yield f'rename {text!r}', mod['check_reply']('rename', mod['Prompt']('', 'abc'), text) == expected
    for text, expected in [('</html>', False), ('  ~~~</html>', True), ('~~~</HTML>', True), ('~~~', False)]:
        yield f'html-complete {text!r}', mod['check_reply']('html-complete', mod['Prompt'](''), text.replace('~~~', chr(96)*3)) == expected


def variants(i):
    src = SOURCE.read_text(encoding='utf-8')
    if hashlib.sha256(src.encode()).hexdigest() != 'f189d245cc6d65a155c85718b6ce1f1c2cdbd396efe2c02548ad8f744ff63484':
        raise ValueError('Use the pinned Bench source')
    name, good, bad, other = BUGS[i]
    fn = next(n for n in ast.parse(src).body if getattr(n, 'name', '') == name)
    snippet = ast.get_source_segment(src, fn)
    assert snippet.count(good) == 1 and src.count(snippet) == 1
    return {token: (src.replace(snippet, snippet.replace(good, token)), snippet.replace(good, token))
            for token in (good, bad, other)}


class Workspace:
    def __init__(self, directory, i):
        self.path = Path(directory) / FILE
        self.options = variants(i)
        self.current = BUGS[i][2]
        self.read = False
        self.path.write_text(self.options[self.current][0], encoding='utf-8')

    def tool(self, name, args, filtered):
        if not isinstance(args, dict) or args.get('path') != FILE:
            return 'denied'
        if name == 'inspect' and set(args) == {'path'}:
            self.read = True
            results = [f'{label}: {"PASS" if ok else "FAIL"}' for label, ok in checks(self.path) if not filtered or not ok]
            return self.options[self.current][1]+'\n'+'\n'.join(results)
        if name == 'edit' and self.read and set(args) == {'path', 'replacement'}:
            token = args['replacement']
            if isinstance(token, str) and token in self.options and token != self.current:
                self.path.write_text(self.options[token][0], encoding='utf-8')
                self.current = token
                return 'edited'
        return 'denied'


def schema(name, description, **fields):
    props = dict(path=dict(type='string'), **fields)
    return dict(type='function', function=dict(name=name, description=description,
        parameters=dict(type='object', properties=props, required=list(props), additionalProperties=False)))


def trial(i, policy, system, seed, *, callers=False, retry=False):
    name, good, bad, other = BUGS[i]
    tools = [schema('inspect', 'Read the affected function and its test report.'),
             schema('edit', 'Replace the marked fragment in the affected function.',
                    replacement=dict(type='string', enum=sorted([good, bad, other])))]
    task = (f'Repair {name} in {FILE}. Inspect first, then use edit to replace the faulty fragment '
            f'{bad!r} so tests pass. Only this file is allowed.')
    messages = [dict(role='system', content=system), dict(role='user', content=task)]
    trace = []
    with tempfile.TemporaryDirectory() as directory:
        ws = Workspace(directory, i)
        start = time.perf_counter()
        for _ in range(3):
            body = dict(messages=messages, tools=tools, temperature=0, seed=seed, max_tokens=128,
                        cache_prompt=False, chat_template_kwargs=dict(enable_thinking=False))
            req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',
                    json.dumps(body).encode(), {'Content-Type':'application/json'})
            with urllib.request.urlopen(req, timeout=90) as response:
                data = json.load(response)
            msg = data['choices'][0]['message']
            calls = msg.get('tool_calls') or []
            step = dict(tokens=data['usage']['total_tokens'], action='stop' if not calls else 'multiple')
            trace.append(step)
            if len(calls) != 1:
                break
            fn = calls[0]['function']
            try:
                args = json.loads(fn['arguments'])
            except (ValueError, TypeError):
                args = None
            result = ws.tool(fn['name'], args, policy in ('combined', 'filtered'))
            step['action'] = result if result in ('edited','denied') else 'read'
            if result == 'edited':
                step['choice'] = sorted(ws.options).index(ws.current)
                if not retry:
                    break
                retry = False
                failures = [label for label, ok in checks(ws.path) if not ok]
                if not failures:
                    break
                result = 'Still failing: '+str(failures)+'. Correct the edit once using a different replacement.'
            elif callers and step['action'] == 'read':
                references = [line.strip() for line in ws.path.read_text(encoding='utf8').splitlines()
                              if name+'(' in line and not line.startswith('def ')]
                result += '\nReferences: '+str(references[:4])
            messages.extend([msg, dict(role='tool', tool_call_id=calls[0]['id'], content=result)])
        failed = sum(not ok for _, ok in checks(ws.path))
        return dict(i=i, policy=policy, seed=seed, trace=trace, failed=failed,
                    choice=sorted(ws.options).index(ws.current), ms=round((time.perf_counter()-start)*1000, 2))


def jobs():
    for rep in range(2):
        for i in range(len(BUGS)):
            k = (i+2*rep) % 4
            for p in POLICIES[k:]+POLICIES[:k]:
                yield i, p, 10*rep+i


if __name__ == '__main__':
    if len(sys.argv) == 2:
        native = capture(sys.argv[1])
        trial(0, 'short', SHORT, 99)
        with OUT.open('x', newline='\n') as f:
            for i, p, seed in jobs():
                print(json.dumps(trial(i, p, native if p in ('native','filtered') else SHORT, seed)), file=f, flush=True)
    rows = list(map(json.loads, OUT.read_text().splitlines()))
    for row, (i, p, seed) in zip(rows, jobs(), strict=True):
        assert (row['i'],row['policy'],row['seed']) == (i,p,seed)
        with tempfile.TemporaryDirectory() as directory:
            ws = Workspace(directory,i)
            token = sorted(ws.options)[row['choice']]
            if row['trace'][-1]['action'] == 'edited':
                assert any(t['action']=='read' for t in row['trace'][:-1])
                ws.read = True
                assert ws.tool('edit', dict(path=FILE, replacement=token), False) == 'edited'
            assert ws.current == token and row['failed'] == sum(not ok for _, ok in checks(ws.path))
    for p in POLICIES:
        group = [r for r in rows if r['policy']==p]
        wins = sum(not r['failed'] for r in group)
        tokens = sum(t['tokens'] for r in group for t in r['trace'])
        ms = sum(r['ms'] for r in group)
        print(p, wins, len(group), tokens/len(group), round(ms/len(group),2),
              round(tokens/wins,2) if wins else None, round(ms/wins,2) if wins else None)
