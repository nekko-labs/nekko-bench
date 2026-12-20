import tempfile
import unittest
from collections import Counter
import bounded_edits as b


class Edits(unittest.TestCase):
    def test_variants(self):
        with tempfile.TemporaryDirectory() as d:
            for i, (_, good, bad, other) in enumerate(b.BUGS):
                w = b.Workspace(d, i)
                for choice in (bad, other, good):
                    report = list(b.checks(w.path))
                    self.assertEqual(len(report), 20)
                    self.assertEqual(all(ok for _, ok in report), w.current == good)
                    if choice == good:
                        break
                    full = w.tool('inspect', dict(path=b.FILE), False)
                    short = w.tool('inspect', dict(path=b.FILE), True)
                    self.assertEqual(short, '\n'.join(x for x in full.splitlines() if not x.endswith(': PASS')))
                    self.assertEqual(w.tool('edit', dict(path=b.FILE, replacement=other if choice==bad else good), False), 'edited')

    def test_denied(self):
        with tempfile.TemporaryDirectory() as d:
            w = b.Workspace(d, 0)
            before = w.path.read_bytes()
            args = dict(path=b.FILE, replacement=b.BUGS[0][1])
            self.assertEqual(w.tool('edit', args, False), 'denied')
            w.tool('inspect', dict(path=b.FILE), False)
            for name, request in [('inspect', dict(path='../other')), ('shell', args),
                                  ('edit', dict(args, path='../other')), ('edit', dict(args, replacement='arbitrary')),
                                  ('edit', dict(args, extra=True)), ('edit', None)]:
                self.assertEqual(w.tool(name, request, False), 'denied')
            self.assertEqual(w.path.read_bytes(), before)

    def test_schedule(self):
        self.assertEqual(len(list(b.jobs())), 64)
        self.assertEqual(set(Counter((p,j%4) for j,(_,p,_) in enumerate(b.jobs())).values()), {4})
