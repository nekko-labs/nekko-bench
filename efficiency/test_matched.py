import json
import unittest
from matched_tools import OUT, POLICIES


class Matched(unittest.TestCase):
    def test_pairs(self):
        rows = list(map(json.loads, OUT.read_text().splitlines()))
        self.assertEqual(len(rows),36)
        self.assertEqual({(r['i'],r['policy']) for r in rows}, {(i,p) for i in range(12) for p in POLICIES})
        for r in rows:
            trace = r['trace']
            self.assertEqual([c['reads'] for c in trace], [1,0])
            self.assertEqual(r['tokens'],sum(c['tokens'] for c in trace))
            target = 'E'+str(731+r['i'])
            self.assertIn(target,trace[-1]['text'])
            self.assertEqual(r['passed'],trace[-1]['text'].strip()==target)
            self.assertGreater(r['ms'],0)
