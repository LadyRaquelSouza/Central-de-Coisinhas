import unittest
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.process_identity import collect, parse_stat, MAX_STAT, MAX_SELECTION


def record(pid=42, ticks=100, name=b"example", state=b"S"):
    return str(pid).encode() + b" (" + name + b") " + b" ".join(
        [state] + [b"0"] * 18 + [str(ticks).encode()] + [b"0"] * 30) + b"\n"


class ProcessIdentityTests(unittest.TestCase):
    def test_field_22(self):
        self.assertEqual(parse_stat(42, record()), Consumer(42, 100))

    def test_arbitrary_comm(self):
        self.assertEqual(parse_stat(42, record(name=b"a ) b (\n\xff")),
                         Consumer(42, 100))

    def test_invalid_pid(self):
        for pid in (True, 0, -1, 2**31):
            with self.subTest(pid=pid), self.assertRaises(ValueError):
                parse_stat(pid, record())

    def test_mismatched_pid(self):
        with self.assertRaises(ValueError):
            parse_stat(43, record())

    def test_malformed_or_oversized_stat(self):
        for raw in (b"42 (x) S", b"x"* (MAX_STAT+1),
                    record(ticks=-1), record(ticks=2**64)):
            with self.subTest(raw=raw[:60]), self.assertRaises(ValueError):
                parse_stat(42, raw)

    def test_dead_process(self):
        for state in (b"Z", b"X", b"x"):
            with self.subTest(state=state), self.assertRaises(ValueError):
                parse_stat(42, record(state=state))

    def test_consistent_observation(self):
        ticks = iter((1000, 1001))
        result = collect((42,), reader=lambda pid: record(pid),
                         clock=lambda: next(ticks))
        item = result.observations[0]
        self.assertEqual(item.identity, Consumer(42, 100))
        self.assertEqual((item.started_ns, item.finished_ns), (1000, 1001))
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("process-boot-namespace-unverified", result.issues)

    def test_pid_reuse(self):
        records = iter((record(ticks=100), record(ticks=101)))
        result = collect((42,), reader=lambda pid: next(records), clock=lambda: 1)
        self.assertEqual(result.observations, ())
        self.assertEqual(result.unavailable, (42,))
        self.assertIn("process-identity-changed", result.issues)

    def test_disappearing_process(self):
        reads = iter((record(), None))
        def reader(pid):
            raw = next(reads)
            if raw is None:
                raise ProcessLookupError()
            return raw
        result = collect((42,), reader=reader, clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations, ())

    def test_permission_denied_preserves_other_observation(self):
        def reader(pid):
            if pid == 42:
                raise PermissionError()
            return record(pid)
        result = collect((42, 43), reader=reader, clock=lambda: 1)
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations[0].identity, Consumer(43, 100))
        self.assertIn("process-observation-unavailable", result.issues)

    def test_invalid_selection_before_read(self):
        for selected in ((), (42, 42), (42, True), tuple(range(1, MAX_SELECTION+2))):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                collect(selected, reader=lambda pid: self.fail("Unexpected read"))

    def test_clock_reversal(self):
        ticks = iter((2, 1))
        result = collect((42,), reader=lambda pid: record(pid),
                         clock=lambda: next(ticks))
        self.assertEqual(result.unavailable, (42,))
        self.assertEqual(result.observations, ())
