import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.socket_descriptors import (
    collect, parse_link, validate_sample, MAX_DESCRIPTORS)


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


class SocketDescriptorTests(unittest.TestCase):
    def test_socket_link(self):
        self.assertEqual(parse_link("socket:[123]"), 123)

    def test_other_links_ignored(self):
        for value in ("/tmp/socket", "pipe:[123]", "anon_inode:[eventfd]"):
            self.assertIsNone(parse_link(value))

    def test_invalid_links(self):
        for value in ("socket:[0]", "socket:[-1]", "socket:[abc]",
                      "socket:[18446744073709551616]", "socket:[1]extra"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_link(value)

    def test_sample_bounds(self):
        for sample in (((1, 2), (1, 3)), ((True, 1),), ((1, 0),),
                       ((-1, 2),), tuple((i, 1) for i in range(MAX_DESCRIPTORS+1))):
            with self.subTest(sample=sample[:3]), self.assertRaises(ValueError):
                validate_sample(sample)

    def test_consistent_observation(self):
        ticks = iter((1000, 1001))
        result = collect((42,), stat_reader=record,
                         fd_reader=lambda pid: ((4, 22), (3, 22)),
                         clock=lambda: next(ticks))
        item = result.observations[0]
        self.assertEqual(item.identity, Consumer(42, 100))
        self.assertEqual(item.descriptors, ((3, 22), (4, 22)))
        self.assertEqual((item.started_ns, item.finished_ns), (1000, 1001))
        self.assertIn("socket-peer-unverified", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_empty_sample_not_proof(self):
        result = collect((42,), stat_reader=record, fd_reader=lambda pid: (),
                         clock=lambda: 1)
        self.assertEqual(result.observations[0].descriptors, ())
        self.assertIn("socket-descriptor-coverage-incomplete", result.issues)

    def test_descriptor_change(self):
        samples = iter((((3, 22),), ((3, 23),)))
        result = collect((42,), stat_reader=record,
                         fd_reader=lambda pid: next(samples), clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations, ())
        self.assertIn("socket-descriptor-or-identity-changed", result.issues)

    def test_pid_reuse(self):
        samples = iter((record(42, 100), record(42, 101)))
        result = collect((42,), stat_reader=lambda pid: next(samples),
                         fd_reader=lambda pid: ((3, 22),), clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))

    def test_shared_inode_not_peer(self):
        result = collect((42, 43), stat_reader=record,
                         fd_reader=lambda pid: ((3, 22),), clock=lambda: 1)
        self.assertEqual(len(result.observations), 2)
        self.assertIn("socket-peer-unverified", result.issues)
        self.assertIn("socket-traffic-unverified", result.issues)

    def test_permission_failure(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return ((3, 22),)
        result = collect((42, 43), stat_reader=record, fd_reader=reader, clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations[0].identity.pid, 43)

    def test_invalid_selection_before_read(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                collect(selected, stat_reader=lambda pid: self.fail("Unexpected read"))

    def test_clock_reversal(self):
        ticks = iter((2, 1))
        result = collect((42,), stat_reader=record, fd_reader=lambda pid: (),
                         clock=lambda: next(ticks))
        self.assertEqual(result.unavailable, (42,))
