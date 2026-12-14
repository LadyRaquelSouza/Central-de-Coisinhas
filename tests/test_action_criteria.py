import unittest
from dataclasses import replace
from central_de_coisinhas.action_criteria import review
from central_de_coisinhas.action_criticality import Claim
from central_de_coisinhas.core import Resource, Scope, Action, Observation, Runtime, Startup, Policy
from central_de_coisinhas.registry import Registry, Registration
from central_de_coisinhas.relations import UnitRelations

R = Resource("systemd", Scope.USER, "example.service")
OBS = Observation(R, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
IDENT = UnitRelations(R.scope, R.identifier, R.identifier, (R.identifier,), "loaded", (), ())
CLAIM = Claim(R, Action.STOP, "synthetic")
REG = Registry((Registration(R, Policy(frozenset((Action.STOP,)), False)),))


class ActionCriteriaTests(unittest.TestCase):
    def evaluate(self, obs=OBS, action=Action.STOP, registry=REG, identity=IDENT, claims=(CLAIM,)):
        result = review(obs, action, registry, identity_observation=identity, claims=claims)
        self.assertFalse(result.safe_for_mutation)
        return {c.name: c.satisfied for c in result.criteria}

    def test_independent_gates(self):
        c = self.evaluate()
        self.assertTrue(c["explicit-local-policy"])
        self.assertTrue(c["positive-action-candidate"])
        self.assertFalse(c["authenticated-evidence"])
        self.assertFalse(c["operational-revalidation"])

    def test_missing_registry(self):
        c = self.evaluate(registry=None)
        self.assertFalse(c["registered-exact-resource"])
        self.assertFalse(c["explicit-local-policy"])

    def test_protected_default(self):
        self.assertFalse(self.evaluate(registry=Registry((Registration(R),)))["explicit-local-policy"])

    def test_wrong_action(self):
        c = self.evaluate(action=Action.DISABLE)
        self.assertFalse(c["explicit-local-policy"])
        self.assertFalse(c["positive-action-candidate"])

    def test_unsupported(self):
        self.assertFalse(self.evaluate(obs=replace(OBS, supported=frozenset()))["supported-action"])

    def test_unknown_runtime(self):
        self.assertFalse(self.evaluate(obs=replace(OBS, runtime=Runtime.TRANSITIONING))["runtime-stable-known"])

    def test_static_startup(self):
        c = self.evaluate(obs=replace(OBS, startup=Startup.STATIC), action=Action.DISABLE)
        self.assertFalse(c["startup-change-supported"])

    def test_missing_identity(self):
        self.assertFalse(self.evaluate(identity=None)["structural-identity"])

    def test_missing_claim(self):
        self.assertFalse(self.evaluate(claims=())["positive-action-candidate"])

    def test_alias_protection(self):
        alias = Resource("systemd", Scope.USER, "alias.service")
        identity = replace(IDENT, aliases=(R.identifier, alias.identifier))
        registry = Registry((*REG.entries, Registration(alias)))
        self.assertFalse(self.evaluate(registry=registry, identity=identity)["explicit-local-policy"])

    def test_fundamental(self):
        resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        result = self.evaluate(obs=replace(OBS, resource=resource), registry=Registry(
            (Registration(resource, Policy(frozenset((Action.STOP,)), False)),)),
            identity=UnitRelations(resource.scope, resource.identifier, resource.identifier,
                                   (resource.identifier,), "loaded", (), ()),
            claims=(Claim(resource, Action.STOP, "synthetic"),))
        self.assertFalse(result["no-known-protection"])
        self.assertFalse(result["positive-action-candidate"])
