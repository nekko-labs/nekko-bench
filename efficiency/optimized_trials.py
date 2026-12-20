"""Matched controls for Agent #5440; uses the original source and edit gate."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import bounded_edits as b

OUT = Path(__file__).with_name('optimized-trials.jsonl')
ARMS = ['full','optimized','references','retry']


def system(exe, flags, digest):
    data = json.loads(subprocess.check_output([exe, *flags], input=json.dumps('probe')+'\n', encoding='utf8'))
    assert hashlib.sha256(data['system'].encode()).hexdigest() == digest
    return data['system']


def schedule():
    for i, policy, seed in b.jobs():
        yield i, ARMS[b.POLICIES.index(policy)], seed


def run(exe):
    full = system(exe, [], '1302545eca229f9349cb983d4bf90a683da915560085380f39aee48a9cefc472')
    fast = system(exe, ['--optimized'], '5a24ebbf126757a1b1d3a4a5eb24fa45729618344a37c8b54d80f9cd1949ee53')
    b.trial(0, 'optimized', fast, 99)
    with OUT.open('x', newline='\n') as f:
        for i, p, seed in schedule():
            row = b.trial(i,p,full if p=='full' else fast,seed,callers=p=='references',retry=p=='retry')
            print(json.dumps(row),file=f,flush=True)


def audit(rows):
    for row, (i,p,seed) in zip(rows,schedule(),strict=True):
        assert (row['i'],row['policy'],row['seed']) == (i,p,seed)
        with tempfile.TemporaryDirectory() as d:
            w = b.Workspace(d,i)
            edits = 0
            for step in row['trace']:
                assert step['tokens'] > 0
                if step['action']=='read':
                    w.tool('inspect',dict(path=b.FILE),False)
                elif step['action']=='edited':
                    if edits:
                        assert p=='retry' and edits==1 and not all(ok for _,ok in b.checks(w.path))
                    edits += 1
                    token = sorted(w.options)[step['choice']]
                    assert w.tool('edit',dict(path=b.FILE,replacement=token),False)=='edited'
            assert row['failed']==sum(not ok for _,ok in b.checks(w.path))
            assert row['choice']==sorted(w.options).index(w.current)
    for p in ARMS:
        g = [x for x in rows if x['policy']==p]
        wins = sum(not x['failed'] for x in g)
        tok = sum(t['tokens'] for x in g for t in x['trace'])
        ms = sum(x['ms'] for x in g)
        print(p,wins,len(g),*[round(n/d,2) if d else None for d in (len(g),wins) for n in (tok,ms)])


if __name__=='__main__':
    if len(sys.argv)==2:
        run(sys.argv[1])
    audit(list(map(json.loads,OUT.read_text().splitlines())))
