import json
import unittest
from pathlib import Path
from autonomy import ANSWERS, READS, jobs, lookup
from compare import compare
from retrieval_eval import score


class Autonomous(unittest.TestCase):
    def test_trials(self):
        for model in ('q3','q4'):
            rows = list(map(json.loads,Path(__file__).with_name('auto-'+model+'.jsonl').read_text().splitlines()))
            self.assertTrue(list(compare(rows)))
            self.assertEqual(len(rows),300)
            for row,(i,arm,name,task,truth) in zip(rows,jobs(),strict=True):
                self.assertEqual((row['case'],row['stack'],row['cohort']),(str(i),arm,'autonomy-'+model))
                self.assertEqual(row['hit'],lookup(task)[0] if 'index' in arm and i<48 else '')
                self.assertIn(row['answer'],ANSWERS)
                read = row['first'] in READS
                if not read:
                    self.assertEqual(row['first'],row['answer'])
                if 'choice' not in arm:
                    self.assertEqual(read,'forced' in arm)
                m = row['metrics']
                self.assertEqual(m['passed'],int(truth==row['answer']))
                self.assertEqual(m['tokens'],row['initial']+row['followup'])
                self.assertEqual(read,row['followup']>0)
                self.assertEqual((m['reads'],m['calls'],m['supplied_read']),(int(read),1+read,int(i>=48 and read)))

    def test_index(self):
        for name,n in [('fts',45),('exact',48)]:
            rows = list(map(json.loads,Path(__file__).with_name(name+'.jsonl').read_text().splitlines()))
            self.assertEqual(score(rows)['correct'],n)
            with self.assertRaises(ValueError):
                score(rows[:-1])
