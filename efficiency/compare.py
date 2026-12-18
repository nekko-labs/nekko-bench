"""Paired, ordered ablations. Positive means more of the metric, not better."""
import json
import math
import re
import sys
from statistics import fmean


def compare(rows):
    groups = {}
    columns = cohort = None
    for row in rows:
        key = row['case']
        stack = tuple(row['stack'])
        metrics = row['metrics']
        if not isinstance(key, str) or not key or not isinstance(row['stack'], list):
            raise ValueError('invalid case or stack')
        if len(set(stack)) != len(stack) or not all(re.fullmatch(r'[A-Za-z0-9_-]+', s) for s in stack):
            raise ValueError('invalid technique')
        if not row['cohort'] or row['cohort'] != (cohort or row['cohort']):
            raise ValueError('mixed cohorts')
        cohort = row['cohort']
        if not metrics or (columns and columns != set(metrics)):
            raise ValueError('metric mismatch')
        columns = set(metrics)
        for name, value in metrics.items():
            if not re.fullmatch(r'[a-z][a-z0-9_]*', name) or type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError('invalid metric')
            if name in ('passed', 'reliable') and value not in (0, 1):
                raise ValueError('expected binary outcome')
        group = groups.setdefault(stack, {})
        if key in group:
            raise ValueError('duplicate case')
        group[key] = metrics
    if not groups.get(()) or len(groups) < 2:
        raise ValueError('need baseline and treatment')
    for stack, group in groups.items():
        if group.keys() != groups[()].keys():
            raise ValueError('unpaired cases')
        if stack and (stack[:-1] not in groups or stack[-1:] not in groups):
            raise ValueError('missing prefix or standalone')
    for metric in sorted(columns):
        means = {s: fmean(m[metric] for m in g.values()) for s, g in groups.items()}
        for s in sorted(groups, key=lambda x: (len(x), x)):
            delta = means[s] - means[()]
            marginal = means[s] - means[s[:-1]]
            interaction = marginal - (means[s[-1:]] - means[()])
            yield metric, '+'.join(s) or '(none)', means[s], delta, marginal, interaction


def report(rows):
    results = list(compare(rows))
    print('Paired cases:', sum(not row['stack'] for row in rows))
    print('|Metric|Stack|Mean|vs none|vs prefix|Interaction|Relative mean|')
    print('|---|---|---:|---:|---:|---:|---|')
    for metric, name, mean, delta, marginal, interaction in results:
        scale = max(r[2] for r in results if r[0] == metric) or 1
        bar = '=' * round(mean / scale * 20)
        print(f'|{metric}|{name}|{mean:.6g}|{delta:+.6g}|{marginal:+.6g}|{interaction:+.6g}|`{bar}`|')


if __name__ == '__main__':
    with open(sys.argv[1], encoding='utf-8') as source:
        report([json.loads(line) for line in source if line.strip()])
