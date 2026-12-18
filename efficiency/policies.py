import json
import sys
from campaign import infer, run, stacks


def probes(i, s):
    schema = [f'get{j}: retrieve field {j}' for j in range(36)]
    groups = [[i, i+9]] if '05' in s else [[i], [i+9]]
    totals = {}
    passed = True
    history = ''
    for group in groups:
        tools = [schema[j] for j in group] if '15' in s else schema
        header = '' if '19' in s else history
        prompt = header + '\n'.join(tools) + '\nFor fields ' + ','.join(map(str, group)) + ' return only tool names separated by commas.'
        answer, m = infer(prompt, i, 18)
        history += prompt + '\n' + answer + '\n'
        passed &= answer.replace(' ', '') == ','.join(f'get{j}' for j in group)
        for k, v in m.items():
            totals[k] = totals.get(k, 0) + v
    return totals, passed


def prefix(i, s):
    block = 'Reference material.\n' * (30 if '07' in s else 300)
    m = {}
    ok = True
    for n in range(2):
        tag = f'{i}-{n}\n'
        prompt = (block + tag if '11' in s else tag + block) + 'Reply only OK.'
        answer, usage = infer(prompt, i, 5, True)
        ok &= answer == 'OK'
        for k, v in usage.items():
            m[k] = m.get(k, 0) + v
        m['second_cached'] = usage['cached']
    return m, ok


def retry(i, s):
    target = str(4241+i)
    history = ''
    m = {}
    for j in range(3):
        # Half the fixtures lack the record until an alternate source is selected.
        alternate = '17' in s and j == 1
        visible = (i % 2 == 0 and j >= 1 and not alternate) or (i % 2 == 1 and alternate)
        context = '' if '03' in s else history
        answer, usage = infer(context + ('Ticket ' + target if visible else 'Ticket unavailable') + '. Reply with digits only or NONE.', i, 8)
        history += answer + '\n'
        for k, v in usage.items():
            m[k] = m.get(k, 0) + v
        if answer == target:
            break
    return m, answer == target


if __name__ == '__main__':
    for fn, ids in [(probes, ['05','15','19']), (prefix, ['07','11']), (retry, ['03','17'])]:
        run(fn, stacks(ids), sys.argv[1])
