import json
import sqlite3
import time
from campaign import ROOT, run, stacks


DOCS = [f'record ticket{i} detail' for i in range(5000)]
INDEX = sqlite3.connect(':memory:')
INDEX.execute('CREATE VIRTUAL TABLE docs USING fts5(body)')
INDEX.executemany('INSERT INTO docs VALUES (?)', ((x,) for x in DOCS))


def lookup(i,s):
    needle = f'ticket{4999-i}'
    begin = time.perf_counter_ns()
    if '10' in s:
        hit = INDEX.execute('SELECT body FROM docs WHERE docs MATCH ?', (needle,)).fetchone()[0]
    else:
        hit = next(x for x in DOCS if needle in x.split())
    elapsed = time.perf_counter_ns()-begin
    payload = hit if '02' in s else '\n'.join(DOCS)
    return dict(bytes=len(payload), ns=elapsed), hit == DOCS[4999-i]


def routing():
    rows = []
    for family in ('code','connector','logs','history','probes','retry','prefix'):
        data = []
        for model in ('q3','q4'):
            records = map(json.loads, (ROOT / f'{family}-{model}.jsonl').read_text().splitlines())
            data.append({r['case']:r['metrics'] for r in records if not r['stack']})
        for i in range(4,8):
            def score(m):
                return sum(data[m][str(j)]['passed'] for j in range(4))
            chosen = int(score(1) > score(0))
            for s, m in [([],0), (['q4'],1), (['22'],chosen)]:
                metric = dict(data[m][str(i)])
                metric['regret'] = max(d[str(i)]['passed'] for d in data)-metric['passed']
                rows.append(dict(case=f'{family}{i}', stack=s, cohort='routing', metrics=metric))
    for row in rows:
        row['metrics'].pop('second_cached',None)
        row['metrics'].pop('lost',None)
    return rows


if __name__ == '__main__':
    run(lookup, stacks(['02','10']), 'cpu', 30)
    with (ROOT / 'routing.jsonl').open('x', newline='\n') as out:
        for row in routing():
            print(json.dumps(row), file=out)
