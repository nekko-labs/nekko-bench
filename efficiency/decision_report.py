from collections import defaultdict
from statistics import mean
import json
from fresh import ROOT


def load(key):
    return list(map(json.loads,(ROOT/(key+'.jsonl')).read_text().splitlines()))


def table():
    lines=['# Decision study: measured means', '', 'Calls include first response. Timing includes Python, HTTP and grading but excludes retrieval build and lookup. Decode rate is mean server-reported generated tokens/s, only on decoding tasks.','',
           '|Model|Task|Policy|Passed|Tokens|Calls|ms|tok/s|','|---|---|---|---:|---:|---:|---:|---:|']
    for model in ('q3','q4'):
        groups=defaultdict(list)
        for r in load('fresh-'+model):
            key=r['method'] + ('+choice' if 'choice' in r['stack'] else '')
            groups['retrieve',key].append(r['metrics'])
        for r in load('controls-'+model):
            groups[r['kind'],r['flags']].append(r)
        for suffix in ('','-ngram'):
            for r in load('decode-'+model+suffix):
                groups['copy' if r['i']%2 else 'generate',suffix[1:] or 'direct'].append(dict(r,calls=1))
        for (task,policy),rs in sorted(groups.items()):
            hits=sum(r['passed'] for r in rs)
            values=[f'{mean(r[k] for r in rs):.1f}' if k in rs[0] else '-' for k in ('tokens','calls','ms','rate')]
            lines.append('|'+ '|'.join([model,task,policy,f'{hits}/{len(rs)}',*values])+'|')
    return '\n'.join(lines)+'\n'


if __name__=='__main__':
    (ROOT/'tables.md').write_text(table(),newline='\n')
