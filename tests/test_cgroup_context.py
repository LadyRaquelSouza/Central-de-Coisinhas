import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.cgroup_context import collect, parse_membership, MAX_CGROUP


def record(pid, ticks=100):
    return str(pid).encode() + b" (test) S " + b" ".join(
        [b"0"] * 18 + [str(ticks).encode()])


class CgroupContextTests(unittest.TestCase):
    def test_unified_path(self):
        self.assertEqual(parse_membership(b"0::/system.slice/example.service\n"),
                         b"/system.slice/example.service")

    def test_root_not_unit(self):
        self.assertEqual(parse_membership(b"0::/\n"), b"/")

    def test_legacy_hybrid_rejected(self):
        for raw in (b"2:cpu:/a\n", b"0::/a\n2:cpu:/a\n", b"0::/a\n0::/b\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_membership(raw)

    def test_invalid_paths(self):
        for raw in (b"0::relative", b"0::/a/../b", b"0::/a//b", b"0::/a/.",
                    b"0::/a\x00", b"0::/a (deleted)", b"x"*(MAX_CGROUP+1)):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                parse_membership(raw)

    def test_consistent_membership(self):
        ticks = iter((1000, 1001))
        result = collect((42,), stat_reader=record,
                         cgroup_reader=lambda pid: b"0::/example.service\n",
                         clock=lambda: next(ticks))
        item = result.observations[0]
        self.assertEqual(item.identity, Consumer(42, 100))
        self.assertEqual(item.path, b"/example.service")
        self.assertEqual((item.started_ns, item.finished_ns), (1000, 1001))
        self.assertIn("cgroup-consumption-unverified", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_migration(self):
        paths = iter((b"0::/a", b"0::/b"))
        result = collect((42,), stat_reader=record,
                         cgroup_reader=lambda pid: next(paths), clock=lambda: 1)
        self.assertEqual(result.observations, ())
        self.assertEqual(result.unavailable, (42,))
        self.assertIn("cgroup-identity-or-membership-changed", result.issues)

    def test_pid_reuse(self):
        records = iter((record(42, 100), record(42, 101)))
        result = collect((42,), stat_reader=lambda pid: next(records),
                         cgroup_reader=lambda pid: b"0::/a", clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations, ())

    def test_permission_failure_partial(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return b"0::/b"
        result = collect((42, 43), stat_reader=record, cgroup_reader=reader,
                         clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations[0].identity.pid, 43)
        self.assertIn("cgroup-observation-unavailable", result.issues)

    def test_clock_reversal(self):
        ticks = iter((2, 1))
        result = collect((42,), stat_reader=record,
                         cgroup_reader=lambda pid: b"0::/a",
                         clock=lambda: next(ticks))
        self.assertEqual(result.unavailable, (42,))

    def test_selection_validated_before_read(self):
        for selected in ((), (42, 42), (True,), tuple(range(1, 34))):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                collect(selected, stat_reader=lambda pid: self.fail("Unexpected read"))
