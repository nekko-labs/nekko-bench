import unittest
from collections import Counter

import adaptive_cost as a


class CostTest(unittest.TestCase):
    def test_balance(self):
        jobs = list(a.schedule())
        self.assertEqual(len(jobs), 500)
        counts = Counter((row[1], row[2], j%5) for j,row in enumerate(jobs))
        self.assertEqual(set(counts.values()), {2})
        self.assertEqual(len(counts), 250)

    def test_context_and_controls(self):
        for family, q, lines, truth in a.cases():
            focused = a.focus(q, lines)
            if family in ('lookup', 'failure'):
                self.assertEqual(len(focused), 1)
                self.assertIn(truth, focused[0])
            else:
                self.assertEqual(focused, lines)
            for name in a.POLICIES:
                text, system = a.prepare(name, q, lines, 'agent')
                self.assertTrue(text.startswith(q))
                self.assertEqual(system == 'agent', name in ('native', 'filtered'))

    def test_ambiguous_lookup_retains_both(self):
        lines = ['foo.x = 3', 'foo.x = 7', 'bar.x = 5']
        self.assertEqual(a.focus('Return only the integer value of foo.x.', lines), lines)

    def test_missing_row_fails_audit(self):
        with self.assertRaises(ValueError):
            a.audit([])
