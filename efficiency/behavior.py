"""04: Measure context selection using actual, trusted Bench behavior."""
import ast
import json
import random
import sys
import time
from pathlib import Path

from campaign import infer

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import promptsets as ps

FENCE = chr(96)*3
CASES = [
    ('rename', 'abc', 'abc'), ('rename', 'abc', '  abc '),
    ('rename', 'abc', 'ab'), ('rename', None, ''),
    ('rename', 'abc', f'{FENCE}txt\nabc\n{FENCE}'),
    ('rename', 'abc', f'{FENCE}abc{FENCE}'),
    ('rename', 'abc', f'before {FENCE}txt\nabc\n{FENCE} after'),
    ('rename', 'a b', 'a  b'),
    ('html-complete', None, '<html></html>'),
    ('html-complete', None, FENCE+'html\n<html>'),
    ('html-complete', None, FENCE+'html\n</HTML>'),
    ('html-complete', None, '  '+FENCE+'\n</html>'),
    ('html-complete', None, 'before '+FENCE+'\n</html>'),
    ('html-complete', None, FENCE+'html\n<html></html>\n'+FENCE),
    ('other', None, ''), ('RENAME', 'a', 'a')]


def select(source, name, expand):
    try:
        nodes = ast.parse(source).body
    except SyntaxError:
        return source
    symbols = {}
    for node in nodes:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            if node.name in symbols:
                return source
            symbols[node.name] = node
    if name not in symbols:
        return source
    wanted = {name}
    if expand:
        wanted.update(n.id for n in ast.walk(symbols[name]) if isinstance(n, ast.Name))
    lines = source.splitlines(keepends=True)
    def span(node):
        first = min([node.lineno] + [d.lineno for d in node.decorator_list])
        return ''.join(lines[first-1:node.end_lineno])
    return '\n'.join(span(node) for key,node in symbols.items() if key in wanted)


def expected(i):
    check,ref,reply = CASES[i]
    return str(ps.check_reply(check, ps.Prompt('',ref), reply))


def run(constrained=False):
    source = (SCRIPTS/'promptsets.py').read_text(encoding='utf-8')
    jobs = [(i,s) for i in range(len(CASES)) for s in ([], ['04'], ['04deps'])]
    random.Random(39).shuffle(jobs)
    infer('Reply OK',1)
    for i,s in jobs:
        check,ref,reply = CASES[i]
        start = time.perf_counter()
        excerpt = select(source,'check_reply',s == ['04deps']) if s else source
        prompt = (excerpt + f'\nWhat does check_reply({check!r}, Prompt("", {ref!r}), {reply!r}) return? '
                  'Reply with just True, False or None.')
        grammar = 'root ::= "True" | "False" | "None"' if constrained else None
        answer,usage = infer(prompt,i,32,grammar=grammar)
        usage.update(ms=round((time.perf_counter()-start)*1000,3),passed=int(answer==expected(i)),
                     invalid=int(answer not in ('True','False','None')))
        yield dict(cohort='grammar-q3' if constrained else 'behavior-q3', case=str(i), stack=s, answer=answer, metrics=usage)


if __name__ == '__main__':
    for row in run('--grammar' in sys.argv):
        print(json.dumps(row),flush=True)
