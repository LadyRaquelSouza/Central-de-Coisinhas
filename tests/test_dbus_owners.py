import json
import unittest
from unittest.mock import patch
from central_de_coisinhas.dbus_owners import collect, owner_arguments, parse_owner
from central_de_coisinhas.dbus_collector import TIMEOUT_NS
from central_de_coisinhas.dbus_context import Scope

A = "org.example.Alpha"
B = "org.example.Beta"
BUS = "a"*32


def reply(value):
    return json.dumps({"type": "s", "data": [value]}).encode()


def runner(argv, timeout):
    return reply(BUS if argv[-1] == "GetId" else ":1.42")


class DBusOwnerTests(unittest.TestCase):
    def run_collect(self, selected=(A,), **kwargs):
        options = dict(runner=runner, clock=lambda: 1)
        options.update(kwargs)
        return collect(Scope.SESSION, selected, **options)

    def test_owner(self):
        result = self.run_collect()
        item, = result.owners
        self.assertEqual((item.name, item.unique_name), (A, ":1.42"))
        self.assertEqual(result.bus_id, BUS)
        self.assertFalse(result.safe_for_mutation)

    def test_arguments(self):
        argv = owner_arguments(Scope.SYSTEM, A)
        self.assertEqual(argv[-3:], ("GetNameOwner", "s", A))
        self.assertIn("--no-auto-start", argv)
        self.assertIn("--allow-interactive-authorization=no", argv)

    def test_changed_owner(self):
        names = iter((":1.42", ":1.43"))
        def changed(argv, timeout):
            return reply(BUS if argv[-1] == "GetId" else next(names))
        result = self.run_collect(runner=changed)
        self.assertEqual(result.owners, ())
        self.assertEqual(result.unavailable, (A,))
        self.assertIn("dbus-owner-changed", result.issues)

    def test_changed_bus(self):
        ids = iter((BUS, "b"*32))
        def changed(argv, timeout):
            return reply(next(ids) if argv[-1] == "GetId" else ":1.42")
        result = self.run_collect(runner=changed)
        self.assertEqual(result.owners, ())
        self.assertIsNone(result.bus_id)

    def test_partial_failure(self):
        def failed(argv, timeout):
            if argv[-1] == A:
                raise PermissionError()
            return runner(argv, timeout)
        result = self.run_collect((A, B), runner=failed)
        self.assertEqual(result.unavailable, (A,))
        self.assertEqual(result.owners[0].name, B)

    def test_aliases_preserved(self):
        result = self.run_collect((A, B))
        self.assertEqual(len(result.owners), 2)
        self.assertEqual(result.owners[0].unique_name, result.owners[1].unique_name)

    def test_bad_reply(self):
        for raw in (reply(A), reply("bad"), reply(None), b"{}", b"\xff",
                    b'{"type":"s","type":"s","data":[":1.2"]}'):
            with self.assertRaises(ValueError):
                parse_owner(raw)

    def test_output_limit(self):
        with patch("central_de_coisinhas.dbus_owners.MAX_OUTPUT", 1):
            with self.assertRaises(ValueError):
                parse_owner(reply(":1.42"))

    def test_deadline(self):
        ticks = iter((0, 1, TIMEOUT_NS))
        result = self.run_collect(clock=lambda: next(ticks))
        self.assertIsNone(result.bus_id)
        self.assertEqual(result.unavailable, (A,))

    def test_clock_regression(self):
        ticks = iter((5, 4))
        self.assertIsNone(self.run_collect(clock=lambda: next(ticks)).bus_id)

    def test_invalid_selection(self):
        for selection in ((), (A, A), (":1.42",), ("org.freedesktop.DBus",),
                          tuple("org.example.N"+str(i) for i in range(33))):
            with self.assertRaises(ValueError):
                self.run_collect(selection, runner=lambda *args: self.fail("Unexpected query"))

    def test_query_sequence(self):
        calls = []
        def record(argv, timeout):
            calls.append(argv[-1])
            return runner(argv, timeout)
        self.run_collect((A, B), runner=record)
        self.assertEqual(calls, ["GetId", A, A, B, B, "GetId"])
