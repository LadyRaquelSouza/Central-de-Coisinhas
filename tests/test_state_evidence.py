import unittest
from central_de_coisinhas.core import Scope, Runtime
from central_de_coisinhas.relation_graph import Node, Graph
from central_de_coisinhas.state_evidence import StateEvidence, review, MAX_AGE_NS


class StateEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.a = Node(Scope.USER, "a.service")
        self.b = Node(Scope.USER, "b.service")
        self.alias = Node(Scope.USER, "alias.service")
        self.now = MAX_AGE_NS * 2
        self.graph = Graph((self.a, self.b), ((self.alias, self.a),),
                           (), (self.a, self.b), ())

    def evidence(self, requested=None, canonical=None, runtime=Runtime.ACTIVE,
                 started=None, finished=None):
        return StateEvidence(requested or self.a, canonical or self.a, runtime,
                             self.now - 1 if started is None else started,
                             self.now if finished is None else finished)

    def test_recent_alias(self):
        result = review(self.graph, (self.evidence(requested=self.alias),), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.ACTIVE)
        self.assertEqual(dict(result.states)[self.b], Runtime.UNKNOWN)
        self.assertIn("state-coverage-incomplete", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_stale_from_start(self):
        result = review(self.graph, (self.evidence(
            started=self.now-MAX_AGE_NS-1),), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)
        self.assertIn("state-stale-observation", result.issues)

    def test_boundary(self):
        result = review(self.graph, (self.evidence(
            started=self.now-MAX_AGE_NS),), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.ACTIVE)

    def test_future(self):
        result = review(self.graph, (self.evidence(finished=self.now+1),), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)
        self.assertIn("state-future-observation", result.issues)

    def test_conflicting_identity(self):
        result = review(self.graph, (self.evidence(),
            self.evidence(canonical=self.b)), self.now)
        self.assertTrue(all(v is Runtime.UNKNOWN for _, v in result.states))
        self.assertIn("state-identity-unverified", result.issues)

    def test_duplicate_alias_evidence(self):
        result = review(self.graph, (self.evidence(),
            self.evidence(requested=self.alias, runtime=Runtime.INACTIVE)), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)
        self.assertIn("state-duplicate-evidence", result.issues)

    def test_unobserved_graph_node(self):
        graph = Graph((self.a,), (), (), (), ("partial",))
        result = review(graph, (self.evidence(),), self.now)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)
        self.assertIn("partial", result.issues)

    def test_unstable(self):
        result = review(self.graph, (self.evidence(runtime=Runtime.TRANSITIONING),),
                        self.now)
        self.assertIn("state-unstable-or-unavailable", result.issues)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)

    def test_invalid_interval(self):
        with self.assertRaises(ValueError):
            review(self.graph, (self.evidence(started=self.now+1),), self.now)

    def test_complete_still_not_authorization(self):
        result = review(self.graph, (self.evidence(),
            self.evidence(requested=self.b, canonical=self.b,
                          runtime=Runtime.INACTIVE)), self.now)
        self.assertNotIn("state-coverage-incomplete", result.issues)
        self.assertIn("state-source-unauthenticated", result.issues)
        self.assertIn("state-clock-domain-unverified", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_cross_scope_identity(self):
        result = review(self.graph, (self.evidence(
            canonical=Node(Scope.SYSTEM, "a.service")),), self.now)
        self.assertIn("state-identity-unverified", result.issues)
        self.assertEqual(dict(result.states)[self.a], Runtime.UNKNOWN)
