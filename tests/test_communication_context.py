import unittest
from central_de_coisinhas.communication_context import review
from central_de_coisinhas.tcp_correlation import Correlation as TCP
from central_de_coisinhas.unix_diag_correlation import Correlation as UNIX
from central_de_coisinhas.dbus_processes import Collection, Candidate
from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.cgroup_units import UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.core import Scope as UnitScope
from central_de_coisinhas.relation_graph import Node
from central_de_coisinhas.declared_consumers import DeclaredConsumers, DeclaredLink
from central_de_coisinhas.state_evidence import MAX_AGE_NS

ID = Consumer(42, 100)
NODE = Node(UnitScope.SYSTEM, "a.service")
OTHER = Node(UnitScope.SYSTEM, "b.service")
BUS = Collection(Scope.SYSTEM, "a"*32,
                 (Candidate("org.example.Alpha", ":1.42", ID, 1, 2),), (), ("bus-gap",))
P = MembershipBatch((Membership(ID, b"/a", 3, 4),), (), ("process-gap",))
U = UnitCgroupBatch((UnitCgroup(NODE, b"/a", 5, 6),), ("unit-gap",))
D = DeclaredConsumers(NODE, (DeclaredLink(NODE, OTHER, "Requires"),), ("declared-gap",))


class CommunicationContextTests(unittest.TestCase):
    def test_missing_sources(self):
        result = review(6)
        self.assertIsNone(result.tcp)
        self.assertIsNone(result.unix)
        self.assertIsNone(result.dbus)
        self.assertIsNone(result.cgroups)
        self.assertIsNone(result.declared)
        self.assertFalse(result.safe_for_mutation)

    def test_empty_distinct_from_missing(self):
        result = review(6, tcp=TCP((), (), ()), unix=UNIX((), (), ()))
        self.assertEqual(result.tcp.pairs, ())
        self.assertEqual(result.unix.pairs, ())
        self.assertIsNone(result.dbus)

    def test_full_context(self):
        result = review(6, tcp=TCP((), (), ("tcp-gap",)),
                        unix=UNIX((), (), ("unix-gap",)), bus=BUS,
                        processes=P, units=U, declared=D)
        self.assertEqual(result.dbus.matches[0].node, NODE)
        self.assertEqual(result.cgroups.matches[0].identity, ID)
        self.assertIs(result.declared, D)
        self.assertEqual(result.reviewed_ns, 6)
        self.assertFalse(result.safe_for_mutation)

    def test_original_intervals(self):
        match, = review(6, bus=BUS, processes=P, units=U).dbus.matches
        self.assertEqual((match.dbus_interval, match.membership_interval,
                          match.unit_interval), ((1, 2), (3, 4), (5, 6)))

    def test_stale(self):
        result = review(MAX_AGE_NS+7, bus=BUS, processes=P, units=U, declared=D)
        self.assertEqual(result.dbus.matches, ())
        self.assertEqual(result.cgroups.matches, ())
        self.assertIs(result.declared, D)
        self.assertIn("communication-context-declared-freshness-unverified", result.issues)

    def test_partial_context(self):
        result = review(6, bus=BUS, processes=P)
        self.assertIsNone(result.dbus)
        self.assertIsNone(result.cgroups)
        self.assertIn("bus-gap", result.issues)
        self.assertIn("process-gap", result.issues)

    def test_cgroups_without_bus(self):
        result = review(6, processes=P, units=U)
        self.assertEqual(len(result.cgroups.matches), 1)
        self.assertIsNone(result.dbus)

    def test_diagnostics(self):
        result = review(6, tcp=TCP((), (), ("shared",)),
                        unix=UNIX((), (), ("shared",)), bus=BUS,
                        processes=P, units=U, declared=D)
        self.assertEqual(result.issues.count("shared"), 1)
        for issue in ("bus-gap", "process-gap", "unit-gap", "declared-gap",
                      "communication-context-no-consumption-direction"):
            self.assertIn(issue, result.issues)

    def test_bad_time(self):
        for value in (-1, True, None):
            with self.assertRaises(ValueError):
                review(value)

    def test_bad_source(self):
        for key in ("tcp", "unix", "bus", "processes", "units", "declared"):
            with self.assertRaises(ValueError):
                review(6, **{key: object()})

    def test_future(self):
        result = review(0, bus=BUS, processes=P, units=U)
        self.assertEqual(result.dbus.matches, ())
        self.assertEqual(result.cgroups.matches, ())

    def test_declared_only(self):
        result = review(6, declared=D)
        self.assertEqual(result.declared.links, D.links)
        self.assertIsNone(result.tcp)
        self.assertIn("communication-context-not-mutation-authorization", result.issues)
