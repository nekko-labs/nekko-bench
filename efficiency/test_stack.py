import json
import unittest
from campaign import ROOT, grade
from offline import routing
from stack_report import render


class Stack(unittest.TestCase):
    def test_contract(self):
        self.assertTrue(grade('def cost(x): return x * 2 + 11',False,2,11))
        self.assertTrue(grade('2*x+11',True,2,11))
        self.assertFalse(grade('RATE*x+FEE',True,2,11))
        self.assertFalse(grade('run()',True,2,11))

    def test_all(self):
        text = render()
        self.assertEqual(text, (ROOT/'tables.md').read_text())
        live = 0
        for p in ROOT.glob('*.jsonl'):
            rows = list(map(json.loads,p.read_text().splitlines()))
            section = text.split('## '+p.stem+' (')[1].split('## ')[0]
            for r in rows:
                self.assertIn('|'+('+'.join(r['stack']) or '(none)')+'|', section)
                self.assertEqual(r['cohort'], p.stem)
                if p.stem.endswith(('-q3','-q4')):
                    live += 1
                    m = r['metrics']
                    self.assertGreaterEqual(m['tokens'],m['output'])
                    self.assertGreater(m['ms'],0)
        self.assertEqual(live,772)
        self.assertEqual(routing(),list(map(json.loads,(ROOT/'routing.jsonl').read_text().splitlines())))
