import subprocess
import unittest
from central_de_coisinhas.core import Scope, Runtime
from central_de_coisinhas.relation_graph import Node, Graph
from central_de_coisinhas.state_collector import collect, arguments, parse, MAX_SELECTION
from central_de_coisinhas.state_evidence import review
from central_de_coisinhas.systemd import CommandResult


class StateCollectorTests(unittest.TestCase):
    def setUp(self):
        self.a = Node(Scope.USER, "a.service")
        self.alias = Node(Scope.USER, "alias.service")
        self.b = Node(Scope.SYSTEM, "b.service")
        self.graph = Graph((self.a, self.b),
                           ((self.a, self.a), (self.alias, self.a)),
                           (), (self.a, self.b), ())
        self.raw = "Id=a.service\nNames=a.service alias.service\nLoadState=loaded\nActiveState=active\n"

    def run_collect(self, raw=None, selected=None, code=0):
        ticks = iter(range(100, 200))
        return collect(self.graph, selected or (self.a,),
                       runner=lambda argv: CommandResult(code, self.raw if raw is None else raw),
                       clock=lambda: next(ticks))

    def test_exact_read_only_command(self):
        self.assertEqual(arguments(self.a), (
            "systemctl", "--user", "--no-pager", "show", "--all",
            "--property=Id", "--property=Names", "--property=LoadState",
            "--property=ActiveState", "--", "a.service"))
        self.assertEqual(arguments(self.b)[1], "--system")

    def test_collect_alias_and_time(self):
        batch = self.run_collect(selected=(self.alias,))
        item = batch.observations[0]
        self.assertEqual((item.requested, item.canonical), (self.alias, self.a))
        self.assertEqual((item.started_ns, item.finished_ns), (100, 101))
        self.assertEqual(item.runtime, Runtime.ACTIVE)
        self.assertEqual(dict(review(self.graph, batch.observations, 102).states)[self.a],
                         Runtime.ACTIVE)
        self.assertIn("state-collector-selection-partial", batch.issues)
        self.assertFalse(batch.safe_for_mutation)

    def test_alias_drift(self):
        batch = self.run_collect(raw=self.raw.replace(" alias.service", ""))
        self.assertEqual(batch.observations[0].runtime, Runtime.UNKNOWN)
        self.assertIn("state-collector-identity-drift", batch.issues)

    def test_canonical_drift(self):
        batch = self.run_collect(raw=self.raw.replace("Id=a.service", "Id=alias.service"))
        self.assertEqual(batch.observations[0].runtime, Runtime.UNKNOWN)
        self.assertIn("state-collector-identity-drift", batch.issues)

    def test_unavailable(self):
        batch = self.run_collect(code=1)
        self.assertEqual(batch.observations, ())
        self.assertIn("state-collector-query-unavailable", batch.issues)

    def test_timeout(self):
        def runner(argv):
            raise subprocess.TimeoutExpired(argv, 10)
        batch = collect(self.graph, (self.a,), runner=runner, clock=lambda: 100)
        self.assertEqual(batch.observations, ())
        self.assertIn("state-collector-query-unavailable", batch.issues)

    def test_malformed_properties(self):
        for raw in (self.raw + "Id=a.service\n",
                    self.raw.replace("LoadState=loaded", "LoadState=not-found"),
                    self.raw.replace("ActiveState=active\n", ""),
                    self.raw.replace(" alias.service", " other.socket")):
            with self.subTest(raw=raw):
                self.assertEqual(self.run_collect(raw=raw).observations, ())

    def test_runtime_mapping(self):
        for value, expected in (("inactive", Runtime.INACTIVE),
                                ("failed", Runtime.FAILED),
                                ("activating", Runtime.TRANSITIONING),
                                ("future-state", Runtime.UNKNOWN)):
            self.assertEqual(parse(self.a, self.raw.replace("ActiveState=active",
                             "ActiveState=" + value))[2], expected)

    def test_invalid_selection_before_query(self):
        def runner(argv):
            self.fail("Unexpected query")
        for selected in ((), (self.a, self.alias), (self.a, self.a),
                         (Node(Scope.USER, "outside.service"),),
                         tuple(Node(Scope.USER, str(i)+".service")
                               for i in range(MAX_SELECTION+1))):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                collect(self.graph, selected, runner=runner)

    def test_template_rejected(self):
        with self.assertRaises(ValueError):
            arguments(Node(Scope.USER, "example@.service"))

    def test_clock_reversal(self):
        ticks = iter((101, 100))
        batch = collect(self.graph, (self.a,),
                        runner=lambda argv: CommandResult(0, self.raw),
                        clock=lambda: next(ticks))
        self.assertEqual(batch.observations, ())
        self.assertIn("state-collector-query-unavailable", batch.issues)
