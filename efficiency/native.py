"""Bench model adapter: only public fixtures and a fixed read capability."""
import json
import random
import subprocess
import sys
import time
from behavior import CASES, FENCE, SCRIPTS, expected, ps, select
from campaign import infer


def cases():
    for i,(check,ref,reply) in enumerate(CASES):
        yield 'check_reply', f'check_reply({check!r}, Prompt("", {ref!r}), {reply!r})', expected(i)
    for name, values in [
        ('_is_str', ['', ' ', 0, None, '0', ' a ', 'a', 'b']),
        ('is_url', ['file:///tmp', 'https://x', 'http:x', 'ftp://x', 'a','https:', 'HTTP://x', '//x']),
        ('html_complete',[FENCE+'</html>', '</html>', FENCE, ' '+FENCE+'</HTML>', '', FENCE+'x</html>', 'x'+FENCE+'</html>', FENCE+' </html>']),
    ]:
        for value in values:
            yield name, f'{name}({value!r})', str(getattr(ps,name)(value))
    for _,ref,reply in CASES[:8]:
        yield 'rename_correct', f'rename_correct(Prompt("", {ref!r}), {reply!r})', str(ps.rename_correct(ps.Prompt('',ref),reply))


def send(proc, data):
    print(json.dumps(data),file=proc.stdin,flush=True)


def receive(proc):
    return json.loads(proc.stdout.readline())


def trial(proc, name, task, target, scope, i, model):
    assert receive(proc)['ready']
    start = time.perf_counter()
    send(proc, f'Read promptsets.py then predict {task}. First reply READ.')
    user, = receive(proc)['messages']
    read, first = infer(user['content'],i,8,grammar='root ::= "READ"')
    assert read == 'READ'
    send(proc,read)
    call = receive(proc)['call']
    assert call['name']=='read_file' and call['input']=={'path':'promptsets.py'}
    source = (SCRIPTS/'promptsets.py').read_text(encoding='utf-8')
    text = select(source,name,scope=='deps') if scope else source
    send(proc,text)
    messages = receive(proc)['messages']
    assert messages[-1]['toolResult']['output'] == text, list(messages[-1])
    prompt = messages[0]['content'] + '\nREAD\n' + messages[-1]['toolResult']['output'] + f'\nReturn value of {task}? True, False or None only.'
    answer, second = infer(prompt,i,16,grammar='root ::= "True" | "False" | "None"')
    send(proc,answer)
    assert receive(proc)['final'] == answer
    elapsed = round((time.perf_counter()-start)*1000,3)
    return dict(case=f'{name}-{i}', cohort='native-'+model, stack=[scope] if scope else [],
                answer=answer, first=first['tokens'], second=second['tokens'],
                metrics=dict(tokens=first['tokens']+second['tokens'], passed=int(target==answer),
                             ms=elapsed, chars=len(text), calls=2, reads=1))


if __name__ == '__main__':
    jobs = [(name, task, target, scope, i) for i,(name,task,target) in enumerate(cases()) for scope in ('','symbol','deps')]
    random.Random(51).shuffle(jobs)
    infer('Reply OK',0)
    with subprocess.Popen([sys.argv[1]],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,encoding='utf-8') as proc:
        try:
            for job in jobs[:1] if '--pilot' in sys.argv else jobs:
                print(json.dumps(trial(proc,*job,sys.argv[2])),flush=True)
            assert receive(proc)['ready']
            send(proc,None)
        finally:
            if proc.poll() is None and sys.exc_info()[0]:
                proc.kill()
