import unittest

from compare import compare
from retrieval import fixtures, study, windows


class Retrieval(unittest.TestCase):
    def test_overlap_and_boundary(self):
        self.assertEqual(windows('error\na\nwarning\nb\nc\nd\nfatal', 1),
                         ['error\na\nwarning\nb\n', 'd\nfatal'])

    def test_cost(self):
        rows = list(study(fixtures()))
        self.assertEqual(len(list(compare(rows))), 24)
        for row in rows:
            m = row['metrics']
            self.assertEqual(m['total'], m['initial'] + m['request'] + m['response'])
            self.assertFalse(m['missing_windows'])
        raw, full, lookup, both = rows[12:16]
        self.assertGreater(full['metrics']['total'], raw['metrics']['total'])
        self.assertLess(both['metrics']['total'], full['metrics']['total'])
        self.assertEqual(lookup['metrics']['calls'], 1)

    def test_no_match(self):
        rows = list(study(['private' * 1000]))
        self.assertNotIn('private', str(rows))
        self.assertEqual([r['metrics']['calls'] for r in rows], [0, 0, 1, 0])
