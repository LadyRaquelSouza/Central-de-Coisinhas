import unittest
from dataclasses import replace
from pathlib import Path
from central_de_coisinhas.core import Action, Resource, Scope
from central_de_coisinhas.criticality import classify_systemd, classify_xdg
from central_de_coisinhas.protection import Criticality, evaluate
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.xdg import Entry, Inventory, Eligibility


class CriticalityTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.SYSTEM, "example.service")
        self.obs = UnitRelations(Scope.SYSTEM, "example.service", "example.service",
                                 ("example.service",), "loaded", (), ())

    def test_known_identity_remains_essential_without_observation(self):
        resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        result = classify_systemd(resource)
        self.assertIs(result.evidence.criticality, Criticality.ESSENTIAL)
        self.assertFalse(result.evidence.identity_verified)

    def test_alias_matches_fundamental(self):
        obs = replace(self.obs, canonical="dbus.service",
                      aliases=("example.service", "dbus.service"))
        result = classify_systemd(self.resource, obs)
        self.assertTrue(result.evidence.identity_verified)
        self.assertIs(result.evidence.criticality, Criticality.ESSENTIAL)
        self.assertTrue(evaluate(self.resource, Action.STOP, result.evidence).blocked)

    def test_known_alias_even_when_not_canonical(self):
        obs = replace(self.obs, aliases=("example.service", "dbus.service"))
        self.assertIs(classify_systemd(self.resource, obs).evidence.criticality,
                      Criticality.ESSENTIAL)

    def test_unlisted_never_nonessential(self):
        result = classify_systemd(self.resource, self.obs)
        self.assertTrue(result.evidence.identity_verified)
        self.assertIs(result.evidence.criticality, Criticality.UNKNOWN)
        self.assertFalse(result.safe_for_mutation)
        self.assertTrue(evaluate(self.resource, Action.STOP, result.evidence).blocked)

    def test_inconsistent_identity(self):
        for obs in (replace(self.obs, scope=Scope.USER), replace(self.obs, requested="other.service"),
                    replace(self.obs, load_state="not-found"),
                    replace(self.obs, canonical="other.service"),
                    replace(self.obs, aliases=("example.service", "example.service")),
                    replace(self.obs, aliases=("example.service", "other.socket"))):
            with self.subTest(obs=obs):
                self.assertFalse(classify_systemd(self.resource, obs).evidence.identity_verified)

    def test_scope_not_inferred_from_name(self):
        resource = Resource("systemd", Scope.USER, "systemd-logind.service")
        obs = UnitRelations(Scope.USER, resource.identifier, resource.identifier,
                            (resource.identifier,), "loaded", (), ())
        self.assertIs(classify_systemd(resource, obs).evidence.criticality, Criticality.UNKNOWN)

    def test_xdg_known_identity_not_known_criticality(self):
        resource = Resource("xdg", Scope.USER, "example.desktop")
        entry = Entry(resource.identifier, Path("/example.desktop"), True, Eligibility.ELIGIBLE)
        result = classify_xdg(resource, Inventory((entry,), True))
        self.assertTrue(result.evidence.identity_verified)
        self.assertIs(result.evidence.criticality, Criticality.UNKNOWN)
        self.assertTrue(evaluate(resource, Action.DISABLE, result.evidence).blocked)

    def test_xdg_uncertain_or_duplicate(self):
        resource = Resource("xdg", Scope.USER, "example.desktop")
        entry = Entry(resource.identifier, Path("/example.desktop"), True, Eligibility.HIDDEN)
        for inv in (None, Inventory((), True), Inventory((entry,), False),
                    Inventory((entry, entry), True),
                    Inventory((replace(entry, read_ok=False),), True),
                    Inventory((replace(entry, eligibility=Eligibility.UNKNOWN),), True)):
            self.assertFalse(classify_xdg(resource, inv).evidence.identity_verified)
