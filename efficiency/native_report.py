import json
from pathlib import Path
from statistics import mean
from compare import compare


def report(path):
    rows = list(map(json.loads,path.read_text().splitlines()))
    list(compare(rows))
    for name in ['all'] + sorted({r['case'].split('-')[0] for r in rows}):
        subset = [r for r in rows if name == 'all' or r['case'].startswith(name+'-')]
        base = {r['case']:r['metrics']['passed'] for r in subset if not r['stack']}
        for stack in ([],['symbol'],['deps']):
            arm = [r for r in subset if r['stack']==stack]
            effects = [r['metrics']['passed'] - base[r['case']] for r in arm]
            values = [f"{mean(r['metrics'][m] for r in arm):.1f}" for m in ['tokens','ms']]
            hits = sum(r['metrics']['passed'] for r in arm)
            print(f"|{name}|{''.join(stack) or 'file'}|{hits}/{len(arm)}|{effects.count(1)}|{effects.count(-1)}|{'|'.join(values)}|")


if __name__ == '__main__':
    for model in ['q3','q4']:
        print(f'## {model}\n\n|Function|Scope|Correct|Gained|Lost|Tokens|ms|\n|---|---|---:|---:|---:|---:|---:|')
        report(Path(__file__).with_name(f'native-{model}.jsonl'))
        print()
