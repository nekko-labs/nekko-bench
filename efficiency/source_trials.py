"""Restore missing source lines. No evaluation of generated code."""
import ast
import sys
import json
import random
import time
from pathlib import Path
from campaign import infer


ROOT = Path(__file__).resolve().parent


def tasks():
    for file, numbers in [('check_results',[46,62,125,154]), ('conditions',[43,62,72,84,91,99,106,185])]:
        source = (ROOT.parent / 'scripts' / (file+'.py')).read_text(encoding='utf-8')
        lines = source.splitlines()
        for n in numbers:
            fn = next(f for f in ast.parse(source).body if isinstance(f,ast.FunctionDef) and f.lineno<=n<=f.end_lineno)
            expected = lines[n-1].strip()
            assert expected.startswith('return ')
            modified = lines.copy()
            modified[n-1] = lines[n-1].replace(expected,'# MISSING')
            for stack, excerpt in [([],modified),(['04'],modified[fn.lineno-1:fn.end_lineno])]:
                yield file+str(n), stack, '\n'.join(excerpt), expected


def matches(line, reference):
    try:
        return ast.dump(ast.parse(line)) == ast.dump(ast.parse(reference))
    except (SyntaxError, ValueError):
        return False


if __name__ == '__main__':
    front = "--front" in sys.argv
    schedule = list(tasks())
    random.Random(47).shuffle(schedule)
    infer('Reply OK',1)
    with (ROOT/('source_front.jsonl' if front else 'source_rows.jsonl')).open('x',newline='\n') as out:
        for key,stack,excerpt,expected in schedule:
            for seed in range(3):
                prompt = excerpt + '\nRestore the # MISSING line. Reply with just one Python return statement, no markdown.'
                if front:
                    prompt = prompt[len(excerpt):].strip() + '\n' + excerpt
                start = time.perf_counter()
                answer,m = infer(prompt,seed,100)
                m.update(passed=int(matches(answer,expected)), ms=round(1000*(time.perf_counter()-start),3))
                print(json.dumps(dict(case=f'{key}-{seed}', stack=stack, cohort='front-q3' if front else 'source-q3', answer=answer, metrics=m)),file=out,flush=True)
