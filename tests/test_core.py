import unittest
from unittest.mock import patch
from central_de_coisinhas.core import (
    Action, Observation, Policy, Resource, Runtime, Scope, Startup, dry_run, plan_action,
)


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.USER, "example.service")
        self.policy = Policy(frozenset(Action), protected=False)

    def observation(self, runtime=Runtime.INACTIVE, startup=Startup.DISABLED, supported=None):
        return Observation(self.resource, runtime, startup,
                           frozenset(Action) if supported is None else supported)

    def test_default_and_protected_deny(self):
        self.assertFalse(plan_action(self.observation(), Action.START).permitted)
        self.assertFalse(plan_action(self.observation(), Action.START,
                                    Policy(frozenset(Action), True)).permitted)

    def test_explicit_action_permission(self):
        policy = Policy(frozenset({Action.START}), False)
        self.assertTrue(plan_action(self.observation(), Action.START, policy).permitted)
        self.assertFalse(plan_action(self.observation(), Action.STOP, policy).permitted)

    def test_independent_states(self):
        obs = self.observation(Runtime.ACTIVE, Startup.DISABLED)
        plan = plan_action(obs, Action.ENABLE, self.policy)
        self.assertTrue(plan.permitted)
        self.assertFalse(plan.no_op)
        self.assertIs(plan.expected.runtime, Runtime.ACTIVE)
        self.assertTrue(plan_action(obs, Action.START, self.policy).no_op)
        obs = self.observation(Runtime.INACTIVE, Startup.ENABLED)
        self.assertTrue(plan_action(obs, Action.STOP, self.policy).no_op)
        self.assertFalse(plan_action(obs, Action.START, self.policy).no_op)

    def test_unsupported(self):
        self.assertFalse(plan_action(self.observation(supported=frozenset()),
                                     Action.START, self.policy).permitted)

    def test_unknown_and_masked_deny(self):
        for state in (Runtime.UNKNOWN, Runtime.UNAVAILABLE, Runtime.TRANSITIONING):
            with self.subTest(state=state):
                self.assertFalse(plan_action(self.observation(runtime=state),
                                             Action.START, self.policy).permitted)
        for state in (Startup.UNKNOWN, Startup.UNAVAILABLE, Startup.MASKED):
            with self.subTest(state=state):
                self.assertFalse(plan_action(self.observation(startup=state),
                                             Action.START, self.policy).permitted)

    def test_static_indirect_not_directly_enabled(self):
        for state in (Startup.STATIC, Startup.INDIRECT):
            for action in (Action.ENABLE, Action.DISABLE):
                self.assertFalse(plan_action(self.observation(startup=state),
                                             action, self.policy).permitted)

    def test_no_op_startup(self):
        self.assertTrue(plan_action(self.observation(), Action.DISABLE, self.policy).no_op)

    def test_invalid_identifiers(self):
        for identifier in ("", "--help", "../example", "a;b", "a b", "a\n"):
            with self.subTest(identifier=identifier):
                with self.assertRaises(ValueError):
                    Resource("systemd", Scope.USER, identifier)

    def test_invalid_enums_and_policy(self):
        with self.assertRaises(ValueError):
            Resource("systemd", "user", "example.service")
        with self.assertRaises(ValueError):
            Policy(frozenset({"start"}), False)
        with self.assertRaises(ValueError):
            plan_action(self.observation(), "start", self.policy)

    def test_dry_run_no_execution_and_admin_flag(self):
        resource = Resource("systemd", Scope.SYSTEM, "example.socket")
        obs = Observation(resource, Runtime.INACTIVE, Startup.DISABLED, frozenset(Action))
        with patch("subprocess.Popen", side_effect=AssertionError("No process execution")):
            plan = plan_action(obs, Action.START, self.policy)
            self.assertTrue(plan.administrative)
            self.assertIn("proposed: start", dry_run(plan))
            self.assertIn("administrative", dry_run(plan))
