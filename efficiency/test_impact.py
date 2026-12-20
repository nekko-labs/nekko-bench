import unittest
from collections import Counter
import impact as lab


class Impact(unittest.TestCase):
    def test_grade(self):
        truth = 'Code: R427\nTeam: Red'
        self.assertEqual(lab.grade('Code: R427  \nTeam: Red', truth), (False,True,True,True))
        self.assertEqual(lab.grade('Code: R4278\nTeam: Red', truth), (False,True,False,False))
        self.assertEqual(lab.ratio(5,0), 'n/a')

    def test_balance(self):
        positions=Counter((case[0],arm,i%4) for i,(_,arm,case) in enumerate(lab.jobs()))
        self.assertEqual(len(positions),48)
        self.assertEqual(set(positions.values()),{2})

    def test_replay(self):
        rows=lab.read(lab.ROOT/'impact.jsonl')
        self.assertEqual('\n'.join(lab.report(rows))+'\n',(lab.ROOT/'impact-results.md').read_text(encoding='utf8'))
        with self.assertRaises(ValueError):
            list(lab.summarize(rows[:-1]))
        with self.assertRaises(ValueError):
            list(lab.summarize([dict(rows[0],tokens=0),*rows[1:]]))
