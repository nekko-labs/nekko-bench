"""Measure in-memory counter collection on recorded rows, not inference."""
import json
from campaign import ROOT, run, stacks

DATA = [json.loads(l)['metrics'] for p in sorted(ROOT.glob('*-q[34].jsonl')) for l in p.read_text().splitlines()]


def observer(i,s):
    sample = DATA[i::10]
    expected = sum(r['tokens'] for r in sample)
    total = 0
    for _ in range(100):
        counters = {}
        total = 0
        for r in sample:
            total += r['tokens']
            if '20' in s:
                for k,v in r.items():
                    counters[k] = counters.get(k,0) + v
    return dict(rows=len(sample)), total == expected and counters.get('tokens', total) == expected


if __name__ == '__main__':
    run(observer, [[],['20']], 'cpu', 10)
