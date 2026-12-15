import json
import unittest
from central_de_coisinhas.dbus_processes import collect, pid_arguments, parse_pid
from central_de_coisinhas.dbus_collector import TIMEOUT_NS
from central_de_coisinhas.dbus_context import Scope

A = "org.example.Alpha"
B = "org.example.Beta"
BUS = "a"*32


def reply(signature, value):
    return json.dumps({"type": signature, "data": [value]}).encode()


def runner(argv, timeout):
    if argv[-1] == "GetId":
        return reply("s", BUS)
    if argv[-3] == "GetNameOwner":
        return reply("s", ":1.42")
    return reply("u", 42)


def record(pid, ticks=100):
    return str(pid).encode()+b" (test) S "+b" ".join(
        [b"0"]*18+[str(ticks).encode()])


class DBusProcessTests(unittest.TestCase):
    def run_collect(self, selected=(A,), **kwargs):
        options = dict(runner=runner, stat_reader=record, clock=lambda: 1)
        options.update(kwargs)
        return collect(Scope.SESSION, selected, **options)

    def test_candidate(self):
        result = self.run_collect()
        item, = result.candidates
        self.assertEqual((item.name, item.unique_name, item.identity.pid,
                          item.identity.start_ticks), (A, ":1.42", 42, 100))
        self.assertEqual(result.bus_id, BUS)
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("dbus-process-pid-namespace-unverified", result.issues)

    def test_arguments(self):
        argv = pid_arguments(Scope.SYSTEM, ":1.42")
        self.assertEqual(argv[-3:], ("GetConnectionUnixProcessID", "s", ":1.42"))
        self.assertIn("--auto-start=no", argv)
        with self.assertRaises(ValueError):
            pid_arguments(Scope.SYSTEM, A)

    def test_invalid_pid(self):
        for value in (0, -1, True, 2**31, "42", 42.0, None):
            with self.assertRaises(ValueError):
                parse_pid(reply("u", value))
        with self.assertRaises(ValueError):
            parse_pid(reply("s", 42))

    def test_owner_change(self):
        owners = iter((":1.42", ":1.43"))
        def changed(argv, timeout):
            return reply("s", next(owners)) if argv[-1] == A else runner(argv, timeout)
        result = self.run_collect(runner=changed)
        self.assertEqual(result.unavailable, (A,))
        self.assertEqual(result.candidates, ())

    def test_pid_change(self):
        pids = iter((42, 43))
        def changed(argv, timeout):
            return reply("u", next(pids)) if argv[-1] == ":1.42" else runner(argv, timeout)
        self.assertEqual(self.run_collect(runner=changed).unavailable, (A,))

    def test_pid_reuse(self):
        ticks = iter((100, 101))
        result = self.run_collect(stat_reader=lambda pid: record(pid, next(ticks)))
        self.assertEqual(result.candidates, ())
        self.assertIn("dbus-process-sample-changed", result.issues)

    def test_process_unavailable(self):
        def missing(pid):
            raise FileNotFoundError()
        result = self.run_collect(stat_reader=missing)
        self.assertEqual(result.unavailable, (A,))

    def test_bus_change(self):
        ids = iter((BUS, "b"*32))
        def changed(argv, timeout):
            return reply("s", next(ids)) if argv[-1] == "GetId" else runner(argv, timeout)
        result = self.run_collect(runner=changed)
        self.assertIsNone(result.bus_id)
        self.assertEqual(result.candidates, ())

    def test_partial_failure(self):
        def failed(argv, timeout):
            if argv[-1] == A:
                raise PermissionError()
            return runner(argv, timeout)
        result = self.run_collect((A, B), runner=failed)
        self.assertEqual(result.unavailable, (A,))
        self.assertEqual(result.candidates[0].name, B)

    def test_aliases(self):
        result = self.run_collect((A, B))
        self.assertEqual(len(result.candidates), 2)
        self.assertEqual(result.candidates[0].identity, result.candidates[1].identity)

    def test_deadline(self):
        ticks = iter((0, 1, TIMEOUT_NS))
        result = self.run_collect(clock=lambda: next(ticks))
        self.assertIsNone(result.bus_id)

    def test_invalid_selection(self):
        for selection in ((), (A, A), (":1.42",), ("org.freedesktop.DBus",),
                          tuple("org.example.N"+str(i) for i in range(33))):
            with self.assertRaises(ValueError):
                self.run_collect(selection, runner=lambda *args: self.fail("Unexpected query"))

    def test_query_order(self):
        calls = []
        def traced(argv, timeout):
            calls.append(argv[-1])
            return runner(argv, timeout)
        def stat_reader(pid):
            calls.append(pid)
            return record(pid)
        self.run_collect(runner=traced, stat_reader=stat_reader)
        self.assertEqual(calls, ["GetId", A, ":1.42", 42, ":1.42", A, 42, "GetId"])
