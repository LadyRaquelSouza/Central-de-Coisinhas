import unittest
from dataclasses import replace
from central_de_coisinhas.target_communication import project
from central_de_coisinhas.communication_context import Context
from central_de_coisinhas.core import Scope
from central_de_coisinhas.relation_graph import Node
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.cgroup_units import Match, Correlation
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_correlation import Candidate
from central_de_coisinhas.unix_diag_peers import PeerPair, PeerReview
from central_de_coisinhas.declared_consumers import DeclaredConsumers

A = Node(Scope.SYSTEM, "a.service")
B = Node(Scope.USER, "b.service")
C = Node(Scope.USER, "a.service")
I = Consumer(42, 100)
J = Consumer(43, 101)
L = Candidate(I, 123, 3, DiagRow(10, 1, 1, (1, 2), 20), 1, 5)
R = Candidate(J, 123, 4, DiagRow(20, 1, 1, (3, 4), 10), 2, 6)
BASE = Context(None, PeerReview((PeerPair(L, R),), ()), None,
               Correlation((Match(I, A, True, (1, 3), (4, 6)), Match(J, B, False, (1, 3), (4, 6))), ()),
               None, 6, ("source-gap",))


class TargetContextTests(unittest.TestCase):
    def test_target(self):
        result = project(BASE, A, 6)
        self.assertEqual(result.identities, (I,))
        self.assertEqual(result.unix[0].left_units, (A,))
        self.assertEqual(result.unix[0].right_units, (B,))
        self.assertFalse(result.safe_for_mutation)

    def test_right_target(self):
        result = project(BASE, B, 6)
        self.assertEqual(result.identities, (J,))
        self.assertEqual(result.unix[0].pair, PeerPair(L, R))

    def test_scope(self):
        result = project(BASE, C, 6)
        self.assertEqual(result.identities, ())
        self.assertEqual(result.unix, ())

    def test_ambiguity(self):
        context = replace(BASE, cgroups=Correlation(
            (Match(I, A, True, (1, 3), (4, 6)), Match(I, C, False, (1, 3), (4, 6)), Match(J, B, True, (1, 3), (4, 6))), ()))
        result = project(context, A, 6)
        self.assertEqual(set(result.unix[0].left_units), {A, C})
        self.assertIn("target-context-attribution-ambiguous", result.issues)

    def test_unknown_peer(self):
        context = replace(BASE, cgroups=Correlation((Match(I, A, True, (1, 3), (4, 6)),), ()))
        result = project(context, A, 6)
        self.assertEqual(result.unix[0].right_units, ())
        self.assertIn("target-context-peer-unit-unresolved", result.issues)

    def test_pid_reuse(self):
        context = replace(BASE, cgroups=Correlation(
            (Match(Consumer(42, 999), A, True, (1, 3), (4, 6)),), ()))
        self.assertEqual(project(context, A, 6).unix, ())

    def test_reference(self):
        for now in (5, 7, True, -1):
            with self.assertRaises(ValueError):
                project(BASE, A, now)

    def test_declared_target(self):
        declared = DeclaredConsumers(A, (), ())
        context = replace(BASE, declared=declared)
        self.assertIs(project(context, A, 6).declared, declared)
        self.assertIsNone(project(context, B, 6).declared)

    def test_missing_vs_empty(self):
        result = project(replace(BASE, cgroups=None), A, 6)
        self.assertIsNone(result.memberships)
        self.assertIsNone(result.tcp)
        self.assertEqual(result.unix, ())

    def test_future_socket(self):
        context = replace(BASE, unix=PeerReview((PeerPair(L, replace(R, finished_ns=7)),), ()))
        result = project(context, A, 6)
        self.assertEqual(result.unix, ())
        self.assertIn("target-context-socket-time-unverified", result.issues)

    def test_diagnostics(self):
        result = project(BASE, A, 6)
        self.assertIn("source-gap", result.issues)
        self.assertIn("target-context-direction-unverified", result.issues)

    def test_missing_intervals_excluded(self):
        context = replace(BASE, cgroups=Correlation((Match(I, A, True),), ()))
        result = project(context, A, 6)
        self.assertEqual(result.identities, ())
        self.assertIn("target-context-membership-time-unverified", result.issues)

    def test_future_membership_excluded(self):
        context = replace(BASE, cgroups=Correlation(
            (Match(I, A, True, (1, 7), (4, 6)),), ()))
        self.assertEqual(project(context, A, 6).identities, ())

    def test_invalid_interval(self):
        context = replace(BASE, cgroups=Correlation(
            (Match(I, A, True, (3, 1), (4, 6)),), ()))
        with self.assertRaises(ValueError):
            project(context, A, 6)

    def test_invalid_target(self):
        with self.assertRaises(ValueError):
            project(BASE, "a.service", 6)
