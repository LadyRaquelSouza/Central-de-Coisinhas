import unittest
from dataclasses import replace
from central_de_coisinhas.core import Resource, Scope, Action, Observation, Runtime, Startup, Policy
from central_de_coisinhas.registry import Registration, Registry
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.action_criticality import Claim
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)
from central_de_coisinhas.profiles import Profile, Desired, capture

R = Resource("systemd", Scope.USER, "example.service")
OBS = Observation(R, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
IDENT = UnitRelations(R.scope, R.identifier, R.identifier, (R.identifier,), "loaded", (), ())
CLAIM = Claim(R, Action.STOP, "synthetic")
REG = Registry((Registration(R, Policy(frozenset((Action.STOP,)), False)),))


class GuardedCriteriaTests(unittest.TestCase):
    def test_positive_candidate_still_blocked(self):
        result = plan_guarded_action(OBS, Action.STOP, registry=REG,
                                     identity_observation=IDENT, claims=(CLAIM,))
        self.assertFalse(result.permitted)
        self.assertIn("criteria:authenticated-evidence", result.reason)
        self.assertIn("criteria:operational-revalidation", result.reason)
        self.assertNotIn("criteria:explicit-local-policy", result.reason)
        self.assertNotIn("criteria:positive-action-candidate", result.reason)
        self.assertIn("executor-not-available", result.reason)

    def test_missing_context(self):
        result = plan_guarded_action(OBS, Action.STOP)
        self.assertIn("criteria:registered-exact-resource", result.reason)
        self.assertIn("criteria:explicit-local-policy", result.reason)
        self.assertIn("criteria:positive-action-candidate", result.reason)

    def test_other_action(self):
        result = plan_guarded_action(OBS, Action.DISABLE, registry=REG,
                                     identity_observation=IDENT, claims=(CLAIM,))
        self.assertIn("criteria:explicit-local-policy", result.reason)
        self.assertIn("criteria:positive-action-candidate", result.reason)

    def test_alias_protected(self):
        alias = Resource("systemd", Scope.USER, "alias.service")
        registry = Registry((*REG.entries, Registration(alias)))
        identity = replace(IDENT, aliases=(R.identifier, alias.identifier))
        result = plan_guarded_action(OBS, Action.STOP, registry=registry,
                                     identity_observation=identity, claims=(CLAIM,))
        self.assertIn("criteria-alias-protected", result.reason)

    def test_invalid_registry(self):
        with self.assertRaises(ValueError):
            plan_guarded_action(OBS, Action.STOP, registry=object())

    def test_duplicate_claims(self):
        with self.assertRaises(ValueError):
            plan_guarded_action(OBS, Action.STOP, claims=(CLAIM, CLAIM))

    def test_group_profile_restoration(self):
        kwargs = dict(registry=REG, claims=(CLAIM,), identity_observations={R: IDENT})
        group = plan_guarded_group((R,), Action.STOP, (OBS,), **kwargs)
        profile = plan_guarded_profile(Profile("example", (Desired(R, Runtime.INACTIVE),)),
                                       (OBS,), **kwargs)
        snapshot = capture("example", (replace(OBS, runtime=Runtime.INACTIVE),))
        restoration = plan_guarded_restoration(snapshot, (OBS,), **kwargs)
        for result in (group, profile, restoration):
            self.assertFalse(result.permitted)
            self.assertIn("criteria:authenticated-evidence", result.reason)
            self.assertNotIn("criteria:explicit-local-policy", result.reason)
        self.assertEqual(group.steps, ())
        self.assertEqual(profile.groups, ())
        self.assertEqual(restoration.groups, ())

    def test_missing_observation_still_blocked(self):
        result = plan_guarded_group((R,), Action.STOP, (), registry=REG, claims=(CLAIM,))
        self.assertFalse(result.permitted)
        self.assertEqual(result.steps, ())
        self.assertIn("missing-current-observation", result.reason)
