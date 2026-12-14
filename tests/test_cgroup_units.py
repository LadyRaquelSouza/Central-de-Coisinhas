import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.relation_graph import Node, Graph
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.cgroup_units import collect, correlate, UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.state_evidence import MAX_AGE_NS
from central_de_coisinhas.systemd import CommandResult


class CgroupUnitsTests(unittest.TestCase):
    def setUp(self):
        self.a = Node(Scope.SYSTEM, "a.service")
        self.b = Node(Scope.USER, "b.service")
        self.alias = Node(Scope.SYSTEM, "alias.service")
        self.graph = Graph((self.a, self.b), ((self.alias, self.a),),
                           (), (self.a, self.b), ())
        self.raw = ("Id=a.service\nNames=a.service alias.service\nLoadState=loaded\n"
                    "ActiveState=active\nControlGroup=/system.slice/a.service\n")
        self.now = MAX_AGE_NS * 2
        self.path = b"/system.slice/a.service"
        self.identity = Consumer(42, 100)

    def collect_one(self, raw=None, code=0):
        calls = []
        def runner(argv):
            calls.append(argv)
            return CommandResult(code, self.raw if raw is None else raw)
        result = collect(self.graph, (self.alias,), runner=runner, clock=lambda: self.now)
        return result, calls

    def correlate_one(self, path, units, started=None, finished=None):
        item = Membership(self.identity, path,
                          self.now if started is None else started,
                          self.now if finished is None else finished)
        return correlate(MembershipBatch((item,), (), ("process-gap",)),
                         UnitCgroupBatch(tuple(units), ("unit-gap",)), self.now)

    def unit(self, node=None, path=None, started=None, finished=None):
        return UnitCgroup(node or self.a, self.path if path is None else path,
                          self.now if started is None else started,
                          self.now if finished is None else finished)

    def test_read_only_collection(self):
        result, calls = self.collect_one()
        self.assertEqual(result.observations, (self.unit(),))
        self.assertEqual(calls[0], (
            "systemctl", "--system", "--no-pager", "show", "--all",
            "--property=Id", "--property=Names", "--property=LoadState",
            "--property=ActiveState", "--property=ControlGroup", "--", self.alias.name))
        self.assertFalse(result.safe_for_mutation)

    def test_identity_drift(self):
        result, _ = self.collect_one(self.raw.replace("Id=a.service", "Id=alias.service"))
        self.assertEqual(result.observations, ())
        self.assertIn("unit-cgroup-identity-drift", result.issues)

    def test_bad_property(self):
        for raw in (self.raw.replace("ControlGroup=/system.slice/a.service", "ControlGroup="),
                    self.raw.replace(self.path.decode(), "/"),
                    self.raw + "ControlGroup=/a\n",
                    self.raw.replace(self.path.decode(), "/a/../b")):
            with self.subTest(raw=raw):
                result, _ = self.collect_one(raw)
                self.assertEqual(result.observations, ())
                self.assertIn("unit-cgroup-query-unavailable", result.issues)

    def test_failed_query(self):
        result, _ = self.collect_one(code=1)
        self.assertEqual(result.observations, ())

    def test_duplicate_selection(self):
        with self.assertRaises(ValueError):
            collect(self.graph, (self.a, self.alias),
                    runner=lambda argv: self.fail("Unexpected query"))

    def test_exact_and_descendant(self):
        exact = self.correlate_one(self.path, (self.unit(),))
        child = self.correlate_one(self.path+b"/worker", (self.unit(),))
        self.assertTrue(exact.matches[0].exact)
        self.assertFalse(child.matches[0].exact)
        self.assertEqual(child.matches[0].node, self.a)
        self.assertFalse(child.safe_for_mutation)

    def test_original_intervals(self):
        result = self.correlate_one(self.path, (self.unit(started=self.now-4,
                                    finished=self.now-3),),
                                    started=self.now-2, finished=self.now-1)
        match, = result.matches
        self.assertEqual(match.membership_interval, (self.now-2, self.now-1))
        self.assertEqual(match.unit_interval, (self.now-4, self.now-3))

    def test_prefix_collision(self):
        result = self.correlate_one(self.path+b"-other", (self.unit(),))
        self.assertEqual(result.matches, ())
        self.assertIn("cgroup-correlation-no-match", result.issues)

    def test_multiple_candidates(self):
        result = self.correlate_one(self.path+b"/worker",
                                    (self.unit(), self.unit(self.b, b"/system.slice")))
        self.assertEqual({m.node for m in result.matches}, {self.a, self.b})
        self.assertIn("cgroup-correlation-multiple-candidates", result.issues)

    def test_stale_and_future(self):
        stale = self.correlate_one(self.path, (self.unit(started=self.now-MAX_AGE_NS-1),))
        future = self.correlate_one(self.path, (self.unit(),), finished=self.now+1)
        for result in (stale, future):
            self.assertEqual(result.matches, ())
            self.assertIn("cgroup-correlation-time-unverified", result.issues)

    def test_root_and_missing(self):
        result = self.correlate_one(b"/", (self.unit(),))
        self.assertEqual(result.matches, ())
        self.assertIn("cgroup-correlation-coverage-incomplete", result.issues)

    def test_diagnostics_preserved(self):
        result = self.correlate_one(self.path, (self.unit(),))
        for issue in ("process-gap", "unit-gap", "cgroup-correlation-domain-unverified",
                      "cgroup-correlation-not-consumption-proof"):
            self.assertIn(issue, result.issues)

    def test_duplicate_unit_observation(self):
        with self.assertRaises(ValueError):
            self.correlate_one(self.path, (self.unit(), self.unit()))
