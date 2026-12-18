import json
import unittest
from pathlib import Path

from compare import compare
from native import SCRIPTS, cases, select


class Native(unittest.TestCase):
    def test_transcripts(self):
        source = (SCRIPTS/'promptsets.py').read_text(encoding='utf-8')
        truths = {f'{name}-{i}': (name,answer) for i,(name,_,answer) in enumerate(cases())}
        for model in ('q3','q4'):
            path = Path(__file__).with_name('native-'+model+'.jsonl')
            rows = list(map(json.loads,path.read_text().splitlines()))
            self.assertTrue(list(compare(rows)))
            self.assertEqual(len(rows),144)
            self.assertEqual({tuple(r['stack']) for r in rows},{(),('deps',),('symbol',)})
            for r in rows:
                name,expected = truths[r['case']]
                m = r['metrics']
                self.assertEqual(r['cohort'],'native-'+model)
                self.assertEqual(m['tokens'], r['first'] + r['second'])
                self.assertEqual((m['reads'],m['calls']),(1,2))
                self.assertEqual(m['passed'], r['answer']==expected)
                text = select(source,name,r['stack']==['deps']) if r['stack'] else source
                self.assertEqual(m['chars'],len(text))
