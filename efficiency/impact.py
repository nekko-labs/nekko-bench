"""Paired local impact study. Only synthetic text, no tools or generated code execution."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import statistics as stats
import time
import urllib.request

from optimized_trials import system

ROOT = Path(__file__).parent
ARMS = ('raw', 'full', 'optimized', 'focused')


def cases():
    for i in range(8):
        code = f'R{427+i*13}'
        owner = ['Blue','Red','Gold','Green'][i%4]
        lines = [f'test_{n}: ok' for n in range(80)]
        lines[(19*i+7)%80] = f'build failed: {code}; team: {owner}'
        yield ('incident', 'Report the failed build only. Use exactly two lines: Code: <code> then Team: <team>.',
               lines, f'Code: {code}\nTeam: {owner}')
        yield ('summary', 'Summarize in two bullets in this order: - Owner: <name> then - Due: <day>. No other text.',
               [f'Due: Friday. Owner: {owner}. Status: queued.',f'Correction: due day is day{i+2}.'],
               f'- Owner: {owner}\n- Due: day{i+2}')
        yield ('copy', 'Copy every line exactly without commentary or markdown.',
               [f'item_{j}: {j+i}' for j in range(10)], '\n'.join(f'item_{j}: {j+i}' for j in range(10)))


def jobs():
    for n, case in enumerate(cases()):
        k = n % len(ARMS)
        for arm in ARMS[k:]+ARMS[:k]:
            yield n, arm, case


def grade(text, truth):
    lines = text.strip().splitlines()
    expected = truth.splitlines()
    labels = [s.split(':')[0]+':' for s in expected]
    structure = len(lines)==len(expected) and all(s.startswith(k) for s,k in zip(lines,labels))
    facts = all(re.search(r'(?<!\w)'+re.escape(s.split(': ')[1])+r'(?!\w)',text) for s in expected)
    return text.strip()==truth, structure, facts, [line.rstrip() for line in lines]==expected


def request(case, arm, prompts, seed):
    start = time.perf_counter()
    family, task, lines, _ = case
    if arm=='focused' and family=='incident':
        lines = [s for s in lines if not re.fullmatch(r'test_\d+: ok',s)]
    messages = [dict(role='user', content='\n'.join([task,*lines]))]
    if prompts[arm]:
        messages.insert(0,dict(role='system',content=prompts[arm]))
    body = dict(messages=messages, seed=seed, temperature=0, max_tokens=128, cache_prompt=False,
                chat_template_kwargs=dict(enable_thinking=False))
    req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',json.dumps(body).encode(),
                                 {'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=90) as response:
        data = json.load(response)
    ms = round(1000*(time.perf_counter()-start),2)
    u, t, c = data['usage'], data['timings'], data['choices'][0]
    return dict(case=seed, arm=arm, family=family, answer=c['message']['content'], stop=c['finish_reason'],
                ms=ms, input=u['prompt_tokens'], output=u['completion_tokens'], tokens=u['total_tokens'],
                prefill_ms=t['prompt_ms'], decode_ms=t['predicted_ms'], decoded=t['predicted_n'])


def run(exe, path):
    full = system(exe, [], '1302545eca229f9349cb983d4bf90a683da915560085380f39aee48a9cefc472')
    fast = system(exe, ['--optimized'], '5a24ebbf126757a1b1d3a4a5eb24fa45729618344a37c8b54d80f9cd1949ee53')
    prompts = dict(raw='', full=full, optimized=fast, focused=fast)
    request(next(cases()), 'raw', prompts, 99)
    with path.open('x', encoding='utf8', newline='\n') as out:
        for i, arm, case in jobs():
            print(json.dumps(request(case,arm,prompts,i)),file=out,flush=True)


def read(path):
    return list(map(json.loads,path.read_text(encoding='utf8').splitlines()))


def ratio(num, den):
    return round(num/den,2) if den else 'n/a'


def summarize(rows):
    groups = {a:[] for a in ARMS}
    for r,(i,a,case) in zip(rows,jobs(),strict=True):
        if (r['case'],r['arm'],r['family'])!=(i,a,case[0]) or r['tokens']!=r['input']+r['output']:
            raise ValueError('invalid pairing or usage')
        if not all(math.isfinite(r[k]) and r[k]>=0 for k in ('ms','input','output','prefill_ms','decode_ms','decoded')):
            raise ValueError('invalid measurement')
        groups[a].append(r)
    for arm,g in groups.items():
        n=len(g)
        grades=[grade(r['answer'],c[3]) for r,c in zip(g,cases(),strict=True)]
        exact,layout,facts,normalized=map(sum,zip(*grades))
        total=lambda k: sum(r[k] for r in g)
        yield [arm,n,exact,layout,facts,sum(r['stop']=='length' for r in g),
               *[ratio(total(k),n) for k in ('input','output','ms','prefill_ms')],
               sorted(r['ms'] for r in g)[math.ceil(.95*n)-1],ratio(total('decoded')*1000,total('decode_ms')),
               ratio(total('tokens'),exact),ratio(total('ms'),exact),normalized]


def routing():
    # Same 48 named lookup cases. Decide before seeing any target answer or outcome.
    pairs=[]
    for m in ('q3','q4'):
        rows=[r for r in read(ROOT/f'studies/decision/fresh-{m}.jsonl') if r['stack']==['index'] and r['method']=='named']
        indexed={r['case']:r for r in rows}
        if len(rows)!=48 or len(indexed)!=48:
            raise ValueError('missing or duplicate case')
        pairs.append(indexed)
    q3,q4=pairs
    if q3.keys()!=q4.keys() or any(q3[k]['hit']!=q4[k]['hit'] for k in q3):
        raise ValueError('unmatched routing controls')
    for label,route in [('Q3',lambda _:False),('Q4',lambda _:True),
                        ('Q4 for dispatch',lambda name:name=='check_reply')]:
        chosen=[int(route(q3[k]['hit'])) for k in q3]
        g=[pairs[m][k]['metrics'] for m,k in zip(chosen,q3)]
        yield [label,len(g),sum(chosen),sum(r['passed'] for r in g),
               *[round(stats.mean(r[k] for r in g),2) for k in ('tokens','ms','calls')]]


def repairs():
    rows=read(ROOT/'optimized-trials.jsonl')
    for arm in ('full','optimized','references','retry'):
        g=[r for r in rows if r['policy']==arm]
        if Counter(r['i'] for r in g)!=Counter({i:2 for i in range(8)}):
            raise ValueError('invalid repair set')
        wins=sum(not r['failed'] for r in g)
        steps=[s for r in g for s in r['trace']]
        yield [arm,wins,len(steps),sum(len(r['trace'])>2 for r in g),
               sum(len(r['trace'])>2 and r['trace'][1]['action']=='edited' for r in g),
               sum(s['action']=='denied' for s in steps),
               sum(r['trace'][-1]['action']=='edited' for r in g),
               ratio(sum(s['tokens'] for s in steps),wins),ratio(sum(r['ms'] for r in g),wins)]


def table(headers,rows):
    yield '|'+headers+'|'
    yield '|'+ '---|'*(headers.count('|')+1)
    for row in rows:
        yield '|'+ '|'.join(map(str,row))+'|'


def report(rows):
    summary=list(summarize(rows))
    yield '# Optimization measurements'
    yield '\n[Methods, scope and contributor guide](impact.md)\n'
    yield from table('Policy|N|Exact|Layout|Values|Capped|Input|Output|ms|Prefill ms|p95 ms|Decode tok/s|Tokens/exact|ms/exact|Line-trimmed',summary)
    for index,title in [(7,'Mean input tokens'),(9,'Mean request ms')]:
        yield '\n## '+title+'\n\n~~~text'
        scale=max(r[index] for r in summary)
        for r in summary:
            yield f'{r[0]:10} '+('#'*round(36*r[index]/scale))+f' {r[index]}'
        yield '~~~'
    yield '\n## Exact answers by task\n'
    yield from table('Task|'+ '|'.join(ARMS),([family,*[sum(grade(r['answer'],c[3])[0] for r,(_,a,c) in zip(rows,jobs()) if a==arm and c[0]==family) for arm in ARMS]] for family in ('incident','summary','copy')))
    yield '\n## Offline routing replay\n'
    yield from table('Selection|Cases|Q4 cases|Correct|Tokens|ms|Calls',routing())
    yield '\n## Bounded edits replay (16 attempts per policy)\n'
    yield from table('Policy|Pass|Calls|Third calls|Feedback retries|Denied|Finished with edit|Tokens/pass|ms/pass',repairs())


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--capture')
    p.add_argument('--rows',type=Path,default=ROOT/'impact.jsonl')
    args=p.parse_args()
    if args.capture:
        run(args.capture,args.rows)
    print('\n'.join(report(read(args.rows))))
