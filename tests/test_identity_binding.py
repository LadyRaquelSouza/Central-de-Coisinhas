import unittest
from dataclasses import replace
from central_de_coisinhas.identity_binding import review
from central_de_coisinhas.core import Scope, Action
from central_de_coisinhas.relation_graph import Node, Graph
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.local_inspection import inspect
from central_de_coisinhas.source_coverage import Selection

A = Node(Scope.SYSTEM, "a.service")
B = Node(Scope.SYSTEM, "alias.service")
G = Graph((A,), ((A, A), (B, A)), (), (A,), ())
OBS = UnitRelations(Scope.SYSTEM, B.name, A.name, (A.name, B.name), "loaded", (), ())


class IdentityBindingTests(unittest.TestCase):
    def test_alias(self):
        result = review(G, B, OBS)
        self.assertEqual(result.requested, B)
        self.assertEqual(result.canonical, A)
        self.assertTrue(result.consistent)
        self.assertFalse(result.safe_for_mutation)

    def test_canonical(self):
        self.assertTrue(review(G, A, replace(OBS, requested=A.name)).consistent)

    def test_missing(self):
        self.assertFalse(review(G, B).consistent)

    def test_scope(self):
        self.assertFalse(review(G, B, replace(OBS, scope=Scope.USER)).consistent)

    def test_wrong_request(self):
        self.assertFalse(review(G, B, replace(OBS, requested=A.name)).consistent)

    def test_changed_canonical(self):
        self.assertFalse(review(G, B, replace(OBS, canonical=B.name)).consistent)

    def test_alias_drift(self):
        for aliases in ((B.name,), (A.name, B.name, "extra.service"),
                        (A.name, B.name, B.name)):
            self.assertFalse(review(G, B, replace(OBS, aliases=aliases)).consistent)

    def test_unloaded(self):
        self.assertFalse(review(G, B, replace(OBS, load_state="not-found")).consistent)

    def test_disputed(self):
        self.assertFalse(review(replace(G, issues=("conflicting-alias-claims",)), B, OBS).consistent)

    def test_unobserved(self):
        self.assertFalse(review(replace(G, observed=()), B, OBS).consistent)

    def test_invalid_type(self):
        with self.assertRaises(ValueError):
            review(G, B, object())

    def test_inspection_preserves_names(self):
        result = inspect(G, B, Action.STOP, Selection(),
                         identity_observation=OBS, clock=lambda: 1)
        self.assertEqual(result.binding.requested, B)
        self.assertEqual(result.binding.canonical, A)
        self.assertIn("binding-source-untrusted", result.issues)
        self.assertFalse(result.safe_for_mutation)
