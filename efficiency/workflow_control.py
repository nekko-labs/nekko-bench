"""Frozen, user-only reference. No provider retries, tools or output constraints."""
import hashlib
import json
from pathlib import Path
import time
import urllib.request


def cases():
    for i in range(12):
        lines = [f'test_{n}: ok' for n in range(160)]
        lines[(i*41)%160] = f'test_{(i*41)%160}: FAILED E{731+i}'
        yield 'Return only the failed error code.\n'+'\n'.join(lines), f'E{731+i}'


def measure(i, prompt, truth, system=''):
    body = dict(messages=[dict(role='user',content=prompt)], temperature=0, seed=i,
                max_tokens=32, cache_prompt=False, chat_template_kwargs=dict(enable_thinking=False))
    if system:
        body['messages'].insert(0, dict(role='system', content=system))
    request = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'})
    start = time.perf_counter()
    with urllib.request.urlopen(request,timeout=60) as response:
        data = json.load(response)
    answer = data['choices'][0]['message']['content']
    return dict(i=i,system_hash=hashlib.sha256(system.encode()).hexdigest() if system else None,sha256=hashlib.sha256(prompt.encode()).hexdigest(),answer=answer,passed=answer.strip()==truth,
                tokens=data['usage']['total_tokens'],ms=round((time.perf_counter()-start)*1000,2))


if __name__=='__main__':
    measure(0,'Reply OK','OK')
    with Path(__file__).with_name('direct-v1.jsonl').open('x',newline='\n') as out:
        for idx,(text,target) in enumerate(cases()):
            print(json.dumps(measure(idx,text,target)),file=out,flush=True)
