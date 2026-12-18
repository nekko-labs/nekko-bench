import unittest
from compare import compare
from replay import replay, shell


class Paired(unittest.TestCase):
    def test_interaction(self):
        rows = list(replay(['test a ... ok\n' * 250]))
        result = {r[1]: r[2:] for r in compare(rows) if r[0] == 'chars'}
        self.assertEqual(result['01+06'][0:3], (0, -3500, 0))
        self.assertEqual(result['01+06'][3], 3500 - result['06'][0])
        self.assertNotEqual(result['06+01'][0], 0)

    def test_missing(self):
        rows = list(replay(['a' * 1200 + '\nerror: detail\n' + 'b' * 1200]))
        self.assertEqual(rows[2]['metrics']['missing_lines'], 1)

    def test_reject(self):
        rows = list(replay(['ok', 'ok']))
        for bad in [rows[:-1], rows[1:], rows + rows, rows[2:],
                    rows[:-1] + [dict(rows[-1], cohort='other')],
                    rows[:-1] + [dict(rows[-1], metrics={'chars': -1})]]:
            with self.assertRaises(ValueError):
                list(compare(bad))

    def test_private(self):
        msgs = [{'toolCalls': [{'id': '1', 'name': 'Bash'}]},
                {'toolResult': {'toolCallId': '1', 'output': 'secret'}}]
        self.assertNotIn('secret', str(list(replay(shell(msgs)))))

    def test_guard(self):
        rows = list(replay(['a' * 1200 + '\nerror: detail\n' + 'b' * 1200]))
        guarded = next(r for r in rows if r['stack'] == ['06safe'])
        self.assertEqual(guarded['metrics']['missing_lines'], 0)
        self.assertLess(guarded['metrics']['chars'], 2400)
