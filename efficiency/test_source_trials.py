import json
import unittest
from source_trials import ROOT, tasks, matches
from compare import compare


class Source(unittest.TestCase):
    def test_regrade(self):
        keys = {(f'{key}-{seed}',tuple(s)):expected for key,s,_,expected in tasks() for seed in range(3)}
        for name in ('rows','front'):
            rows = list(map(json.loads,(ROOT / f'source_{name}.jsonl').read_text().splitlines()))
            self.assertEqual(len(rows),72)
            self.assertTrue(list(compare(rows)))
            for row in rows:
                expected = keys[row['case'],tuple(row['stack'])]
                self.assertEqual(matches(row['answer'],expected),row['metrics']['passed'])
