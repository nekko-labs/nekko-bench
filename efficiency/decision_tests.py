"""Controlled editing and recovery probes. Only trusted fixtures are executed."""
import json
import random
import sys
import time
from fresh import ROOT
from autonomy import predict


def trial(kind, i, flags):
    trace = []
    start = time.perf_counter()
    def ask(prompt, options):
        answer, tokens = predict(prompt, options, i)
        trace.append([answer,tokens])
        return answer
    if kind=='edit':
        rate,fee = 2+i%4, 5+i//4
        source = 'def price(x): return x\n'
        files = {'RATE':f'RATE={rate}', 'FEE':f'FEE={fee}'}
        noise = ''.join(f'def old{j}(x): return x+{j}\n' for j in range(28))
        exprs = [f'{a}*x+{b}' for a in range(2,6) for b in range(5,8)]
        ctx = {'whole':noise+source+'\n'.join(files.values()),'deps':source+'\n'.join(files.values()),
               'self':source,'partial':source+files['RATE']}[flags]
        remaining = ['RATE','FEE'] if flags in ('self','partial') else []
        for _ in range(3):
            task = 'Repair price: multiply x by RATE then add FEE. Return the expression with literal numbers.'
            if remaining:
                task += ' If unknown request a file: '+', '.join(remaining)+'.'
            result = ask(ctx+'\n'+task,remaining+exprs)
            if result not in remaining:
                break
            ctx += '\n'+files[result]
            remaining.remove(result)
        patched = source.replace('return x','return '+result)
        # Select a predeclared implementation; do not eval model text.
        a,b = divmod(exprs.index(result),3)
        passed = all((a+2)*x+b+5 == rate*x+fee for x in (-5,0,3,18))
        assert patched == f'def price(x): return {result}\n'
    elif kind=='history':
        target = str(300+i)
        text = 'Ticket: '+target+'\n'+'build ok\n'*160
        for flag in flags.split('+'):
            if flag=='mask' and text.startswith('Ticket'):
                text = 'previous results omitted'
            if flag=='save':
                text = 'Checkpoint '+text.splitlines()[0]
        result = ask(text+'\nPrint the ticket number, or NONE.', ['NONE']+[str(j) for j in range(300,312)])
        passed = result == target
    elif kind=='retry':
        target = str(300+i)
        for n in range(3):
            secondary = flags=='switch' and n==1
            ok = n>0 and secondary==bool(i%2)
            evidence = 'ticket '+target if ok else 'no result'
            result = ask(evidence+'\nGive the ticket digits or NONE.', ['NONE']+[str(j) for j in range(300,312)])
            if result == target:
                break
        passed = result == target
    elif kind=='tools':
        wanted = [i,(i+5)%12]
        answers = []
        for group in ([wanted] if 'batch' in flags else [[j] for j in wanted]):
            ids = sorted(set(group+[(i+8)%12])) if 'lazy' in flags else list(range(12))
            spec = '\n'.join(f'get{j}: field {j}' for j in ids)
            options = [','.join(f'get{(j+5*k)%12}' for k in range(len(group))) for j in range(12)]
            answers.append(ask(spec+'\nWhich tools for fields '+','.join(map(str,group))+'? Comma-separated names only.',options))
        passed = ','.join(answers)==','.join(f'get{j}' for j in wanted)
    else:
        raise ValueError(kind)
    return dict(kind=kind,i=i,flags=flags,trace=trace,passed=int(passed),tokens=sum(t for _,t in trace),
                calls=len(trace),ms=round((time.perf_counter()-start)*1000,3))


ARMS = dict(edit=['whole','deps','self','partial'],history=['raw','mask','save','save+mask','mask+save'],
            tools=['raw','batch','lazy','batch+lazy'],retry=['fixed','switch'])


if __name__=='__main__':
    jobs = [(k,i,v) for k,arms in ARMS.items() for v in arms for i in range(12)]
    random.Random(75).shuffle(jobs)
    with (ROOT/f'controls-{sys.argv[1]}.jsonl').open('x',newline='\n') as out:
        for job in jobs:
            print(json.dumps(trial(*job)),file=out,flush=True)
