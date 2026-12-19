"""Matched read-only tool loop. Never execute generated commands."""
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys
import time
import urllib.request

OUT = Path(__file__).with_name('matched-tools.jsonl')
TOOL = dict(type='function', function=dict(name='read_log', description='Read the test log.',
            parameters=dict(type='object',properties={},additionalProperties=False)))
POLICIES = ['bare', 'recommended', 'compact-v1']


def run(i, policy, history):
    calls = []
    start = time.perf_counter()
    for _ in range(2):
        payload = dict(messages=history, tools=[TOOL], seed=i, temperature=0, max_tokens=96,
                       cache_prompt=False,chat_template_kwargs=dict(enable_thinking=False))
        req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=90) as resp:
            data = json.load(resp)
        msg = data['choices'][0]['message']
        tools = msg.get('tool_calls') or []
        calls.append(dict(tokens=data['usage']['total_tokens'], text=msg.get('content') or '', reads=len(tools)))
        if not tools or len(tools)!=1 or len(calls)==2:
            break
        fn = tools[0]['function']
        if fn['name']!='read_log' or fn['arguments'].strip() not in ('{}',''):
            break
        history.append(msg)
        history.append(dict(role='tool',tool_call_id=tools[0]['id'],content=f'test_alpha: ok\ntest_beta: FAILED E{731+i}'))
    return dict(i=i,policy=policy,trace=calls,tokens=sum(c['tokens'] for c in calls),
                ms=round((time.perf_counter()-start)*1000,2),passed=len(calls)==2 and not calls[-1]['reads'] and calls[-1]['text'].strip()==f'E{731+i}')


def jobs(exe):
    for i in range(12):
        text = 'Call read_log once and return only the failed error code.'
        for policy in POLICIES[i%3:]+POLICIES[:i%3]:
            history = []
            if policy!='bare':
                line = json.dumps('@workflow '+policy+'\n'+text)
                native = json.loads(subprocess.check_output([exe],input=line+'\n',encoding='utf-8'))
                history.append(dict(role='system',content=native['system']))
                assert native['messages'][0]['content']==text
            yield i,policy,history+[dict(role='user',content=text)]


if __name__=='__main__':
    if len(sys.argv)>1:
        run(99,'warm',[dict(role='user',content='Say OK')])
        with OUT.open('x',newline='\n') as f:
            for job in jobs(sys.argv[1]):
                print(json.dumps(run(*job)),file=f,flush=True)
    rows=list(map(json.loads,OUT.read_text().splitlines()))
    for policy in POLICIES:
        group=[r for r in rows if r['policy']==policy]
        print(policy,len(group),sum(r['passed'] for r in group),sum(len(r['trace'])==2 for r in group),
              round(mean(r['tokens'] for r in group),1),round(mean(r['ms'] for r in group),1))
