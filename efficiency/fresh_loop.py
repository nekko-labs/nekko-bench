import json
import random
import subprocess
import sys
from fresh import ROOT
from autonomy import DOCS, cases, infer, receive, run, send


def schedule():
    hits = list(map(json.loads,(ROOT/'fresh.jsonl').read_text().splitlines()))
    result = []
    for i,(name,call,truth) in enumerate(cases()):
        row = [r for r in hits if r['target']==name][i%3]
        for method in ('fts','dense','named'):
            for optional in (False,True):
                key = name if method=='named' else row[method]
                arm = ['index','choice'] if optional else ['index']
                result.append((method,key,(i,arm,name,call,truth)))
    random.Random(92).shuffle(result)
    return result


if __name__=='__main__':
    model = sys.argv[2]
    infer('Reply OK',0)
    with subprocess.Popen([sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc, (ROOT/f'fresh-{model}.jsonl').open('x',newline='\n') as out:
        try:
            for method,key,job in schedule():
                row = run(proc,job,model,lambda _: (key,DOCS[key]))
                row.update(method=method,cohort='fresh-'+model)
                print(json.dumps(row),file=out,flush=True)
            if not receive(proc)['ready']:
                raise RuntimeError('bridge not ready')
            send(proc,None)
        finally:
            if proc.poll() is None and sys.exc_info()[0]:
                proc.kill()
