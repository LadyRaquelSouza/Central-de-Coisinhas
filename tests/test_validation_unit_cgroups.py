import unittest
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import RelationReport, UnitRelations
from central_de_coisinhas.relation_graph import Node
from central_de_coisinhas.cgroup_units import UnitCgroup, UnitCgroupBatch
from central_de_coisinhas.validation_relations import TARGETS
from central_de_coisinhas.validation_unit_cgroups import collect


class UnitCgroupValidationTests(unittest.TestCase):
    def setUp(self):
        self.inventory = Inventory(tuple(Unit(s, n) for s, n in TARGETS), ())

    def relations(self, inventory, selected):
        scope, name = selected[0]
        return RelationReport((UnitRelations(scope, name, name,
            (name,), "loaded", (), ()),), ())

    def test_fixed_targets_and_private_paths(self):
        def cgroups(graph, selected):
            self.assertEqual(len(selected), 1)
            self.assertIn(selected[0], graph.observed)
            return UnitCgroupBatch((UnitCgroup(selected[0], b"/private-path", 1, 2),), ())
        result = collect(discover=lambda: self.inventory,
                         relations=self.relations, cgroups=cgroups)
        self.assertTrue(all(all(c.values()) for c in result["checks"].values()))
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("private-path", repr(result))

    def test_unavailable_and_mismatched_observations(self):
        def cgroups(graph, selected):
            if selected[0].scope == TARGETS[0][0]:
                raise OSError("private error")
            return UnitCgroupBatch((UnitCgroup(Node(*TARGETS[0]), b"/private", 1, 2),), ())
        result = collect(discover=lambda: self.inventory,
                         relations=self.relations, cgroups=cgroups)
        self.assertTrue(all(c["identity_observed"] for c in result["checks"].values()))
        self.assertFalse(any(c["cgroup_observed"] for c in result["checks"].values()))
        self.assertNotIn("private", repr(result))

    def test_missing_identity_skips_query(self):
        def forbidden(*args):
            self.fail("unexpected cgroup query")
        result = collect(discover=lambda: self.inventory,
                         relations=lambda *args: RelationReport((), ()),
                         cgroups=forbidden)
        self.assertFalse(any(c["identity_observed"] for c in result["checks"].values()))
