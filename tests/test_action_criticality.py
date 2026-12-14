import unittest
from central_de_coisinhas.action_criticality import Claim, Finding, review
from central_de_coisinhas.core import Resource, Scope, Action
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.protection import Criticality

R = Resource("systemd", Scope.USER, "example.service")
OBS = UnitRelations(R.scope, R.identifier, R.identifier, (R.identifier,), "loaded", (), ())
CLAIM = Claim(R, Action.STOP, "synthetic reviewed claim")


class ActionCriticalityTests(unittest.TestCase):
    def test_unknown_without_positive_claim(self):
        self.assertIs(review(R, Action.STOP, OBS).finding, Finding.UNKNOWN)

    def test_candidate_is_not_authority(self):
        result = review(R, Action.STOP, OBS, claims=(CLAIM,))
        self.assertIs(result.finding, Finding.CANDIDATE)
        self.assertIs(result.classification.evidence.criticality, Criticality.UNKNOWN)
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("executor-not-available", result.reasons)

    def test_other_action(self):
        self.assertIs(review(R, Action.DISABLE, OBS, claims=(CLAIM,)).finding, Finding.UNKNOWN)

    def test_other_scope(self):
        other = Resource("systemd", Scope.SYSTEM, R.identifier)
        claim = Claim(other, Action.STOP, "synthetic")
        self.assertIs(review(R, Action.STOP, OBS, claims=(claim,)).finding, Finding.UNKNOWN)

    def test_missing_identity(self):
        self.assertIs(review(R, Action.STOP, claims=(CLAIM,)).finding, Finding.UNKNOWN)

    def test_fundamental_prevails(self):
        resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        claim = Claim(resource, Action.STOP, "synthetic")
        result = review(resource, Action.STOP, claims=(claim,))
        self.assertIs(result.finding, Finding.PROTECTED)
        self.assertIn("fundamental:system-bus", result.reasons)

    def test_alias_protection(self):
        resource = Resource("systemd", Scope.SYSTEM, "alias.service")
        obs = UnitRelations(resource.scope, resource.identifier, "dbus.service",
                            (resource.identifier, "dbus.service"), "loaded", (), ())
        result = review(resource, Action.STOP, obs,
                        claims=(Claim(resource, Action.STOP, "synthetic"),))
        self.assertIs(result.finding, Finding.PROTECTED)

    def test_duplicate_claim(self):
        with self.assertRaises(ValueError):
            review(R, Action.STOP, OBS, claims=(CLAIM, CLAIM))

    def test_invalid_claim(self):
        with self.assertRaises(ValueError):
            Claim(R, Action.STOP, "")

    def test_invalid_batch(self):
        with self.assertRaises(ValueError):
            review(R, Action.STOP, OBS, claims=(object(),))
