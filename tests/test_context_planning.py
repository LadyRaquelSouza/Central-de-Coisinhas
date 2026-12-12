import unittest
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch
from central_de_coisinhas.core import Action, Resource, Scope, Observation, Runtime, Startup
from central_de_coisinhas.contracts import decode_contract
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.environment import Environment, Distribution
from central_de_coisinhas.profiles import Profile, Desired, capture
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)

ROOT = Path(__file__).resolve().parents[1] / "contracts/candidates"


class ContextPlanningTests(unittest.TestCase):
    def setUp(self):
        self.env = Environment(Distribution("garuda", (), None, None, "rolling"),
                               ("kde",), "wayland", True, True, ("pacman",), (),
                               ("garuda-dr460nized",))
        self.layers = tuple(decode_contract((ROOT / (name + ".json")).read_bytes())
                            for name in ("garuda", "garuda-kde", "garuda-dr460nized"))
        self.composition = compose(self.layers[0], self.layers[1:], self.env)
        self.resource = Resource("systemd", Scope.SYSTEM, "garuda-pacman-lock.service")
        self.obs = Observation(self.resource, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
        self.profile = Profile("example", (Desired(self.resource, Runtime.INACTIVE),))
        self.snapshot = capture("example", (replace(self.obs, runtime=Runtime.INACTIVE),))
        clock = patch("central_de_coisinhas.guarded_planning.datetime")
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        self.clock.now.return_value = datetime(2026, 12, 12, tzinfo=timezone.utc)

    def plans(self, **kwargs):
        return (
            plan_guarded_action(self.obs, Action.STOP, **kwargs),
            plan_guarded_group((self.resource,), Action.STOP, (self.obs,), **kwargs),
            plan_guarded_profile(self.profile, (self.obs,), **kwargs),
            plan_guarded_restoration(self.snapshot, (self.obs,), **kwargs),
        )

    def test_missing_context_all_paths(self):
        for plan in self.plans():
            self.assertFalse(plan.permitted)
            self.assertIn("context-review-unavailable", plan.reason)

    def test_expiry_all_paths(self):
        self.clock.now.return_value = datetime(2027, 2, 1, tzinfo=timezone.utc)
        for plan in self.plans(environment=self.env, composition=self.composition):
            self.assertFalse(plan.permitted)
            self.assertIn("context-review:garuda:review-expired", plan.reason)

    def test_current_context_does_not_authorize(self):
        for plan in self.plans(environment=self.env, composition=self.composition):
            self.assertFalse(plan.permitted)
            self.assertIn("executor-not-available", plan.reason)
            self.assertIn("contract:", plan.reason)
            self.assertNotIn("context-review:", plan.reason)

    def test_drift_all_paths(self):
        for plan in self.plans(environment=self.env,
                               composition=replace(self.composition, protections=())):
            self.assertFalse(plan.permitted)
            self.assertIn("context-review:composition-drift:protections", plan.reason)

    def test_missing_layer_even_without_observation(self):
        composition = compose(self.layers[0], (), self.env)
        plan = plan_guarded_profile(self.profile, (), environment=self.env,
                                    composition=composition)
        self.assertIn("context-review:missing-layer:garuda-kde", plan.reason)
        self.assertFalse(plan.permitted)

    def test_no_change_still_reviews_context(self):
        profile = Profile("example", (Desired(self.resource, Runtime.ACTIVE),))
        plan = plan_guarded_profile(profile, (self.obs,), environment=self.env,
                                    composition=compose(self.layers[0], (), self.env))
        self.assertIn("context-review:missing-layer:garuda-kde", plan.reason)
        self.assertFalse(plan.permitted)
