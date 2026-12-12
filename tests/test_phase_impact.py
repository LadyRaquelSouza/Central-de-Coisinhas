import unittest
from central_de_coisinhas.core import Action, Runtime, Scope
from central_de_coisinhas.relation_graph import Graph, Node, Edge
from central_de_coisinhas.phase_impact import explore, Phase


class PhaseImpactTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c, self.d = (
            Node(Scope.USER, name + ".service") for name in "abcd")

    def graph(self, *edges, aliases=()):
        nodes = (self.a, self.b, self.c, self.d)
        return Graph(nodes, aliases, tuple(edges), nodes, ())

    def test_conflict_transitions_to_stop(self):
        g = self.graph(Edge(self.a, "Conflicts", self.b),
                       Edge(self.c, "Requires", self.b),
                       Edge(self.c, "PropagatesStopTo", self.d))
        result = explore(g, self.a, Action.START)
        self.assertEqual(set(result.phases), {
            Phase(self.a, "start"), Phase(self.b, "stop"),
            Phase(self.c, "stop"), Phase(self.d, "stop")})
        self.assertFalse(result.safe_for_mutation)

    def test_context_does_not_propagate(self):
        g = self.graph(Edge(self.a, "Requisite", self.b),
                       Edge(self.b, "Requires", self.c))
        self.assertEqual(set(explore(g, self.a, Action.START).phases),
                         {Phase(self.a, "start"), Phase(self.b, "context")})

    def test_reactivation_cycle(self):
        g = self.graph(Edge(self.b, "Upholds", self.a),
                       Edge(self.a, "Conflicts", self.c),
                       Edge(self.a, "Requires", self.c))
        phases = set(explore(g, self.a, Action.STOP).phases)
        self.assertIn(Phase(self.a, "start"), phases)
        self.assertIn(Phase(self.b, "context"), phases)
        self.assertIn(Phase(self.c, "stop"), phases)

    def test_inverse_conflict(self):
        g = self.graph(Edge(self.b, "ConflictedBy", self.a))
        self.assertIn(Phase(self.b, "stop"), explore(g, self.a, Action.START).phases)

    def test_restart_and_ordering(self):
        g = self.graph(Edge(self.a, "After", self.b))
        self.assertEqual(set(explore(g, self.a, Action.RESTART).phases),
                         {Phase(self.a, "start"), Phase(self.a, "stop")})

    def test_startup_context_only(self):
        g = self.graph(Edge(self.a, "Requires", self.b),
                       Edge(self.b, "Requires", self.c))
        self.assertEqual(set(explore(g, self.a, Action.ENABLE).phases),
                         {Phase(self.a, "startup"), Phase(self.b, "context")})

    def test_state_does_not_suppress_risk(self):
        g = self.graph(Edge(self.a, "Conflicts", self.b))
        result = explore(g, self.a, Action.START,
                         ((self.a, Runtime.ACTIVE), (self.b, Runtime.INACTIVE)))
        self.assertIn(Phase(self.b, "stop"), result.phases)
        self.assertIn((self.b, Runtime.INACTIVE), result.states)
        self.assertIn("phase-state-freshness-unverified", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_missing_and_unstable_states(self):
        g = self.graph(Edge(self.a, "Requires", self.b))
        result = explore(g, self.a, Action.START,
                         ((self.a, Runtime.TRANSITIONING),))
        self.assertIn((self.b, Runtime.UNKNOWN), result.states)
        self.assertIn("phase-states-incomplete-or-unstable", result.issues)

    def test_alias_state_collision(self):
        alias = Node(Scope.USER, "alias.service")
        g = self.graph(aliases=((alias, self.a),))
        self.assertIn((self.a, Runtime.ACTIVE),
                      explore(g, alias, Action.STOP, ((alias, Runtime.ACTIVE),)).states)
        with self.assertRaises(ValueError):
            explore(g, self.a, Action.STOP,
                    ((alias, Runtime.ACTIVE), (self.a, Runtime.INACTIVE)))

    def test_unknown_state_identity(self):
        with self.assertRaises(ValueError):
            explore(self.graph(), self.a, Action.START,
                    ((Node(Scope.SYSTEM, "a.service"), Runtime.ACTIVE),))

    def test_activation_context_terminal(self):
        g = self.graph(Edge(self.a, "TriggeredBy", self.b),
                       Edge(self.b, "Requires", self.c))
        self.assertEqual(set(explore(g, self.a, Action.STOP).phases),
                         {Phase(self.a, "stop"), Phase(self.b, "context")})
