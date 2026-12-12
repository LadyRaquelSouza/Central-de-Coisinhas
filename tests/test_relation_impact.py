import unittest
from central_de_coisinhas.core import Scope, Action
from central_de_coisinhas.relation_graph import Node, Edge, Graph
from central_de_coisinhas.relation_impact import analyze


class ImpactTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = (Node(Scope.USER, x + ".service") for x in ("a", "b", "c"))

    def graph(self, edges=(), issues=(), observed=None, aliases=()):
        nodes = (self.a, self.b, self.c)
        return Graph(nodes, aliases, tuple(edges), nodes if observed is None else observed, issues)

    def test_stop_transitive_shared_dependency(self):
        graph = self.graph((Edge(self.a, "Requires", self.b), Edge(self.c, "BindsTo", self.a)))
        result = analyze(graph, self.b, Action.STOP)
        self.assertEqual(set(result.affected), {self.a, self.c})
        self.assertFalse(result.safe_for_mutation)

    def test_inverse_normalized(self):
        graph = self.graph((Edge(self.b, "RequiredBy", self.a), Edge(self.a, "Requires", self.b)))
        result = analyze(graph, self.b, Action.STOP)
        self.assertEqual(result.affected, (self.a,))
        self.assertEqual(len(result.links), 1)

    def test_ordering_not_dependency(self):
        graph = self.graph((Edge(self.a, "After", self.b), Edge(self.b, "Before", self.a)))
        for action in Action:
            self.assertEqual(analyze(graph, self.a, action).affected, ())

    def test_start_and_stop_directions(self):
        graph = self.graph((Edge(self.a, "Requires", self.b),))
        self.assertEqual(analyze(graph, self.a, Action.START).affected, (self.b,))
        self.assertEqual(analyze(graph, self.a, Action.STOP).affected, ())

    def test_conflicts_both_directions(self):
        graph = self.graph((Edge(self.a, "Conflicts", self.b),))
        for target, other in ((self.a, self.b), (self.b, self.a)):
            result = analyze(graph, target, Action.START)
            self.assertIn(other, result.affected)
            self.assertIn("potential-conflict-stop", {x.effect for x in result.links})

    def test_activation_and_upholds(self):
        graph = self.graph((Edge(self.a, "TriggeredBy", self.b), Edge(self.c, "Upholds", self.a)))
        result = analyze(graph, self.a, Action.STOP)
        self.assertEqual(set(result.affected), {self.b, self.c})
        self.assertIn("potential-reactivation", {x.effect for x in result.links})

    def test_lifecycle_and_cycles(self):
        graph = self.graph((Edge(self.a, "PartOf", self.b), Edge(self.a, "PropagatesStopTo", self.b)))
        self.assertEqual(analyze(graph, self.b, Action.STOP).affected, (self.a,))

    def test_startup_is_not_runtime(self):
        graph = self.graph((Edge(self.a, "Requires", self.b),))
        result = analyze(graph, self.b, Action.DISABLE)
        self.assertIn("startup-effects-unresolved", result.issues)
        self.assertEqual({x.effect for x in result.links}, {"startup-context"})

    def test_alias_and_partial_observations(self):
        alias = Node(Scope.USER, "alias.service")
        graph = self.graph((Edge(self.a, "Requires", self.b),), ("partial",),
                           (self.a,), ((alias, self.b),))
        result = analyze(graph, alias, Action.STOP)
        self.assertEqual(result.target, self.b)
        self.assertIn("partial", result.issues)
        self.assertIn("impact-observations-incomplete", result.issues)

    def test_unknown_target(self):
        result = analyze(self.graph(), Node(Scope.USER, "unknown.service"), Action.START)
        self.assertIn("impact-target-unknown", result.issues)
        self.assertIn("external-consumers-unverified", result.issues)

    def test_cross_scope_edge_rejected(self):
        with self.assertRaises(ValueError):
            analyze(self.graph((Edge(self.a, "Requires", Node(Scope.SYSTEM, "a.service")),)),
                    self.a, Action.STOP)

    def test_restart_combines_directions(self):
        graph = self.graph((Edge(self.a, "Requires", self.b), Edge(self.c, "Requires", self.a)))
        self.assertEqual(set(analyze(graph, self.a, Action.RESTART).affected), {self.b, self.c})
