import unittest
from central_de_coisinhas.core import Action, Runtime, Scope
from central_de_coisinhas.relation_graph import Graph, Node, Edge
from central_de_coisinhas.observed_impact import inspect
from central_de_coisinhas.state_evidence import MAX_AGE_NS
from central_de_coisinhas.systemd import CommandResult


class ObservedImpactTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = (
            Node(Scope.USER, n + ".service") for n in "abc")
        self.alias = Node(Scope.USER, "alias.service")
        self.graph = Graph((self.a, self.b, self.c),
                           ((self.a, self.a), (self.alias, self.a)),
                           (Edge(self.b, "Requires", self.a),),
                           (self.a, self.b, self.c), ("partial-graph",))
        self.calls = []

    def runner(self, argv):
        self.calls.append(argv)
        name = argv[-1]
        canonical = self.a.name if name == self.alias.name else name
        names = canonical + (" alias.service" if canonical == self.a.name else "")
        return CommandResult(0, "Id=" + canonical + "\nNames=" + names
                             + "\nLoadState=loaded\nActiveState=active\n")

    def run_inspect(self, selected, runner=None, ticks=None, target=None):
        clock = iter(range(100, 200) if ticks is None else ticks)
        return inspect(self.graph, target or self.a, Action.STOP, selected,
                       runner=runner or self.runner, clock=lambda: next(clock))

    def test_alias_and_relevant_states(self):
        result = self.run_inspect((self.alias, self.b))
        self.assertEqual(result.impact.target, self.a)
        self.assertEqual(result.impact.affected, (self.b,))
        self.assertEqual(len(self.calls), 2)
        self.assertTrue(all(x.runtime is Runtime.ACTIVE for x in result.impact.units))
        self.assertNotIn("observed-impact-selection-incomplete", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_partial_selection_preserves_affected(self):
        result = self.run_inspect((self.a,))
        states = {x.node: x.runtime for x in result.impact.units}
        self.assertEqual(states[self.b], Runtime.UNKNOWN)
        self.assertIn(self.b, result.impact.affected)
        self.assertIn("observed-impact-selection-incomplete", result.issues)

    def test_empty_selection_no_queries(self):
        result = self.run_inspect(())
        self.assertEqual(self.calls, [])
        self.assertIn("state-collection-not-requested", result.issues)
        self.assertTrue(all(x.runtime is Runtime.UNKNOWN for x in result.impact.units))

    def test_invalid_selection_before_any_query(self):
        for selected in ((self.a, self.c), (self.a, self.alias),
                         (self.a, Node(Scope.SYSTEM, self.a.name))):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                self.run_inspect(selected)
        self.assertEqual(self.calls, [])

    def test_failure_preserved(self):
        result = self.run_inspect((self.a,), runner=lambda argv: CommandResult(1, ""))
        self.assertIn("state-collector-query-unavailable", result.issues)
        self.assertEqual(result.impact.units[0].runtime, Runtime.UNKNOWN)

    def test_stale_at_review(self):
        result = self.run_inspect((self.a,), ticks=(100, 101, 101+MAX_AGE_NS))
        self.assertIn("state-stale-observation", result.issues)
        self.assertEqual(result.impact.units[0].runtime, Runtime.UNKNOWN)

    def test_clock_reversal_at_review(self):
        result = self.run_inspect((self.a,), ticks=(100, 101, 100))
        self.assertIn("observed-impact-clock-reversal", result.issues)
        self.assertIn("state-future-observation", result.issues)
        self.assertEqual(result.impact.units[0].runtime, Runtime.UNKNOWN)

    def test_diagnostics_union(self):
        result = self.run_inspect((self.a, self.b))
        for component in (result.batch, result.review, result.impact):
            self.assertTrue(set(component.issues) <= set(result.issues))
        self.assertEqual(result.issues.count("partial-graph"), 1)
        self.assertIn("observed-impact-graph-freshness-unverified", result.issues)
        self.assertIn("external-consumers-unverified", result.issues)

    def test_unknown_target_no_queries(self):
        unknown = Node(Scope.USER, "unknown.service")
        result = self.run_inspect((), target=unknown)
        self.assertEqual(result.impact.target, unknown)
        self.assertIn("impact-target-unknown", result.issues)
        self.assertEqual(self.calls, [])
