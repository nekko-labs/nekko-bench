"""Same target and prompts across draft settings; time and grade all outputs."""
import json
import sys
import time
import urllib.request
from fresh import ROOT


def request(i):
    expected = '\n'.join(f'row_{j} = {j+i}' for j in range(20))
    if i%2:
        prompt = 'Copy exactly these assignments. No commentary or fences:\n' + expected
    else:
        prompt = f'Write 20 lines row_0 = {i} up to row_19 = {19+i}, incrementing both numbers by one. Only assignments without fences.'
    body = dict(messages=[dict(role='user',content=prompt)],max_tokens=256,
                temperature=0,seed=29,cache_prompt=False,chat_template_kwargs=dict(enable_thinking=False))
    req = urllib.request.Request('http://127.0.0.1:19864/v1/chat/completions',json.dumps(body).encode(),{'Content-Type':'application/json'})
    start = time.perf_counter()
    with urllib.request.urlopen(req,timeout=60) as response:
        data = json.load(response)
    ms = (time.perf_counter()-start)*1000
    text = data['choices'][0]['message']['content'].strip()
    t = data['timings']
    return dict(i=i,ms=round(ms,3),passed=int(text==expected),answer=text,
                tokens=data['usage']['total_tokens'],generated=data['usage']['completion_tokens'],
                rate=t['predicted_per_second'],draft=t.get('draft_n'),accepted=t.get('draft_n_accepted'))


if __name__=='__main__':
    request(99)
    with (ROOT/f'decode-{sys.argv[1]}.jsonl').open('x',newline='\n') as out:
        for idx in range(12):
            print(json.dumps(request(idx)),file=out,flush=True)
