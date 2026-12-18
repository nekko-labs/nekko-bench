"""Local retrieval only. Starts no services and sends only public fixtures to loopback."""
import json
import math
import subprocess
import sys
import time
import urllib.request
from autonomy import DOCS, lookup
from retrieval_eval import pairs


def embed(text):
    request = urllib.request.Request('http://127.0.0.1:19865/v1/embeddings',
        json.dumps({'input':text}).encode(), {'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=60) as response:
        vector = json.load(response)['data'][0]['embedding']
    norm = math.sqrt(sum(x*x for x in vector))
    return [x/norm for x in vector]


def exchange(proc, **data):
    print(json.dumps(data),file=proc.stdin,flush=True)
    return json.loads(proc.stdout.readline())


def measure(proc):
    begin = time.perf_counter_ns()
    vectors = {}
    for key,body in DOCS.items():
        v = embed('search_document: '+key+'\n'+body)
        vectors[key]=v
        assert exchange(proc,id=key,text=body,vector=v)
    build = time.perf_counter_ns()-begin
    for intent in (False,True):
        for i,(expected,q) in enumerate(pairs(intent)):
            start = time.perf_counter_ns()
            hit = lookup(q)[0]
            fts = time.perf_counter_ns()-start
            start = time.perf_counter_ns()
            lexical = exchange(proc,query=q)
            lex = time.perf_counter_ns()-start
            start = time.perf_counter_ns()
            exact = exchange(proc,query=q,exact=True)
            fast = time.perf_counter_ns()-start
            start = time.perf_counter_ns()
            v = embed('search_query: '+q)
            encoding = time.perf_counter_ns()-start
            start = time.perf_counter_ns()
            dense = sorted(vectors,key=lambda k:-sum(x*y for x,y in zip(v,vectors[k])))[:3]
            dense_ns = time.perf_counter_ns()-start+encoding
            start = time.perf_counter_ns()
            hybrid = [exact] if exact else exchange(proc,query=q,vector=v)
            total = fast if exact else fast+encoding+time.perf_counter_ns()-start
            yield dict(intent=intent,id=i,expected=expected,fts=hit,exact=exact,lexical=lexical,
                       hybrid=hybrid,dense=dense,ns=dict(build=build,fts=fts,lexical=lex,exact=fast,
                       dense=dense_ns,hybrid=total,encoding=encoding))


if __name__=='__main__':
    with subprocess.Popen([sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as proc:
        try:
            for row in measure(proc):
                print(json.dumps(row),flush=True)
        finally:
            proc.stdin.close()
