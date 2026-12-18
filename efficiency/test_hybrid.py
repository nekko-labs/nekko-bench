import json
import unittest
from pathlib import Path
from hybrid_loop import jobs
from retrieval_eval import pairs
from autonomy import DOCS, lookup

ROOT = Path(__file__).parent


class Hybrid(unittest.TestCase):
    def test_ranks(self):
        rows = list(map(json.loads,(ROOT/'hybrid.jsonl').read_text().splitlines()))
        self.assertEqual(len(rows),58)
        self.assertEqual(len({(r['intent'],r['id']) for r in rows}),58)
        for row in rows:
            name,query = pairs(row['intent'])[row['id']]
            self.assertEqual(row['expected'],name)
            self.assertEqual(row['fts'],lookup(query)[0])
            for k in ('dense','hybrid','lexical'):
                self.assertTrue(set(row[k]) <= DOCS.keys())
            if not row['intent']:
                self.assertEqual(row['hybrid'],[name])

    def test_trials(self):
        for path in ROOT.glob('hybrid-q*.jsonl'):
            model = path.stem.split('-')[1]
            rows = map(json.loads,path.read_text().splitlines())
            for row,(method,mode,hit,(i,arm,_,_,expected)) in zip(rows,jobs(model),strict=True):
                self.assertEqual((row['method'],row['mode'],row['hit'],row['case'],row['stack']),
                                 (method,mode,hit,str(i),arm))
                self.assertEqual(row['metrics']['passed'],row['answer']==expected)
                self.assertEqual(row['metrics']['tokens'],row['initial']+row['followup'])
