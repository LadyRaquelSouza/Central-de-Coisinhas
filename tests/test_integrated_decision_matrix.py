"""Cross-boundary negative decision matrix; no operational execution."""
import unittest
from dataclasses import replace
from central_de_coisinhas.core import Action, Observation, Resource, Scope, Runtime, Startup
from central_de_coisinhas.profiles import Profile, Desired, capture
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)
from central_de_coisinhas.trust_diagnostics import TrustDiagnostic, BASELINE


class DecisionMatrixTests(unittest.TestCase):
    def test_all_actions_and_scopes(self):
        for scope in Scope:
            resource = Resource("systemd", scope, "dbus.service")
            for runtime in (Runtime.ACTIVE, Runtime.INACTIVE):
                obs = Observation(resource, runtime, Startup.ENABLED, frozenset(Action))
                for action in Action:
                    with self.subTest(scope=scope, runtime=runtime, action=action):
                        diagnostic = TrustDiagnostic(True, None, ())
                        single = plan_guarded_action(obs, action, trust_diagnostic=diagnostic)
                        group = plan_guarded_group((resource,), action, (obs,),
                                                   trust_diagnostic=diagnostic)
                        for result in (single, group):
                            self.assertFalse(result.permitted)
                            for reason in (*BASELINE, "executor-not-available"):
                                self.assertIn(reason, result.reason)
                        self.assertEqual(group.steps, ())

    def test_mixed_profile_and_restoration(self):
        a = Resource("systemd", Scope.USER, "example.service")
        b = Resource("systemd", Scope.SYSTEM, "dbus.service")
        observations = (
            Observation(a, Runtime.INACTIVE, Startup.DISABLED, frozenset(Action)),
            Observation(b, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action)))
        desired = (replace(observations[0], runtime=Runtime.ACTIVE, startup=Startup.ENABLED),
                   replace(observations[1], runtime=Runtime.INACTIVE, startup=Startup.DISABLED))
        profile = Profile("mixed", tuple(Desired(o.resource, o.runtime, o.startup) for o in desired))
        diagnostic = TrustDiagnostic(False, None, ("key-revoked", "key-history-binding-failed"))
        for result in (plan_guarded_profile(profile, observations, trust_diagnostic=diagnostic),
                       plan_guarded_restoration(capture("mixed", desired), observations,
                                                trust_diagnostic=diagnostic)):
            self.assertFalse(result.permitted)
            self.assertEqual(result.groups, ())
            for reason in (*BASELINE, "key-revoked", "key-history-binding-failed",
                           "executor-not-available", a.identifier, b.identifier):
                self.assertIn(reason, result.reason)

    def test_missing_member_never_yields_partial_group(self):
        a = Resource("systemd", Scope.USER, "example.service")
        b = Resource("systemd", Scope.USER, "missing.service")
        obs = Observation(a, Runtime.INACTIVE, Startup.DISABLED, frozenset(Action))
        for action in (Action.START, Action.STOP):
            result = plan_guarded_group((a,b), action, (obs,))
            self.assertFalse(result.permitted)
            self.assertEqual(result.steps, ())
            self.assertIn("missing-current-observation", result.reason)
            self.assertIn("executor-not-available", result.reason)
