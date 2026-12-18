"""One optional read through the pinned native bridge. No remote data."""
import ast
import json
import random
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

from native import SCRIPTS, cases, infer, receive, select, send

SOURCE = (SCRIPTS/'promptsets.py').read_text(encoding='utf-8')
DOCS = {n.name: select(SOURCE,n.name,True) for n in ast.parse(SOURCE).body
        if isinstance(n,ast.FunctionDef)}
INDEX = sqlite3.connect(':memory:')
INDEX.execute('create virtual table docs using fts5(name, body)')
INDEX.executemany('insert into docs values (?,?)', DOCS.items())
ARMS = [[], ['forced'], ['choice'], ['index'], ['index','choice']]
ANSWERS = ['True','False','None']
READS = ['FILE','SYMBOL','DEPS']


def lookup(task):
    terms = dict.fromkeys(re.findall('[a-zA-Z_][a-zA-Z_0-9]*',task))
    query = ' OR '.join(json.dumps(t) for t in terms)
    return INDEX.execute('select name,body from docs where docs match ? '
                         'order by bm25(docs,10,1),name limit 1',(query,)).fetchone()


def jobs():
    items = list(cases())
    items += [items[i] for i in (0,5,9,15,16,20,24,27,32,35,40,47)]
    result = [(i,arm,*item) for i,item in enumerate(items) for arm in ARMS]
    random.Random(58).shuffle(result)
    return result


def predict(prompt,options,i):
    grammar = 'root ::= ' + ' | '.join(map(json.dumps,options))
    answer, usage = infer(prompt,i,16,grammar=grammar)
    assert answer in options
    return answer,usage['tokens']


def run(proc,job,model,retrieve=lookup):
    i,arm,name,task,truth = job
    assert receive(proc)['ready']
    start = time.perf_counter()
    supplied = i >= 48
    context = DOCS[name] if supplied else ''
    hit = ''
    if 'index' in arm and not supplied:
        hit,context = retrieve(task)
    query = f'Predict {task}. Return True, False or None.'
    prompt = (context+'\n' if context else '') + query
    options = ANSWERS
    if 'choice' in arm or 'forced' in arm:
        prompt += (' If you need source before answering, choose FILE for the whole file, '
                   'SYMBOL for the function or DEPS for the function and its direct definitions.')
        options = ['DEPS'] if 'forced' in arm else ANSWERS + READS
    send(proc,prompt)
    user, = receive(proc)['messages']
    assert user['content']==prompt
    first,tokens = predict(prompt,options,i)
    read = first in READS
    send(proc,'READ' if read else first)
    second = 0
    answer = first
    if read:
        call = receive(proc)['call']
        assert call['name']=='read_file' and call['input']=={'path':'promptsets.py'}
        result = SOURCE if first=='FILE' else select(SOURCE,name,first=='DEPS')
        send(proc,result)
        messages = receive(proc)['messages']
        assert messages[-1]['toolResult']['output']==result
        answer, second = predict(prompt+'\n'+first+'\n'+result+'\n'+query,ANSWERS,i)
        send(proc,answer)
    assert receive(proc)['final']==answer
    return dict(cohort='autonomy-'+model,case=str(i),stack=arm,first=first,answer=answer,
                hit=hit,initial=tokens,followup=second,metrics=dict(passed=int(answer==truth),
                ms=round((time.perf_counter()-start)*1000,3),tokens=tokens+second,
                reads=int(read),calls=1+int(read),supplied_read=int(supplied and read)))


if __name__ == '__main__':
    infer('Reply OK',0)
    with subprocess.Popen([sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8') as proc:
        try:
            for job in jobs():
                print(json.dumps(run(proc,job,sys.argv[2])),flush=True)
            assert receive(proc)['ready']
            send(proc,None)
        finally:
            if proc.poll() is None and sys.exc_info()[0]:
                proc.kill()
