import unittest
from central_de_coisinhas.core import Observation, Runtime, Startup, Scope
from central_de_coisinhas.validation_systemd import collect, TARGETS


class SystemdValidationTests(unittest.TestCase):
    def test_canonical_reference_target(self):
        self.assertEqual(TARGETS[0].identifier, "dbus-broker.service")
        self.assertEqual(TARGETS[0].scope, Scope.USER)

    def test_fixed_targets_and_minimized_report(self):
        calls = []
        class Observer:
            def observe(self, resource):
                calls.append(resource)
                return Observation(resource, Runtime.ACTIVE, Startup.STATIC, frozenset())
        result = collect(observer=Observer())
        self.assertEqual(tuple(calls), TARGETS)
        self.assertFalse(result["safe_for_mutation"])
        self.assertEqual(result["checks"]["user"]["runtime"], "active")
        self.assertNotIn(TARGETS[0].identifier, repr(result))

    def test_failure_does_not_prevent_other_scope(self):
        class Observer:
            def observe(self, resource):
                if resource.scope is Scope.USER:
                    raise OSError("private detail")
                return Observation(resource, Runtime.ACTIVE, Startup.STATIC, frozenset())
        result = collect(observer=Observer())
        self.assertEqual(result["checks"]["user"]["runtime"], "unavailable")
        self.assertEqual(result["checks"]["system"]["runtime"], "active")
        self.assertNotIn("private detail", repr(result))

    def test_mismatched_resource(self):
        class Observer:
            def observe(self, resource):
                return Observation(TARGETS[1], Runtime.ACTIVE, Startup.STATIC, frozenset())
        self.assertEqual(collect(observer=Observer())["checks"]["user"]["runtime"], "unavailable")
