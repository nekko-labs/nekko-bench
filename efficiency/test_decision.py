import unittest
from decision_report import load, table, ROOT
from decision_tests import ARMS
from fresh_loop import schedule


class Decision(unittest.TestCase):
    def test_tables(self):
        self.assertEqual(table(), (ROOT/'tables.md').read_text())

    def test_grades(self):
        for model in ('q3','q4'):
            rows = load('fresh-'+model)
            self.assertEqual(len(rows),288)
            for row,(method,key,(i,arm,name,call,truth)) in zip(rows,schedule(),strict=True):
                self.assertEqual((row['method'],row['hit'],row['case'],row['stack']), (method,key,str(i),arm))
                m = row['metrics']
                self.assertEqual(m['passed'],row['answer']==truth)
                self.assertEqual(m['tokens'],row['initial']+row['followup'])
                self.assertEqual(m['calls'],1+int(row['followup']>0))
            rows = load('controls-'+model)
            self.assertEqual(len(rows),180)
            self.assertEqual({(r['kind'],r['flags'],r['i']) for r in rows},
                             {(k,v,i) for k,vs in ARMS.items() for v in vs for i in range(12)})
            for r in rows:
                i = r['i']
                answers = [a for a,_ in r['trace']]
                self.assertEqual(sum(t for _,t in r['trace']),r['tokens'])
                self.assertEqual(len(answers),r['calls'])
                if r['kind']=='edit':
                    hit = answers[-1]==f'{2+i%4}*x+{5+i//4}'
                elif r['kind']=='tools':
                    hit = ','.join(answers)==f'get{i},get{(i+5)%12}'
                else:
                    hit = answers[-1]==str(300+i)
                self.assertEqual(hit,r['passed'])
            for suffix in ('','-ngram'):
                rows = load('decode-'+model+suffix)
                self.assertEqual([r['i'] for r in rows],list(range(12)))
                for r in rows:
                    self.assertEqual(r['passed'],r['answer'].splitlines()==[f"row_{j} = {j+r['i']}" for j in range(20)])
                    self.assertGreater(r['rate'],0)
                if suffix:
                    self.assertGreater(sum(r['accepted'] or 0 for r in rows),0)
