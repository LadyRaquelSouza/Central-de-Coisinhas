import unittest
from types import SimpleNamespace

from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.validation_dbus import TARGET, collect


class DBusValidationTests(unittest.TestCase):
    def test_success_hides_private_context_and_uses_fixed_target(self):
        calls = []
        private = "private-bus-id-and-service-name"
        def collector(scope, selected):
            calls.append((scope, selected))
            return SimpleNamespace(context=SimpleNamespace(recent=True,
                        bus_id=private, names=(private,)))
        result = collect(collector=collector)
        self.assertEqual(calls, [(Scope.SESSION, (TARGET,))])
        self.assertEqual(result["status"], "reviewed-descriptive-only")
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn(private, repr(result))
        self.assertNotIn(TARGET, repr(result))

    def test_missing_context(self):
        result = collect(collector=lambda *args: SimpleNamespace(context=None))
        self.assertEqual(result["status"], "unavailable")

    def test_stale_context(self):
        result = collect(collector=lambda *args: SimpleNamespace(
            context=SimpleNamespace(recent=False)))
        self.assertEqual(result["status"], "stale")

    def test_error_details_are_suppressed(self):
        def fail(*args):
            raise OSError("private error detail")
        result = collect(collector=fail)
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("private error detail", repr(result))
