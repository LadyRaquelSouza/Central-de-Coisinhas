import unittest
from dataclasses import replace
from unittest.mock import patch
from central_de_coisinhas.dbus_context import Scope, Snapshot, review, valid_name, valid_bus_id
from central_de_coisinhas.state_evidence import MAX_AGE_NS

A = "org.example.Alpha"
B = "org.example.Beta"
C = "org.example.Gamma"
D = "org.example.Delta"
BASE = Snapshot(Scope.SESSION, "a"*32, (A, B, ":1.42"), (B, C), 1, 2)


class DBusContextTests(unittest.TestCase):
    def test_distinct_categories(self):
        result = review(BASE, (A, B, C, D), 2)
        self.assertEqual(tuple((n.listed_owned, n.listed_activatable) for n in result.names),
                         ((True, False), (True, True), (False, True), (False, False)))
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("dbus-context-unlisted-not-proof-of-absence", result.issues)

    def test_scope(self):
        self.assertEqual(review(replace(BASE, scope=Scope.SYSTEM), (A,), 2).scope, Scope.SYSTEM)

    def test_selected_only(self):
        result = review(BASE, (C,), 2)
        self.assertEqual(tuple(n.name for n in result.names), (C,))
        self.assertIn("dbus-context-not-consumption-proof", result.issues)

    def test_valid_names(self):
        for value in ("org.example.A", "_foo.bar-1", "a.b_c"):
            self.assertTrue(valid_name(value))
        self.assertTrue(valid_name(":1.42", True))
        self.assertFalse(valid_name(":1.42"))

    def test_invalid_names(self):
        for value in ("foo", ".foo.bar", "foo..bar", "1foo.bar", "foo.1bar",
                      "foo.é", "foo.bar\n", "a."+"b"*254, None):
            self.assertFalse(valid_name(value))

    def test_bus_id(self):
        self.assertTrue(valid_bus_id("AB"*16))
        for value in ("x"*32, "a"*31, None):
            self.assertFalse(valid_bus_id(value))

    def test_invalid_snapshot(self):
        for snapshot in (replace(BASE, scope="session"), replace(BASE, bus_id="bad"),
                         replace(BASE, started_ns=3), replace(BASE, started_ns=True)):
            with self.assertRaises(ValueError):
                review(snapshot, (A,), 2)

    def test_stale_and_future(self):
        for now in (1, MAX_AGE_NS+2):
            result = review(BASE, (A,), now)
            self.assertFalse(result.recent)
            self.assertIn("dbus-context-time-unverified", result.issues)
        self.assertTrue(review(BASE, (A,), 2).recent)

    def test_invalid_selection(self):
        for selected in ((), (A, A), (":1.42",), ("org.freedesktop.DBus",),
                         tuple("org.example.N"+str(i) for i in range(33))):
            with self.assertRaises(ValueError):
                review(BASE, selected, 2)

    def test_invalid_lists(self):
        for snapshot in (replace(BASE, owned=(A, A)), replace(BASE, activatable=(":1.42",)),
                         replace(BASE, owned=("bad",)), replace(BASE, owned=[A])):
            with self.assertRaises(ValueError):
                review(snapshot, (A,), 2)

    def test_list_limit(self):
        with patch("central_de_coisinhas.dbus_context.MAX_NAMES", 1):
            with self.assertRaises(ValueError):
                review(BASE, (A,), 2)

    def test_empty_lists(self):
        result = review(replace(BASE, owned=(), activatable=()), (A,), 2)
        self.assertFalse(result.names[0].listed_owned)
        self.assertFalse(result.names[0].listed_activatable)
        self.assertIn("dbus-context-coverage-incomplete", result.issues)
