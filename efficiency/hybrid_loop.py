"""Replay precomputed retrieval results; report retrieval time separately."""
import json
import random
import sys
import subprocess
from pathlib import Path
from autonomy import DOCS, run, infer, receive, send, cases
from retrieval_eval import pairs


def jobs(model):
    arms = [('fts',['index']), ('hybrid',['index']), ('dense',['index'])]
    if model=='q3':
        arms.append(('forced',['forced']))
    else:
        arms.extend([('fts_choice',['index','choice']), ('hybrid_choice',['index','choice'])])
    rows = list(map(json.loads,Path(__file__).with_name('hybrid.jsonl').read_text().splitlines()))
    intent = {n:q for n,q in pairs(True)}
    schedule = []
    for i,(n,t,truth) in enumerate(cases()):
        for method,arm in arms:
            for mode,query in [('named',t), ('intent',intent[n])]:
                target = next(r for r in rows if r['intent']==(mode=='intent') and
                              pairs(r['intent'])[r['id']][1]==query)
                key = method.split('_')[0]
                if key=='forced':
                    if mode=='intent':
                        continue
                    hit = ''
                else:
                    hit = target[key] if key=='fts' else target[key][0]
                schedule.append((method,mode,hit,(i,arm,n,t,truth)))
    random.Random(5298).shuffle(schedule)
    return schedule


if __name__=='__main__':
    model = sys.argv[2]
    infer('Reply OK',0)
    with subprocess.Popen([sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8') as proc:
        try:
            for method,mode,hit,job in jobs(model):
                row = run(proc,job,model,lambda _: (hit,DOCS[hit]))
                row.update(method=method, mode=mode, cohort='hybrid-'+model)
                print(json.dumps(row),flush=True)
            assert receive(proc)['ready']
            send(proc,None)
        finally:
            if proc.poll() is None and sys.exc_info()[0]:
                proc.kill()
