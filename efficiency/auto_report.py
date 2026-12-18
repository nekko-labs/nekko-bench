import json
from pathlib import Path
from statistics import mean
from autonomy import ARMS, READS
from compare import compare


def report(model):
    rows = list(map(json.loads,Path(__file__).with_name(f'auto-{model}.jsonl').read_text().splitlines()))
    list(compare(rows))
    for supplied in (False,True):
        subset = [r for r in rows if (int(r['case'])>=48)==supplied]
        base = {r['case']:r['metrics']['passed'] for r in subset if not r['stack']}
        for arm in ARMS:
            group = [r for r in subset if r['stack']==arm]
            scores = [r['metrics']['passed'] for r in group]
            delta = [r['metrics']['passed']-base[r['case']] for r in group]
            reads = [sum(r['first']==k for r in group) for k in READS]
            skipped = sum(not r['metrics']['reads'] and not r['metrics']['passed'] for r in group)
            means = [round(mean(r['metrics'][k] for r in group),1) for k in ('tokens','ms')]
            print('|'+ '|'.join(map(str,[model,'supplied' if supplied else 'standard','+'.join(arm) or 'none',sum(scores),*reads,skipped,delta.count(1),delta.count(-1),*means]))+'|')


if __name__=='__main__':
    for model in ('q3','q4'):
        report(model)
