import unittest
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import RelationReport, UnitRelations
from central_de_coisinhas.consumer_evidence import Consumer
from central_de_coisinhas.cgroup_context import Membership, MembershipBatch
from central_de_coisinhas.cgroup_units import UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.validation_correlation import collect, TARGET


class CorrelationValidationTests(unittest.TestCase):
    def run_probe(self, path=b"/private", now=5, pid=1):
        inventory = Inventory((Unit(TARGET.scope, TARGET.name),), ())
        def relations(inv, selected):
            self.assertEqual(selected, ((TARGET.scope, TARGET.name),))
            return RelationReport((UnitRelations(TARGET.scope, TARGET.name,
                TARGET.name, (TARGET.name,), "loaded", (), ()),), ())
        def membership(selected):
            self.assertEqual(selected, (1,))
            return MembershipBatch((Membership(Consumer(pid, 123), path, 1, 2),), (), ())
        def units(graph, selected):
            self.assertEqual(selected, (TARGET,))
            return UnitCgroupBatch((UnitCgroup(TARGET, b"/private", 1, 2),), ())
        return collect(discover=lambda: inventory, relations=relations,
                       membership=membership, units=units, clock=lambda: now)

    def test_exact_match(self):
        result = self.run_probe()
        self.assertTrue(all(result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("/private", repr(result))

    def test_nonexact_and_stale_and_wrong_pid(self):
        for kwargs in ({"path": b"/private/child"}, {"path": b"/other"},
                       {"now": 10**15}, {"pid": 2}):
            with self.subTest(kwargs=kwargs):
                self.assertFalse(self.run_probe(**kwargs)["checks"]["exact_match"])

    def test_missing_target(self):
        def forbidden(*args):
            self.fail("unexpected query")
        result = collect(discover=lambda: Inventory((), ()), relations=forbidden,
                         membership=forbidden, units=forbidden)
        self.assertFalse(any(result["checks"].values()))
