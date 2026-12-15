import unittest
from uuid import UUID
from central_de_coisinhas.boot_clock import BootSample
from central_de_coisinhas.local_inspection import inspect, BUDGET_NS
from central_de_coisinhas.core import Scope, Action
from central_de_coisinhas.relation_graph import Node, Graph
from central_de_coisinhas.source_coverage import Selection, Source
from central_de_coisinhas.consumer_evidence import Coverage
from central_de_coisinhas.tcp_correlation import Correlation as TCP
from central_de_coisinhas.unix_diag_correlation import Correlation as UNIX
from central_de_coisinhas.dbus_processes import Collection
from central_de_coisinhas.dbus_context import Scope as BusScope
from central_de_coisinhas.cgroup_context import MembershipBatch
from central_de_coisinhas.cgroup_units import UnitCgroupBatch

A = Node(Scope.SYSTEM, "a.service")
B = Node(Scope.SYSTEM, "b.service")
G = Graph((A,), (), (), (A,), ())
S = Selection((42,), (A,), BusScope.SYSTEM, ("org.example.A",))


class LocalInspectionTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.time = 1

    def reader(self, name, value):
        def run(*args, clock):
            self.calls.append((name, args))
            clock()
            return value
        return run

    def run_inspection(self, selection=S, **kwargs):
        options = dict(clock=lambda: self.time,
                       boot_reader=lambda: BootSample(UUID(int=1), 1),
                       tcp_reader=self.reader("tcp", TCP((), (), ())),
                       unix_reader=self.reader("unix", UNIX((), (), ())),
                       bus_reader=self.reader("bus", Collection(BusScope.SYSTEM, "a"*32, (), (), ())),
                       membership_reader=self.reader("membership", MembershipBatch((), (), ())),
                       unit_reader=self.reader("units", UnitCgroupBatch((), ())))
        options.update(kwargs)
        return inspect(G, A, Action.STOP, selection, **options)

    def test_explicit_queries(self):
        result = self.run_inspection()
        self.assertEqual(self.calls, [("tcp", ((42,),)), ("unix", ((42,),)),
                         ("bus", (BusScope.SYSTEM, ("org.example.A",))),
                         ("membership", ((42,),)), ("units", (G, (A,)))])
        self.assertFalse(result.safe_for_mutation)
        self.assertEqual(result.context.reviewed_ns, result.finished_ns)
        self.assertEqual(result.impact.communication.context_reviewed_ns, result.finished_ns)

    def test_empty_selection(self):
        result = self.run_inspection(Selection())
        self.assertEqual(self.calls, [])
        self.assertIsNone(result.context.tcp)
        self.assertIsNotNone(result.context.declared)

    def test_invalid_selection_before_io(self):
        with self.assertRaises(ValueError):
            self.run_inspection(Selection(pids=(42,), units=(B,)))
        self.assertEqual(self.calls, [])

    def test_invalid_template_before_io(self):
        node = Node(Scope.SYSTEM, "a@.service")
        graph = Graph((node,), (), (), (node,), ())
        with self.assertRaises(ValueError):
            inspect(graph, node, Action.STOP, Selection(units=(node,)),
                    unit_reader=lambda *a, **k: self.fail("Unexpected query"))

    def test_partial_failure(self):
        def failed(*args, **kwargs):
            raise PermissionError()
        result = self.run_inspection(tcp_reader=failed)
        self.assertIsNone(result.context.tcp)
        self.assertIsNotNone(result.context.unix)
        self.assertIn("inspection-tcp-unavailable", result.issues)
        coverage = {e.source: e.status for e in result.context.coverage.entries}
        self.assertEqual(coverage[Source.TCP], Coverage.UNAVAILABLE)

    def test_budget(self):
        def slow(*args, **kwargs):
            self.time += BUDGET_NS
            return TCP((), (), ())
        result = self.run_inspection(tcp_reader=slow)
        self.assertIsNone(result.context.tcp)
        self.assertIsNone(result.context.unix)
        self.assertIn("inspection-tcp-budget-exhausted", result.issues)
        self.assertIn("inspection-unix-budget-skipped", result.issues)
        self.assertEqual(self.calls, [])

    def test_clock_regression(self):
        times = iter((5, 4))
        with self.assertRaises(ValueError):
            self.run_inspection(clock=lambda: next(times))

    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            self.run_inspection(tcp_reader=lambda *a, **k: object())

    def test_no_auto_expansion(self):
        result = self.run_inspection(Selection(bus_scope=BusScope.SYSTEM,
                                              bus_names=("org.example.A",)))
        self.assertEqual([name for name, _ in self.calls], ["bus"])
        self.assertIsNone(result.context.dbus)

    def test_single_reference(self):
        def clock():
            self.time += 1
            return self.time
        result = self.run_inspection(clock=clock)
        self.assertGreater(result.finished_ns, result.started_ns)
        self.assertEqual(result.context.reviewed_ns, result.finished_ns)
        self.assertIn("inspection-sequential-not-atomic", result.issues)

    def test_swallowed_budget_is_sticky(self):
        def reader(*args, clock):
            self.time += BUDGET_NS
            try:
                clock()
            except Exception:
                pass
            return TCP((), (), ())
        result = self.run_inspection(tcp_reader=reader)
        self.assertIsNone(result.context.tcp)
        self.assertIn("inspection-tcp-budget-exhausted", result.issues)
        self.assertIn("inspection-unix-budget-skipped", result.issues)
        self.assertEqual(self.calls, [])

    def test_translated_budget_failure_stops_sources(self):
        def reader(*args, clock):
            self.time += BUDGET_NS
            try:
                clock()
            except Exception:
                raise OSError("collector failure")
        result = self.run_inspection(tcp_reader=reader)
        self.assertIn("inspection-tcp-budget-exhausted", result.issues)
        self.assertEqual(self.calls, [])

    def test_slow_io_failure_stops_sources(self):
        def reader(*args, clock):
            self.time += BUDGET_NS
            raise OSError("slow failure")
        result = self.run_inspection(tcp_reader=reader)
        self.assertIn("inspection-tcp-budget-exhausted", result.issues)
        self.assertEqual(self.calls, [])

    def test_swallowed_clock_regression_remains_invalid(self):
        def reader(*args, clock):
            self.time = 0
            try:
                clock()
            except ValueError:
                pass
            self.time = 2
            return TCP((), (), ())
        with self.assertRaises(ValueError):
            self.run_inspection(tcp_reader=reader)
        self.assertEqual(self.calls, [])

    def test_deadline_at_final_tick_discards_collected_sources(self):
        # PID selection also enables membership collection. Explicitly supply
        # all three readers and expire only on the final clock sample.
        samples = []
        def clock():
            samples.append(None)
            return 1 if len(samples) <= 7 else 1 + BUDGET_NS
        result = self.run_inspection(Selection(pids=(42,)), clock=clock,
            tcp_reader=lambda *args, clock: TCP((), (), ()),
            unix_reader=lambda *args, clock: UNIX((), (), ()),
            membership_reader=lambda *args, clock: MembershipBatch((), (), ()))
        self.assertEqual(len(samples), 8)
        self.assertIsNone(result.context.tcp)
        self.assertIsNone(result.context.unix)
        self.assertIn("inspection-budget-exhausted", result.issues)

    def test_suspend_expiry_discards_dynamic_sources(self):
        samples = iter((BootSample(UUID(int=1), 1),
                        BootSample(UUID(int=1), 1+BUDGET_NS)))
        result = self.run_inspection(boot_reader=lambda: next(samples))
        self.assertIsNone(result.context.tcp)
        self.assertIsNone(result.context.unix)
        self.assertIn("inspection-boot-clock-expired", result.issues)

    def test_boot_change_discards_dynamic_sources(self):
        samples = iter((BootSample(UUID(int=1), 1), BootSample(UUID(int=2), 2)))
        result = self.run_inspection(boot_reader=lambda: next(samples))
        self.assertIsNone(result.context.tcp)
        self.assertIn("inspection-boot-identity-changed", result.issues)

    def test_missing_boot_sample_discards_dynamic_sources(self):
        result = self.run_inspection(boot_reader=lambda: None)
        self.assertIsNone(result.context.tcp)
        self.assertIn("inspection-boot-clock-unavailable", result.issues)
