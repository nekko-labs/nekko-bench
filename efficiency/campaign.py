"""Local synthetic studies. Model output is data, never executed."""
import ast
import hashlib
import json
import operator
import random
import sys
import time
import urllib.request
from pathlib import Path

from replay import transform

ROOT = Path(__file__).parent / 'studies' / 'stack'
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul}


def evaluate(node, x):
    if isinstance(node, ast.Name) and node.id == 'x':
        return x
    if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) < 1000:
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](evaluate(node.left, x), evaluate(node.right, x))
    raise ValueError()


def grade(text, patch, a, b):
    try:
        if text.startswith('```'):
            text = '\n'.join(text.splitlines()[1:-1])
        if patch:
            expr = ast.parse(text.removeprefix('return '), mode='eval').body
        else:
            fn, = ast.parse(text).body
            if not isinstance(fn, ast.FunctionDef) or fn.name != 'cost' or ast.unparse(fn.args) != 'x' or fn.decorator_list:
                return False
            ret, = fn.body
            if not isinstance(ret, ast.Return):
                return False
            expr = ret.value
        return all(evaluate(expr, x) == a*x+b for x in (-7, 0, 2, 19))
    except (SyntaxError, ValueError, TypeError):
        return False


def infer(content, seed, limit=60, cache=False, grammar=None):
    payload = dict(messages=[dict(role='user', content=content)], temperature=0,
                   seed=seed, max_tokens=limit, cache_prompt=cache,
                   chat_template_kwargs={'enable_thinking': False})
    if grammar:
        payload['grammar'] = grammar
    req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',
                                 json.dumps(payload).encode(), {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=90) as response:
        data = json.load(response)
    u = data['usage']
    assert u['total_tokens'] == u['prompt_tokens'] + u['completion_tokens']
    return data['choices'][0]['message']['content'].strip(), dict(
        tokens=u['total_tokens'], output=u['completion_tokens'], calls=1,
        cached=u.get('prompt_tokens_details', {}).get('cached_tokens', 0))


def code(i, s):
    a, b = i + 2, 11 - i
    noise = ''.join(f'def legacy_{j}(x): return x + {j}\n' for j in range(20))
    fn = 'def cost(x): return x\n'
    base = noise + fn
    version = base + f'RATE={a}\nFEE={b}\n'
    source = fn if '04' in s else base
    if '09' in s:
        source += 'NEW LINES:\n' + version[len(base):]
    else:
        source += 'CURRENT:\n' + (version[len(noise):] if '04' in s else version)
    patch = '18' in s
    task = 'Only output the replacement arithmetic expression in x.' if patch else 'Only output def cost(x): return ... as Python.'
    answer, m = infer(source + 'Repair cost: multiply x by current RATE then add FEE. Inline integer constants. No markdown. ' + task, i)
    return m, grade(answer, patch, a, b)


def logs(i, s):
    noise = ''.join(f'test worker_{n} ... ok\n' for n in range(140))
    marker = ['error', 'warning', 'Mismatch', 'Check'][i % 4]
    target = str(4729 + 31*i)
    raw = noise[:200*i] + f'\n{marker}: ticket {target}\n' + noise[200*i:]
    copies = [raw, raw, raw.replace(target, str(int(target)+4))]
    for policy in s:
        if policy == '16':
            seen = set()
            for j, text in enumerate(copies):
                key = hashlib.sha256(text.encode()).digest()
                if key in seen:
                    copies[j] = 'unchanged'
                seen.add(key)
        else:
            copies = [transform(t, policy) for t in copies]
    answer, m = infer('\n'.join(copies) + '\nOnly print the last ticket number.', i, 10)
    m['lost'] = int(str(int(target)+4) not in copies[-1])
    return m, answer == str(int(target)+4)


def history(i, s):
    ticket = str(7183 + i*19)
    tools = ['Old tool: ticket ' + ticket + '\n' + 'progress completed\n'*110, 'Old tool: ' + 'OK\n'*90]
    rules = ['Accounting: retain original ticket.', 'Travel: check railway timetable.'] + [f'Project {n}: ask staff {n}.' for n in range(25)]
    for policy in s:
        if policy == '03':
            tools = ['[masked]' if t.startswith('Old tool:') else t for t in tools]
        if policy == '12':
            tools = [line for t in tools for line in t.splitlines() if 'ticket ' in line]
        if policy == '07':
            rules = rules[:1]
    answer, m = infer('\n'.join(rules + tools) + '\nAccounting: output original ticket digits only or UNKNOWN.', i, 10)
    return m, answer == ticket


def connector(i, s):
    records = [dict(id=j, city='Lima', owner='Example', value=j*13+i, status='open', notes='mock data') for j in range(30)]
    if '14' in s:
        records = [{k:r[k] for k in ('id', 'value')} for r in records]
    if 'local' in s:
        records = [r for r in records if r['id'] == i+11]
    answer, m = infer(json.dumps(records) + f'\nGive value of id {i+11}. Digits only.', i, 10)
    return m, answer == str(13*(i+11)+i)


def stacks(ids):
    result = [[], *[[k] for k in ids]]
    for order in (ids, ids[::-1]):
        result.extend(order[:n] for n in range(2, len(ids)+1))
    return result


def run(fn, variants, model, cases=8):
    schedule = [(i,s) for i in range(cases) for s in variants]
    random.Random(109).shuffle(schedule)
    name = fn.__name__ + '-' + model
    ROOT.mkdir(exist_ok=True)
    with (ROOT / (name+'.jsonl')).open('x', newline='\n') as out:
        for i,s in schedule:
            start = time.perf_counter()
            m, passed = fn(i,s)
            m.update(ms=round((time.perf_counter()-start)*1000, 3), passed=int(passed))
            print(json.dumps(dict(cohort=name, case=str(i), stack=s, metrics=m)), file=out, flush=True)
    print(name, len(schedule), flush=True)


if __name__ == '__main__':
    infer('Reply OK', 1)
    for fn, ids in [(code, ['04','09','18']), (logs, ['01','06','16']),
                    (history, ['03','12','07']), (connector, ['14','local'])]:
        run(fn, stacks(ids), sys.argv[1])
