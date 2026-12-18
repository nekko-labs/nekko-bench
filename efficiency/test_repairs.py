import json
from pathlib import Path
import unittest

from compare import compare
from repairs import ARMS, FUNCTIONS, SAMPLES, grade


class Study(unittest.TestCase):
    def test_examples(self):
        for i, example in enumerate(SAMPLES):
            x, y = map(int, example.split(' -> '))
            self.assertEqual([j for j, f in enumerate(FUNCTIONS) if f(x) == y], [i])
            self.assertEqual([j for j, letter in enumerate('ABCDEFGH') if grade(i, letter)], [i])

    def test_rows(self):
        root = Path(__file__).parent / 'studies' / 'repairs-v1'
        for name in ('rows', 'auto', 'schema'):
            rows = list(map(json.loads, (root / (name + '.jsonl')).read_text().splitlines()))
            self.assertEqual(len(rows), 96)
            self.assertEqual(len(list(compare(rows))), 24)
            self.assertEqual({r['case'] for r in rows}, {f't{i}.r{j}' for i in range(8) for j in range(3)})
            for r in rows:
                self.assertIn(r['stack'], ARMS)
                m = r['metrics']
                self.assertEqual(m['calls'], 1 + r['fetched'])
                self.assertEqual(m['passed'], grade(int(r['case'][1]), r['answer']))
                self.assertEqual(m['total_tokens'], m['prompt_tokens'] + m['completion_tokens'])
                self.assertGreater(m['ms'], 0)
