import unittest
from dataclasses import replace
from central_de_coisinhas.core import Scope
from central_de_coisinhas.inventory import Inventory, Unit
from central_de_coisinhas.relations import Relation, UnitRelations, RelationReport
from central_de_coisinhas.relation_graph import Node, Edge, consolidate


def obs(name, aliases=None, edges=(), scope=Scope.USER, requested=None, missing=()):
    return UnitRelations(scope, requested or name, name, aliases or (name,), "loaded",
                         tuple(Relation(scope, name, kind, target) for kind, target in edges), missing)


class GraphTests(unittest.TestCase):
    def graph(self, observations, names=("a.service", "b.service", "alias.service"), issues=()):
        inv = Inventory(tuple(Unit(Scope.USER, name) for name in names), ())
        return consolidate(inv, RelationReport(tuple(observations), issues))

    def test_alias_resolution_preserves_relation_type(self):
        graph = self.graph((obs("a.service", edges=(("Requires", "alias.service"),
                           ("After", "alias.service"))), obs("b.service", ("b.service", "alias.service"))))
        a, b = Node(Scope.USER, "a.service"), Node(Scope.USER, "b.service")
        self.assertEqual(set(graph.edges), {Edge(a, "Requires", b), Edge(a, "After", b)})
        self.assertNotIn(Node(Scope.USER, "alias.service"), graph.nodes)
        self.assertFalse(graph.safe_for_mutation)

    def test_reverse_relation_not_inferred(self):
        graph = self.graph((obs("a.service", edges=(("Requires", "b.service"),)), obs("b.service")))
        self.assertEqual(len(graph.edges), 1)
        self.assertEqual(graph.edges[0].kind, "Requires")

    def test_scope_isolation(self):
        observations = (obs("a.service"), obs("a.service", scope=Scope.SYSTEM))
        inv = Inventory(tuple(Unit(s, "a.service") for s in Scope), ())
        graph = consolidate(inv, RelationReport(observations, ()))
        self.assertEqual(len(graph.nodes), 2)

    def test_conflicting_alias_not_merged(self):
        graph = self.graph((obs("a.service", ("a.service", "alias.service")),
                            obs("b.service", ("b.service", "alias.service"))))
        self.assertIn("conflicting-alias-claims", graph.issues)
        self.assertIn(Node(Scope.USER, "alias.service"), graph.nodes)
        self.assertNotIn(Node(Scope.USER, "alias.service"), dict(graph.aliases))

    def test_conflicting_canonical_preserves_positive_edges(self):
        graph = self.graph((obs("a.service", ("a.service", "alias.service")),
                            obs("a.service", ("a.service", "alias.service"),
                                edges=(("Wants", "b.service"),), requested="alias.service")))
        self.assertIn("conflicting-canonical-observations", graph.issues)
        self.assertEqual(len(graph.edges), 1)

    def test_unobserved_target_and_report_issues(self):
        graph = self.graph((obs("a.service", edges=(("Triggers", "outside.socket"),)),),
                           issues=("partial",))
        self.assertIn("partial", graph.issues)
        self.assertIn("unobserved-graph-nodes", graph.issues)
        self.assertIn("edge-target-outside-inventory-and-aliases", graph.issues)
        self.assertIn(Node(Scope.USER, "outside.socket"), graph.nodes)

    def test_missing_property_not_empty(self):
        graph = self.graph((obs("a.service", missing=("Requires",)),))
        self.assertIn("relation-properties-missing", graph.issues)

    def test_invalid_relation_rejected(self):
        o = obs("a.service")
        for edge in (Relation(Scope.SYSTEM, "a.service", "Requires", "b.service"),
                     Relation(Scope.USER, "b.service", "Requires", "a.service"),
                     Relation(Scope.USER, "a.service", "invalid", "b.service")):
            with self.assertRaises(ValueError):
                self.graph((replace(o, edges=(edge,)),))

    def test_duplicate_inventory_rejected(self):
        with self.assertRaises(ValueError):
            self.graph((), names=("a.service", "a.service"))

    def test_context_units_not_lost(self):
        graph = self.graph((obs("a.service", edges=(("After", "-.mount"),)),), names=("a.service", "-.mount"))
        self.assertIn(Node(Scope.USER, "-.mount"), graph.nodes)
        self.assertEqual(graph.edges[0].target.name, "-.mount")
