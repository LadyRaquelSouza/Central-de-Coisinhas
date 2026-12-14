import unittest
from central_de_coisinhas.source_coverage import Selection, Source, review
from central_de_coisinhas.consumer_evidence import Coverage
from central_de_coisinhas.communication_context import review as consolidate
from central_de_coisinhas.tcp_correlation import Correlation as TCP
from central_de_coisinhas.unix_diag_correlation import Correlation as UNIX
from central_de_coisinhas.dbus_processes import Collection
from central_de_coisinhas.dbus_context import Scope
from central_de_coisinhas.cgroup_context import MembershipBatch


def entries(selection=None, **kwargs):
    return {e.source: e for e in review(selection, **kwargs).entries}


class CoverageTests(unittest.TestCase):
    def test_no_selection(self):
        result = entries()
        self.assertIsNone(result[Source.TCP].selected)
        self.assertEqual(result[Source.APPLICATION].status, Coverage.NOT_INSPECTED)

    def test_empty_selection(self):
        result = entries(Selection())
        self.assertEqual(result[Source.TCP].status, Coverage.NOT_INSPECTED)

    def test_missing_requested(self):
        result = entries(Selection(pids=(42,)))
        self.assertEqual(result[Source.TCP].status, Coverage.UNAVAILABLE)
        self.assertEqual(result[Source.TCP].selected, 2)

    def test_empty_result(self):
        result = entries(Selection(pids=(42,)), tcp=TCP((), (), ()))
        self.assertEqual(result[Source.TCP].status, Coverage.PARTIAL)
        self.assertIn("coverage-no-positive-records-not-absence", result[Source.TCP].issues)

    def test_all_failed(self):
        result = entries(Selection(pids=(42,)), tcp=TCP((), ((42, 4), (42, 6)), ()),
                         unix=UNIX((), (42,), ()), processes=MembershipBatch((), (42,), ()))
        for source in (Source.TCP, Source.UNIX, Source.MEMBERSHIP):
            self.assertEqual(result[source].status, Coverage.UNAVAILABLE)

    def test_partial_failure(self):
        result = entries(Selection(pids=(42,)), tcp=TCP((), ((42, 4),), ("gap",)))
        self.assertEqual(result[Source.TCP].status, Coverage.PARTIAL)
        self.assertEqual(result[Source.TCP].explicit_failures, 1)
        self.assertIn("gap", result[Source.TCP].issues)

    def test_outside_selection(self):
        with self.assertRaises(ValueError):
            entries(Selection(pids=(42,)), unix=UNIX((), (43,), ()))

    def test_bus_unavailable(self):
        selection = Selection(bus_scope=Scope.SYSTEM, bus_names=("org.example.A",))
        bus = Collection(Scope.SYSTEM, None, (), ("org.example.A",), ())
        self.assertEqual(entries(selection, bus=bus)[Source.DBUS].status, Coverage.UNAVAILABLE)

    def test_wrong_bus_scope(self):
        selection = Selection(bus_scope=Scope.SYSTEM, bus_names=("org.example.A",))
        with self.assertRaises(ValueError):
            entries(selection, bus=Collection(Scope.SESSION, None, (), (), ()))

    def test_invalid_selection(self):
        for kwargs in ({"pids": (1, 1)}, {"pids": (True,)}, {"bus_names": ("org.example.A",)},
                       {"bus_scope": Scope.SYSTEM}, {"pids": tuple(range(1, 34))}):
            with self.assertRaises(ValueError):
                Selection(**kwargs)

    def test_context_attachment(self):
        result = consolidate(1, selection=Selection(pids=(42,)), unix=UNIX((), (), ()))
        self.assertIsNotNone(result.coverage)
        self.assertFalse(result.coverage.safe_for_mutation)
        self.assertFalse(result.safe_for_mutation)

    def test_invalid_source(self):
        with self.assertRaises(ValueError):
            review(None, tcp=object())
