import unittest
from central_de_coisinhas.unix_diag_correlation import inspect
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_transport import Dump
from central_de_coisinhas.state_evidence import MAX_AGE_NS

ROW = DiagRow(42, 1, 1, (10, 20), 43)


def record(pid, ticks=100):
    return str(pid).encode()+b" (test) S "+b" ".join(
        [b"0"]*18+[str(ticks).encode()])


def dump(rows=(ROW,), namespace=123, started=1, finished=1, complete=True):
    return Dump(rows, namespace, started, finished, complete, ())


class DiagCorrelationTests(unittest.TestCase):
    def run_inspect(self, selected=(42,), **kwargs):
        options = dict(stat_reader=record, namespace_reader=lambda pid: "net:[123]",
                       fd_reader=lambda pid: ((3, 42),),
                       dump_reader=dump, clock=lambda: 1)
        options.update(kwargs)
        return inspect(selected, **options)

    def test_candidate(self):
        result = self.run_inspect()
        item, = result.candidates
        self.assertEqual((item.identity.pid, item.namespace, item.descriptor,
                          item.row.peer_inode), (42, 123, 3, 43))
        self.assertFalse(result.safe_for_mutation)

    def test_one_dump(self):
        calls = []
        def reader():
            calls.append(1)
            return dump()
        result = self.run_inspect((42, 43), dump_reader=reader)
        self.assertEqual(calls, [1])
        self.assertEqual(len(result.candidates), 2)
        self.assertIn("diag-correlation-not-peer-or-consumption-proof", result.issues)

    def test_wrong_domain(self):
        result = self.run_inspect(dump_reader=lambda: dump(namespace=124))
        self.assertEqual(result.candidates, ())
        self.assertEqual(result.unavailable, (42,))

    def test_changed_descriptors(self):
        samples = iter((((3, 42),), ((3, 43),)))
        self.assertEqual(self.run_inspect(fd_reader=lambda pid: next(samples)).unavailable, (42,))

    def test_pid_reuse(self):
        ticks = iter((100, 100, 101, 101))
        self.assertEqual(self.run_inspect(stat_reader=lambda pid: record(pid, next(ticks))).unavailable, (42,))

    def test_changed_namespace(self):
        hints = iter(("net:[123]", "net:[124]"))
        self.assertEqual(self.run_inspect(namespace_reader=lambda pid: next(hints)).unavailable, (42,))

    def test_incomplete_dump(self):
        result = self.run_inspect(dump_reader=lambda: dump(complete=False))
        self.assertEqual(result.candidates, ())
        self.assertEqual(result.unavailable, (42,))

    def test_duplicate_inode(self):
        result = self.run_inspect(dump_reader=lambda: dump((ROW, ROW)))
        self.assertEqual(result.candidates, ())
        self.assertIn("diag-correlation-ambiguous-inode", result.issues)

    def test_unmatched(self):
        result = self.run_inspect(fd_reader=lambda pid: ((3, 99),))
        self.assertEqual(result.candidates, ())
        self.assertIn("diag-correlation-no-recent-candidates-not-absence", result.issues)

    def test_interval(self):
        for start, end in ((0, 1), (1, 2)):
            result = self.run_inspect(dump_reader=lambda: dump(started=start, finished=end))
            self.assertEqual(result.unavailable, (42,))

    def test_stale(self):
        ticks = iter((1, 1, MAX_AGE_NS+2))
        result = self.run_inspect(clock=lambda: next(ticks))
        self.assertEqual(result.candidates, ())
        self.assertIn("diag-correlation-time-unverified", result.issues)

    def test_partial_failure(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return ((3, 42),)
        result = self.run_inspect((42, 43), fd_reader=reader)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.candidates[0].identity.pid, 43)

    def test_invalid_selection(self):
        for selection in ((), (True,), (42, 42), tuple(range(1, 34))):
            with self.assertRaises(ValueError):
                self.run_inspect(selection, stat_reader=lambda pid: self.fail("Unexpected read"))
