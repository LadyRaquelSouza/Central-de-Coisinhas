import unittest
from central_de_coisinhas.core import Action, Runtime, Scope
from central_de_coisinhas.relation_graph import Graph, Node, Edge
from central_de_coisinhas.combined_impact import combine


class CombinedImpactTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c, self.d = (
            Node(Scope.USER, n + ".service") for n in "abcd")

    def graph(self, *edges, aliases=(), issues=()):
        nodes = (self.a, self.b, self.c, self.d)
        return Graph(nodes, aliases, tuple(edges), nodes, issues)

    def test_phase_only_conflict_dependent(self):
        g = self.graph(Edge(self.a, "Conflicts", self.b),
                       Edge(self.c, "Requires", self.b))
        result = combine(g, self.a, Action.START)
        item = next(x for x in result.units if x.node == self.c)
        self.assertFalse(item.broad)
        self.assertEqual(item.phases, ("stop",))
        self.assertIn(self.c, result.affected)
        self.assertIn("impact-view-coverage-differs", result.issues)

    def test_broad_only_context_chain(self):
        g = self.graph(Edge(self.a, "Requisite", self.b),
                       Edge(self.b, "Requires", self.c))
        result = combine(g, self.a, Action.START,
                         ((self.c, Runtime.ACTIVE),))
        item = next(x for x in result.units if x.node == self.c)
        self.assertTrue(item.broad)
        self.assertEqual(item.phases, ())
        self.assertEqual(item.runtime, Runtime.ACTIVE)

    def test_union_for_all_actions(self):
        g = self.graph(Edge(self.a, "Conflicts", self.b),
                       Edge(self.c, "Requires", self.b),
                       Edge(self.d, "PartOf", self.c))
        for action in Action:
            with self.subTest(action=action):
                result = combine(g, self.a, action)
                expected = set(result.broad.affected) | {
                    p.node for p in result.phased.phases}
                expected.discard(result.target)
                self.assertEqual(set(result.affected), expected)
                self.assertFalse(result.safe_for_mutation)
                self.assertTrue(set(result.broad.issues) <= set(result.issues))
                self.assertTrue(set(result.phased.issues) <= set(result.issues))

    def test_alias_target_and_state(self):
        alias = Node(Scope.USER, "alias.service")
        g = self.graph(aliases=((alias, self.a),))
        result = combine(g, alias, Action.STOP, ((alias, Runtime.ACTIVE),))
        self.assertEqual(result.target, self.a)
        self.assertEqual(result.units[0].runtime, Runtime.ACTIVE)
        self.assertEqual(result.affected, ())

    def test_unknown_target_retained(self):
        unknown = Node(Scope.USER, "unknown.service")
        result = combine(self.graph(), unknown, Action.START)
        self.assertEqual(result.units[0].node, unknown)
        self.assertEqual(result.units[0].runtime, Runtime.UNKNOWN)
        self.assertIn("impact-target-unknown", result.issues)

    def test_missing_broad_only_state(self):
        g = self.graph(Edge(self.a, "Requisite", self.b),
                       Edge(self.b, "Requires", self.c))
        result = combine(g, self.a, Action.START,
                         ((self.a, Runtime.ACTIVE), (self.b, Runtime.ACTIVE)))
        self.assertNotIn("phase-states-incomplete-or-unstable", result.issues)
        self.assertIn("combined-states-incomplete-or-unstable", result.issues)

    def test_input_issues_preserved(self):
        result = combine(self.graph(issues=("partial",)), self.a, Action.STOP)
        self.assertEqual(result.issues.count("partial"), 1)
        self.assertIn("external-consumers-unverified", result.issues)
        self.assertIn("combined-impact-not-transaction-proof", result.issues)

    def test_invalid_state_rejected(self):
        with self.assertRaises(ValueError):
            combine(self.graph(), self.a, Action.START,
                    ((self.a, Runtime.ACTIVE), (self.a, Runtime.INACTIVE)))

    def test_ordering_not_impact(self):
        result = combine(self.graph(Edge(self.a, "After", self.b)),
                         self.a, Action.RESTART)
        self.assertEqual(result.affected, ())
        self.assertNotIn("impact-view-coverage-differs", result.issues)
