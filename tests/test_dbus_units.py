import unittest
from dataclasses import replace
from central_de_coisinhas.dbus_units import review
from central_de_coisinhas.dbus_processes import Candidate, Collection
from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.core import Scope as UnitScope
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.relation_graph import Node
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.cgroup_units import UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.state_evidence import MAX_AGE_NS

ID = Consumer(42, 100)
A = Node(UnitScope.SYSTEM, "a.service")
B = Node(UnitScope.USER, "b.service")
PATH = b"/system.slice/a.service"
C = Candidate("org.example.Alpha", ":1.42", ID, 1, 2)
BUS = Collection(Scope.SESSION, "a"*32, (C,), (), ("bus-gap",))
P = Membership(ID, PATH, 3, 4)
U = UnitCgroup(A, PATH, 5, 6)


def run(bus=BUS, processes=(P,), units=(U,), now=6):
    return review(bus, MembershipBatch(processes, (), ("process-gap",)),
                  UnitCgroupBatch(units, ("unit-gap",)), now)


class DBusUnitTests(unittest.TestCase):
    def test_exact(self):
        result = run()
        match, = result.matches
        self.assertEqual((match.name, match.node, match.identity, match.exact),
                         (C.name, A, ID, True))
        self.assertFalse(result.safe_for_mutation)

    def test_intervals_preserved(self):
        match, = run().matches
        self.assertEqual((match.dbus_interval, match.membership_interval,
                          match.unit_interval), ((1, 2), (3, 4), (5, 6)))

    def test_descendant(self):
        match, = run(processes=(replace(P, path=PATH+b"/worker"),)).matches
        self.assertFalse(match.exact)

    def test_multiple_scopes(self):
        result = run(units=(U, UnitCgroup(B, b"/system.slice", 5, 6)))
        self.assertEqual({m.node for m in result.matches}, {A, B})
        self.assertIn("dbus-unit-multiple-candidates", result.issues)

    def test_reused_pid(self):
        result = run(processes=(replace(P, identity=Consumer(42, 101)),))
        self.assertEqual(result.matches, ())

    def test_stale_or_future(self):
        for now in (1, MAX_AGE_NS+2):
            self.assertEqual(run(now=now).matches, ())

    def test_aliases(self):
        alias = replace(C, name="org.example.Beta")
        result = run(bus=replace(BUS, candidates=(C, alias)))
        self.assertEqual(len(result.matches), 2)

    def test_conflicting_owner(self):
        alias = replace(C, name="org.example.Beta", identity=Consumer(43, 101))
        result = run(bus=replace(BUS, candidates=(C, alias)))
        self.assertEqual(result.matches, ())
        self.assertIn("dbus-unit-owner-identity-conflict", result.issues)

    def test_invalid(self):
        for bus in (replace(BUS, bus_id=None), replace(BUS, bus_id="bad"),
                    replace(BUS, candidates=(C, C)),
                    replace(BUS, candidates=(replace(C, unique_name="bad"),))):
            with self.assertRaises(ValueError):
                run(bus=bus)

    def test_unavailable_bus(self):
        result = run(bus=replace(BUS, bus_id=None, candidates=()))
        self.assertEqual(result.matches, ())
        self.assertIn("dbus-unit-bus-unavailable", result.issues)

    def test_missing_context(self):
        for result in (run(processes=()), run(units=())):
            self.assertEqual(result.matches, ())
            self.assertIn("dbus-unit-no-matches-not-proof-of-absence", result.issues)

    def test_diagnostics(self):
        result = run()
        for issue in ("bus-gap", "process-gap", "unit-gap",
                      "dbus-unit-not-consumption-proof",
                      "dbus-unit-simultaneity-unverified"):
            self.assertIn(issue, result.issues)
