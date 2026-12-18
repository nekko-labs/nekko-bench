import json
import unittest
from pathlib import Path
from behavior import CASES, SCRIPTS, expected, select
from compare import compare


class Behavior(unittest.TestCase):
    def test_selection(self):
        text = (SCRIPTS/'promptsets.py').read_text(encoding='utf-8')
        short = select(text,'check_reply',False)
        expanded = select(text,'check_reply',True)
        self.assertNotIn('def rename_correct',short)
        for name in ['def check_reply','def rename_correct','def html_complete','class Prompt','@dataclass']:
            self.assertIn(name,expanded)
        self.assertNotIn('def builtin', expanded)
        for invalid in ['def broken(', 'x=42', 'def f(): pass\ndef f(): pass']:
            self.assertEqual(select(invalid,'f',True),invalid)

    def test_rows(self):
        for name in ('behavior','grammar'):
            path = Path(__file__).with_name(name+'.jsonl')
            rows = list(map(json.loads,path.read_text().splitlines()))
            self.assertTrue(list(compare(rows)))
            self.assertEqual(len(rows),3*len(CASES))
            self.assertEqual({tuple(r['stack']) for r in rows},{(),('04',),('04deps',)})
            for r in rows:
                self.assertEqual(r['metrics']['passed'],r['answer']==expected(int(r['case'])))
                if name == 'grammar':
                    self.assertIn(r['answer'], ('True','False','None'))
