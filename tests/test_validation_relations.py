import unittest
from central_de_coisinhas.core import Scope
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import Relation, RelationReport, UnitRelations
from central_de_coisinhas.validation_relations import collect, TARGETS


class RelationValidationTests(unittest.TestCase):
    def test_aggregate_and_missing_target(self):
        scope, name = TARGETS[0]
        inventory = Inventory((Unit(scope, name),), ())
        def relations(inv, selected):
            self.assertEqual(selected, ((scope, name),))
            return RelationReport((UnitRelations(scope, name, name,
                (name, "private-alias.service"), "loaded",
                (Relation(scope, name, "Wants", "private-target.service"),),
                ("After",)),), ())
        result = collect(discover=lambda: inventory, relations=relations)
        user = result["checks"]["user"]
        self.assertTrue(user["observed"])
        self.assertEqual(user["aliases"], 2)
        self.assertEqual(user["targets_outside_inventory"], 1)
        self.assertEqual(user["missing_properties"], 1)
        self.assertFalse(result["checks"]["system"]["listed"])
        self.assertFalse(result["safe_for_mutation"])
        self.assertNotIn("private-", repr(result))

    def test_mismatch_and_independent_failure(self):
        inventory = Inventory(tuple(Unit(s, n) for s, n in TARGETS), ())
        def relations(inv, selected):
            scope, name = selected[0]
            if scope is Scope.USER:
                raise OSError("private error")
            return RelationReport((UnitRelations(scope, name, "other.service",
                (name, "other.service"), "loaded", (), ()),), ())
        result = collect(discover=lambda: inventory, relations=relations)
        self.assertTrue(all(not c["observed"] for c in result["checks"].values()))
        self.assertNotIn("private error", repr(result))
