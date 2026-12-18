import json
from campaign import ROOT
from compare import compare


def render():
    lines = ['# Stack measurements', '', 'Values are means. Delta is versus none. Interaction = marginal effect after prefix minus effect alone. Positive means more, not better. Pass is fraction correct.', '']
    for p in sorted(ROOT.glob('*.jsonl')):
        rows = list(map(json.loads,p.read_text().splitlines()))
        n = sum(not r['stack'] for r in rows)
        results = list(compare(rows))
        cols = sorted(rows[0]['metrics'])
        primary = 'tokens' if 'tokens' in cols else ('ns' if 'ns' in cols else 'ms')
        lines.extend([f'## {p.stem} ({n} cases)', '', '|stack|' + '|'.join(cols) + f'|delta {primary}|interaction {primary}|', '|---|' + '---:|'*(len(cols)+2)])
        for metric,s,v,d,_,interaction in results:
            if metric == primary:
                values = [a for _,k,a,*_ in results if k == s] + [d,interaction]
                lines.append('|' + s + '|' + '|'.join(f'{a:.6g}' for a in values) + '|')
        lines.append('')
    return '\n'.join(lines)


if __name__ == '__main__':
    (ROOT/'tables.md').write_text(render(), newline='\n')
