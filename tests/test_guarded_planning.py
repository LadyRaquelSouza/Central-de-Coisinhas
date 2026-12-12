import unittest
from central_de_coisinhas.core import Action, Observation, Resource, Scope, Runtime, Startup
from central_de_coisinhas.profiles import Profile, Desired, capture
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)


class GuardedPlanningTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        self.obs = Observation(self.resource, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
        self.profile = Profile("example", (Desired(self.resource, Runtime.INACTIVE),))

    def test_individual_all_actions_blocked(self):
        for action in Action:
            result = plan_guarded_action(self.obs, action)
            self.assertFalse(result.permitted)
            self.assertIn("fundamental:system-bus", result.reason)
            self.assertIn("executor-not-available", result.reason)

    def test_group_has_no_steps(self):
        result = plan_guarded_group((self.resource,), Action.STOP, (self.obs,))
        self.assertFalse(result.permitted)
        self.assertEqual(result.steps, ())
        self.assertIn("fundamental:system-bus", result.reason)

    def test_profile_has_no_groups(self):
        result = plan_guarded_profile(self.profile, (self.obs,))
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())
        self.assertIn("fundamental:system-bus", result.reason)

    def test_restoration_checks_current_state(self):
        from dataclasses import replace
        snapshot = capture("example", (replace(self.obs, runtime=Runtime.INACTIVE),))
        result = plan_guarded_restoration(snapshot, (self.obs,))
        self.assertFalse(result.permitted)
        self.assertIn("fundamental:system-bus", result.reason)

    def test_missing_observations(self):
        result = plan_guarded_profile(self.profile, ())
        self.assertFalse(result.permitted)
        self.assertIn("missing-current-observation", result.reason)

    def test_no_change_is_not_authorization(self):
        result = plan_guarded_profile(Profile("example", (Desired(self.resource, Runtime.ACTIVE),)), (self.obs,))
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())

    def test_unknown_resource_blocked(self):
        obs = Observation(Resource("systemd", Scope.USER, "example.service"),
                          Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
        result = plan_guarded_action(obs, Action.STOP)
        self.assertFalse(result.permitted)
        self.assertIn("criticality-unknown", result.reason)
