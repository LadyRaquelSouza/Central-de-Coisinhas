import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.relation_graph import Graph, Node, Edge
from central_de_coisinhas.declared_consumers import derive, DeclaredLink, DEPENDENCIES
from central_de_coisinhas.relation_impact import INVERSE


class DeclaredConsumersTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = (Node(Scope.USER, n + ".service") for n in "abc")
        self.alias = Node(Scope.USER, "alias.service")

    def graph(self, *edges, aliases=(), observed=None, issues=()):
        nodes = (self.a, self.b, self.c)
        return Graph(nodes, aliases, tuple(edges),
                     nodes if observed is None else observed, issues)

    def test_direct_dependencies_keep_types(self):
        g = self.graph(*(Edge(self.b, k, self.a) for k in DEPENDENCIES))
        result = derive(g, self.a)
        self.assertEqual(result.consumers, (self.b,))
        self.assertEqual({x.relation for x in result.links}, DEPENDENCIES)
        self.assertFalse(result.safe_for_mutation)

    def test_inverse_deduplication(self):
        edges = [Edge(self.b, k, self.a) for k in DEPENDENCIES]
        edges += [Edge(self.a, k, self.b) for k, v in INVERSE.items()
                  if v in DEPENDENCIES]
        result = derive(self.graph(*edges), self.a)
        self.assertEqual(len(result.links), len(DEPENDENCIES))

    def test_direction_and_no_transitive_claim(self):
        g = self.graph(Edge(self.b, "Requires", self.a),
                       Edge(self.c, "Requires", self.b),
                       Edge(self.a, "Wants", self.c))
        self.assertEqual(derive(g, self.a).consumers, (self.b,))

    def test_ordering_and_other_context_not_consumers(self):
        g = self.graph(*(Edge(self.b, k, self.a) for k in
                         ("After", "Before", "Conflicts", "Triggers",
                          "Upholds", "PropagatesStopTo")))
        result = derive(g, self.a)
        self.assertEqual(result.links, ())
        self.assertIn("declared-consumer-no-links-not-proof-of-absence", result.issues)

    def test_alias_target(self):
        g = self.graph(Edge(self.b, "Requires", self.a),
                       aliases=((self.alias, self.a),))
        result = derive(g, self.alias)
        self.assertEqual(result.target, self.a)
        self.assertEqual(result.links, (DeclaredLink(self.a, self.b, "Requires"),))

    def test_unobserved_identity_retained(self):
        g = self.graph(Edge(self.b, "Requires", self.a), observed=(self.a,))
        result = derive(g, self.a)
        self.assertEqual(result.consumers, (self.b,))
        self.assertIn("declared-consumer-identity-incomplete", result.issues)

    def test_self_relation_preserved(self):
        result = derive(self.graph(Edge(self.a, "PartOf", self.a)), self.a)
        self.assertEqual(len(result.links), 1)
        self.assertEqual(result.consumers, ())
        self.assertIn("declared-consumer-self-relation", result.issues)

    def test_unknown_target_and_diagnostics(self):
        result = derive(self.graph(issues=("partial",)),
                        Node(Scope.SYSTEM, "unknown.service"))
        self.assertIn("partial", result.issues)
        self.assertIn("impact-target-unknown", result.issues)
        self.assertIn("declared-consumer-graph-freshness-unverified", result.issues)
        self.assertIn("declared-consumer-live-use-unverified", result.issues)

    def test_cross_scope_edge_rejected(self):
        with self.assertRaises(ValueError):
            derive(self.graph(Edge(self.a, "Requires",
                                   Node(Scope.SYSTEM, "b.service"))), self.a)
