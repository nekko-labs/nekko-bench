import hashlib
import json
import unittest
from workflow_pairs import ROOT, NAMES, cases


class WorkflowControl(unittest.TestCase):
    def test_direct_and_paired(self):
        control = list(map(json.loads, (ROOT/'direct-v1.jsonl').read_text().splitlines()))
        rows = list(map(json.loads, (ROOT/'workflow-pairs.jsonl').read_text().splitlines()))
        self.assertEqual(len(control), 12)
        self.assertEqual(len(rows), 36)
        for i,(prompt,truth) in enumerate(cases()):
            group = {r['policy']: r for r in rows if r['i']==i}
            self.assertEqual(set(group),set(NAMES))
            self.assertEqual(control[i]['i'],i)
            self.assertEqual(control[i]['sha256'],hashlib.sha256(prompt.encode()).hexdigest())
            for k in ('sha256','tokens','answer'):
                self.assertEqual(control[i][k],group['baseline-v1'][k])
            for row in [control[i],*group.values()]:
                self.assertEqual(row['passed'],row['answer'].strip()==truth)
                self.assertGreater(row['ms'],0)
                self.assertGreater(row['tokens'],0)
                self.assertEqual(bool(row.get('system_hash')),row.get('policy')=='recommended')
