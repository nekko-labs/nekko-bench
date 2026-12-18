"""Exchange fixture for opt-in external retrieval tests. No network access."""
import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from autonomy import DOCS, cases, lookup


INTENT = [
    ('is_url','Which helper checks whether a source is a web address?'),
    ('_is_str','Reject a whitespace only string'),
    ('check_reply','Dispatch the scoring rule for an answer'),
    ('html_complete','Check that a webpage answer has the closing tag'),
    ('rename_correct','Compare a fenced code response against the expected edit'),
    ('builtin','List the bundled files without extensions'),
    ('_parse','Turn raw bytes into a JSON dictionary'),
    ('load_prompts','Read a prompt collection with a digest and origin'),
    ('_fetch','Download a remote resource as bytes'),
    ('expand_group','Convert a group into individual examples'),
]


def pairs(intent):
    return INTENT if intent else [(name,q) for name,q,_ in cases()]


def fixture(intent=False):
    return dict(documents=[dict(id=k,text=v) for k,v in DOCS.items()],
                queries=[dict(id=i,text=q) for i,(_,q) in enumerate(pairs(intent))])


def score(rows,intent=False):
    truth = [name for name,_ in pairs(intent)]
    if sorted(r['id'] for r in rows) != list(range(len(truth))):
        raise ValueError('need one result per query')
    if any(r['hit'] not in DOCS and r['hit'] is not None for r in rows):
        raise ValueError('unknown document')
    times = sorted(r['ns'] for r in rows)
    if any(type(t) is not int or t<0 for t in times):
        raise ValueError('expected integer nanoseconds')
    return dict(correct=sum(r['hit']==truth[r['id']] for r in rows), count=len(rows),
                median_ns=median(times),p95_ns=times[(95*len(times)-1)//100])


def local(exact=False,intent=False):
    for q in fixture(intent)['queries']:
        start = perf_counter_ns()
        if exact:
            key = q['text'].partition('(')[0]
            hit = key if key in DOCS else None
        else:
            hit,_ = lookup(q['text'])
        yield dict(id=q['id'],hit=hit,ns=perf_counter_ns()-start)


if __name__ == '__main__':
    use_intent = '--intent' in sys.argv
    if sys.argv[1]=='export':
        print(json.dumps(fixture(use_intent)))
    elif sys.argv[1] in ('local','exact'):
        for row in local(sys.argv[1]=='exact',use_intent):
            print(json.dumps(row))
    else:
        print(score(list(map(json.loads,Path(sys.argv[1]).read_text().splitlines())),use_intent))
