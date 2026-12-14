import json
import unittest
from unittest.mock import patch
from central_de_coisinhas.dbus_collector import collect, arguments, parse_reply, TIMEOUT_NS
from central_de_coisinhas.dbus_context import Scope

NAME = "org.example.Alpha"
BUS = "a"*32


def reply(signature, value):
    return json.dumps({"type": signature, "data": [value]}).encode()


def runner(argv, timeout):
    return {"GetId": reply("s", BUS), "ListNames": reply("as", [NAME, ":1.2"]),
            "ListActivatableNames": reply("as", [NAME])}[argv[-1]]


class DBusCollectorTests(unittest.TestCase):
    def run_collect(self, **kwargs):
        options = dict(runner=runner, clock=lambda: 1)
        options.update(kwargs)
        return collect(Scope.SESSION, (NAME,), **options)

    def test_collection(self):
        calls = []
        def record(argv, timeout):
            calls.append(argv[-1])
            return runner(argv, timeout)
        result = self.run_collect(runner=record)
        self.assertEqual(calls, ["GetId", "ListNames", "ListActivatableNames", "GetId"])
        self.assertTrue(result.context.names[0].listed_owned)
        self.assertTrue(result.context.names[0].listed_activatable)
        self.assertFalse(result.safe_for_mutation)

    def test_arguments(self):
        for scope, flag in ((Scope.SYSTEM, "--system"), (Scope.SESSION, "--user")):
            argv = arguments(scope, "GetId")
            self.assertIn(flag, argv)
            self.assertIn("--no-auto-start", argv)
            self.assertIn("--allow-interactive-authorization=no", argv)
        with self.assertRaises(ValueError):
            arguments(Scope.SYSTEM, "StartServiceByName")

    def test_id_change(self):
        ids = iter((BUS, "b"*32))
        def changed(argv, timeout):
            return reply("s", next(ids)) if argv[-1] == "GetId" else runner(argv, timeout)
        self.assertIsNone(self.run_collect(runner=changed).context)

    def test_failure(self):
        def denied(argv, timeout):
            raise PermissionError()
        self.assertIsNone(self.run_collect(runner=denied).context)

    def test_no_partial_result(self):
        def failed(argv, timeout):
            if argv[-1] == "ListActivatableNames":
                raise TimeoutError()
            return runner(argv, timeout)
        self.assertIsNone(self.run_collect(runner=failed).context)

    def test_deadline(self):
        ticks = iter((0, 1, TIMEOUT_NS))
        self.assertIsNone(self.run_collect(clock=lambda: next(ticks)).context)

    def test_clock_regression(self):
        ticks = iter((5, 4))
        self.assertIsNone(self.run_collect(clock=lambda: next(ticks)).context)

    def test_reply_shape(self):
        for raw in (b'{}', b'{"type":"s","type":"s","data":[]}', b'bad',
                    reply("as", [NAME]), reply("s", "bad"), b'\xff'):
            with self.assertRaises(ValueError):
                parse_reply(raw, "s")

    def test_list_reply(self):
        self.assertEqual(parse_reply(reply("as", [NAME]), "as"), (NAME,))
        for value in ("not-array", [1]):
            with self.assertRaises(ValueError):
                parse_reply(reply("as", value), "as")

    def test_output_limit(self):
        with patch("central_de_coisinhas.dbus_collector.MAX_OUTPUT", 1):
            with self.assertRaises(ValueError):
                parse_reply(reply("s", BUS), "s")

    def test_invalid_selection_before_io(self):
        with self.assertRaises(ValueError):
            collect(Scope.SESSION, (), runner=lambda *args: self.fail("Unexpected query"))

    def test_bad_names(self):
        def invalid(argv, timeout):
            return reply("as", ["bad"]) if argv[-1] == "ListNames" else runner(argv, timeout)
        self.assertIsNone(self.run_collect(runner=invalid).context)
