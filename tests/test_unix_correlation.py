import unittest
from central_de_coisinhas.unix_correlation import inspect
from central_de_coisinhas.state_evidence import MAX_AGE_NS

HEADER = b"Num RefCount Protocol Flags Type St Inode Path\n"
ROW = b"0000000000000000: 00000002 00000000 00010000 0001 01 42\n"


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


class UnixCorrelationTests(unittest.TestCase):
    def run_inspect(self, selected=(42,), **kwargs):
        options = dict(stat_reader=record, namespace_reader=lambda pid: "net:[123]",
                       fd_reader=lambda pid: ((3, 42),),
                       table_reader=lambda pid: HEADER+ROW, clock=lambda: 1)
        options.update(kwargs)
        return inspect(selected, **options)

    def test_candidate(self):
        result = self.run_inspect()
        item, = result.candidates
        self.assertEqual((item.identity.pid, item.namespace, item.descriptor,
                          item.row.inode), (42, 123, 3, 42))
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("unix-correlation-path-record-boundaries-unverified", result.issues)

    def test_unmatched(self):
        result = self.run_inspect(fd_reader=lambda pid: ((3, 99),))
        self.assertEqual(result.candidates, ())
        self.assertIn("unix-correlation-no-recent-candidates-not-absence", result.issues)

    def test_zero_inode(self):
        result = self.run_inspect(table_reader=lambda pid: HEADER+ROW.replace(b" 42\n", b" 0\n"))
        self.assertEqual(result.candidates, ())

    def test_duplicate_inode(self):
        result = self.run_inspect(table_reader=lambda pid: HEADER+ROW*2)
        self.assertEqual(result.candidates, ())
        self.assertIn("unix-correlation-ambiguous-inode", result.issues)

    def test_namespace_change(self):
        hints = iter(("net:[1]", "net:[2]"))
        result = self.run_inspect(namespace_reader=lambda pid: next(hints))
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.candidates, ())

    def test_descriptor_change(self):
        samples = iter((((3, 42),), ((3, 43),)))
        result = self.run_inspect(fd_reader=lambda pid: next(samples))
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.candidates, ())

    def test_pid_reuse(self):
        ticks = iter((100, 101))
        self.assertEqual(self.run_inspect(stat_reader=lambda pid: record(pid, next(ticks))).unavailable, (42,))

    def test_review_time(self):
        for times in ((1, 2, MAX_AGE_NS+2), (1, 2, 1)):
            ticks = iter(times)
            result = self.run_inspect(clock=lambda: next(ticks))
            self.assertEqual(result.candidates, ())
            self.assertIn("unix-correlation-time-unverified", result.issues)

    def test_partial_failure(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return HEADER+ROW
        result = self.run_inspect((42, 43), table_reader=reader)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.candidates[0].identity.pid, 43)

    def test_shared_inode_not_peer(self):
        result = self.run_inspect((42, 43), fd_reader=lambda pid: ((3, 42), (4, 42)))
        self.assertEqual(len(result.candidates), 4)
        self.assertIn("unix-correlation-not-peer-or-consumption-proof", result.issues)

    def test_invalid_selection(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.assertRaises(ValueError):
                inspect(selected, stat_reader=lambda pid: self.fail("Unexpected read"))

    def test_malformed_table(self):
        result = self.run_inspect(table_reader=lambda pid: HEADER+b"broken\n")
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.candidates, ())
