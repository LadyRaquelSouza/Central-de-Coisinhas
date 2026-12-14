import unittest
from dataclasses import replace
from central_de_coisinhas.communication_impact import review
from central_de_coisinhas.communication_context import Context
from central_de_coisinhas.core import Scope, Action, Runtime
from central_de_coisinhas.relation_graph import Node, Graph, Edge
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.cgroup_units import Match, Correlation
from central_de_coisinhas.unix_diag import DiagRow
from central_de_coisinhas.unix_diag_correlation import Candidate
from central_de_coisinhas.unix_diag_peers import PeerPair, PeerReview

A = Node(Scope.SYSTEM, "a.service")
B = Node(Scope.USER, "b.service")
C = Node(Scope.SYSTEM, "c.service")
ALIAS = Node(Scope.SYSTEM, "alias.service")
I = Consumer(42, 100)
J = Consumer(43, 101)
L = Candidate(I, 123, 3, DiagRow(10, 1, 1, (1, 2), 20), 1, 5)
R = Candidate(J, 123, 4, DiagRow(20, 1, 1, (3, 4), 10), 2, 6)
GRAPH = Graph(tuple(sorted((A, B, C))), ((ALIAS, A),),
              (Edge(C, "Requires", A),), tuple(sorted((A, B, C))), ())
BASE = Context(None, PeerReview((PeerPair(L, R),), ()), None,
               Correlation((Match(I, A, True, (1, 3), (4, 6)), Match(J, B, False, (1, 3), (4, 6))), ()),
               None, 6, ("source-gap",))


class CommunicationImpactTests(unittest.TestCase):
    def run_review(self, context=BASE, target=A, now=6, action=Action.STOP, **kwargs):
        return review(GRAPH, target, action, now, context, **kwargs)

    def test_independent_views(self):
        result = self.run_review()
        rows = {r.node: r for r in result.contextual_units}
        self.assertTrue(rows[C].graph_affected)
        self.assertFalse(rows[C].unix_association)
        self.assertTrue(rows[B].unix_association)
        self.assertFalse(rows[B].graph_affected)
        self.assertNotIn(B, result.impact.affected)
        self.assertFalse(result.safe_for_mutation)

    def test_missing_context(self):
        result = self.run_review(None)
        self.assertIsNone(result.communication)
        self.assertIn(C, result.impact.affected)
        self.assertIn("communication-impact-context-not-supplied", result.issues)

    def test_reference_mismatch(self):
        for now in (5, 7):
            result = self.run_review(now=now)
            self.assertIsNone(result.communication)
            self.assertIn("communication-impact-reference-mismatch", result.issues)
            self.assertIn("source-gap", result.issues)

    def test_alias(self):
        result = self.run_review(target=ALIAS)
        self.assertEqual(result.communication.target, A)
        self.assertEqual(result.impact.target, A)

    def test_same_side_alternative_not_remote(self):
        context = replace(BASE, cgroups=Correlation(
            (Match(I, A, True, (1, 3), (4, 6)), Match(I, C, False, (1, 3), (4, 6)), Match(J, B, True, (1, 3), (4, 6))), ()))
        rows = {r.node: r for r in self.run_review(context).contextual_units}
        self.assertFalse(rows[C].unix_association)

    def test_unknown_peer(self):
        context = replace(BASE, cgroups=Correlation((Match(I, A, True, (1, 3), (4, 6)),), ()))
        result = self.run_review(context)
        self.assertEqual(len(result.communication.unix), 1)
        self.assertNotIn(B, {r.node for r in result.contextual_units})
        self.assertIn("target-context-peer-unit-unresolved", result.issues)

    def test_graph_unobserved_peer(self):
        graph = replace(GRAPH, observed=(A, C))
        result = review(graph, A, Action.STOP, 6, BASE)
        self.assertIn("communication-impact-peer-outside-observed-graph", result.issues)
        self.assertIn(B, {r.node for r in result.contextual_units})

    def test_states_do_not_remove_associations(self):
        result = self.run_review(states=((B, Runtime.INACTIVE),))
        self.assertTrue(next(r for r in result.contextual_units if r.node == B).unix_association)

    def test_reverse(self):
        result = self.run_review(target=B)
        self.assertTrue(next(r for r in result.contextual_units if r.node == A).unix_association)

    def test_action_separation(self):
        result = self.run_review(action=Action.DISABLE)
        self.assertEqual(result.impact.action, Action.DISABLE)
        self.assertIn("communication-impact-associations-not-dependencies", result.issues)

    def test_bad_inputs(self):
        for now in (-1, True):
            with self.assertRaises(ValueError):
                self.run_review(now=now)
        with self.assertRaises(ValueError):
            self.run_review(object())

    def test_graph_view_unchanged(self):
        self.assertEqual(self.run_review().impact, self.run_review(None).impact)
