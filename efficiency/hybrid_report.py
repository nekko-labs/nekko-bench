"""Paired outcomes against the previous Qwen4 policy, within each query mode."""
import json
from pathlib import Path
from statistics import mean


def summarize(rows):
    for mode in ('named', 'intent'):
        groups = {}
        for row in rows:
            if row['mode'] != mode:
                continue
            group = groups.setdefault(row['method'], {})
            if row['case'] in group:
                raise ValueError('duplicate case')
            group[row['case']] = row['metrics']
        baseline = groups['fts_choice']
        if set(baseline) != set(map(str, range(48))):
            raise ValueError('incomplete baseline')
        for method in ('fts', 'dense', 'hybrid', 'fts_choice', 'hybrid_choice'):
            group = groups[method]
            if group.keys() != baseline.keys():
                raise ValueError('unpaired cases')
            delta = [r['passed'] - baseline[i]['passed'] for i, r in group.items()]
            totals = [sum(r[k] for r in group.values()) for k in ('passed', 'reads')]
            means = [f'{mean(r[k] for r in group.values()):.1f}' for k in ('tokens', 'ms')]
            yield (mode, method, *totals, delta.count(1), delta.count(-1), *means)


if __name__ == '__main__':
    data = Path(__file__).with_name('hybrid-q4.jsonl').read_text().splitlines()
    for result in summarize(list(map(json.loads, data))):
        print('|' + '|'.join(map(str, result)) + '|')
