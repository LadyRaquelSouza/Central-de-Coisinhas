import unittest
from central_de_coisinhas.tcp_correlation import inspect
from central_de_coisinhas.state_evidence import MAX_AGE_NS

HEADER = b"sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n"
ROW = b"0: 0100007F:1234 0200007F:4321 01 00000000:00000000 00:00000000 00000000 1000 0 42\n"


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


class TcpCorrelationTests(unittest.TestCase):
    def run_inspect(self, **kwargs):
        options = dict(stat_reader=record, namespace_reader=lambda pid: "net:[123]",
                       fd_reader=lambda pid: ((3, 42),),
                       table_reader=lambda pid, family: HEADER+(ROW if family == 4 else b""),
                       clock=lambda: 1)
        options.update(kwargs)
        return inspect((42,), **options)

    def test_candidate(self):
        result = self.run_inspect()
        self.assertEqual(len(result.candidates), 1)
        item = result.candidates[0]
        self.assertEqual((item.identity.pid, item.namespace, item.descriptor, item.row.inode),
                         (42, 123, 3, 42))
        self.assertFalse(result.safe_for_mutation)

    def test_unmatched_descriptor(self):
        result = self.run_inspect(fd_reader=lambda pid: ((3, 99),))
        self.assertEqual(result.candidates, ())
        self.assertIn("tcp-correlation-no-recent-candidates-not-absence", result.issues)

    def test_zero_inode(self):
        result = self.run_inspect(table_reader=lambda pid, family:
                                  HEADER+(ROW.replace(b" 42\n", b" 0\n") if family == 4 else b""))
        self.assertEqual(result.candidates, ())

    def test_duplicate_inode_ambiguous(self):
        result = self.run_inspect(table_reader=lambda pid, family:
                                  HEADER+(ROW*2 if family == 4 else b""))
        self.assertEqual(result.candidates, ())
        self.assertIn("tcp-correlation-ambiguous-inode", result.issues)

    def test_namespace_changed(self):
        hints = iter(("net:[1]", "net:[2]", "net:[3]", "net:[3]"))
        result = self.run_inspect(namespace_reader=lambda pid: next(hints))
        self.assertEqual(result.unavailable, ((42, 4),))
        self.assertEqual(result.candidates, ())

    def test_descriptor_changed(self):
        samples = iter((((3, 42),), ((3, 43),), (), ()))
        result = self.run_inspect(fd_reader=lambda pid: next(samples))
        self.assertIn("tcp-correlation-sample-changed", result.issues)
        self.assertEqual(result.candidates, ())

    def test_pid_reuse(self):
        ticks = iter((100, 101, 102, 103))
        result = self.run_inspect(stat_reader=lambda pid: record(pid, next(ticks)))
        self.assertEqual(result.unavailable, ((42, 4), (42, 6)))

    def test_stale_at_review(self):
        ticks = iter((1, 2, 3, 4, MAX_AGE_NS+2))
        result = self.run_inspect(clock=lambda: next(ticks))
        self.assertEqual(result.candidates, ())
        self.assertIn("tcp-correlation-time-unverified", result.issues)

    def test_future_at_review(self):
        ticks = iter((1, 2, 3, 4, 1))
        result = self.run_inspect(clock=lambda: next(ticks))
        self.assertEqual(result.candidates, ())
        self.assertIn("tcp-correlation-time-unverified", result.issues)

    def test_partial_failure(self):
        def reader(pid, family):
            if family == 6:
                raise PermissionError()
            return HEADER+ROW
        result = self.run_inspect(table_reader=reader)
        self.assertEqual(result.unavailable, ((42, 6),))
        self.assertEqual(len(result.candidates), 1)

    def test_shared_descriptor_not_peer(self):
        result = self.run_inspect(fd_reader=lambda pid: ((3, 42), (4, 42)))
        self.assertEqual(len(result.candidates), 2)
        self.assertIn("tcp-correlation-not-peer-or-consumption-proof", result.issues)
        self.assertIn("tcp-correlation-socket-domain-unverified", result.issues)

    def test_invalid_selection_before_read(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.assertRaises(ValueError):
                inspect(selected, stat_reader=lambda pid: self.fail("Unexpected read"))
