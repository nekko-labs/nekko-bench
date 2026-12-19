import json
import subprocess
import sys
from pathlib import Path
from statistics import mean
from workflow_control import cases, measure

ROOT = Path(__file__).parent
NAMES = ['baseline-v1', 'recommended', 'failures-v1']


def compare(executable):
    prompts = list(cases())
    jobs = [(i, name) for i in range(len(prompts)) for name in NAMES[i%3:]+NAMES[:i%3]]
    lines = [json.dumps(f'@workflow {name}\n{prompts[i][0]}') for i,name in jobs]
    data = subprocess.run([executable], input='\n'.join(lines)+'\n', text=True, capture_output=True, check=True)
    measure(0,'Reply OK','OK')
    for (i,name), wire in zip(jobs, data.stdout.splitlines(), strict=True):
        r = json.loads(wire)
        text, truth = prompts[i]
        assert not r['tools'] and len(r['messages'])==1 and r['messages'][0]['role']=='user'
        assert bool(r['system']) == (name=='recommended')
        if name=='baseline-v1':
            assert r['messages']==[dict(role='user',content=text)] and not r['cache']
        yield dict(policy=name,**measure(i,r['messages'][0]['content'],truth,r['system']))


if __name__=='__main__':
    if len(sys.argv)>1:
        rows = list(compare(sys.argv[1]))
        with (ROOT/'workflow-pairs.jsonl').open('x',newline='\n') as out:
            for row in rows:
                print(json.dumps(row),file=out)
    pairs = list(map(json.loads,(ROOT/'workflow-pairs.jsonl').read_text().splitlines()))
    for name in ['direct']+NAMES:
        group = (list(map(json.loads,(ROOT/'direct-v1.jsonl').read_text().splitlines())) if name=='direct'
                 else [r for r in pairs if r['policy']==name])
        print(name,len(group),sum(r['passed'] for r in group),*[round(mean(r[k] for r in group),1) for k in ('tokens','ms')])
