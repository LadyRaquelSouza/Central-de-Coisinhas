"""Regression guards for the current operational boundary, not a security sandbox."""
import ast
from pathlib import Path
import unittest
from unittest.mock import patch
from central_de_coisinhas.core import Action, Resource, Scope, Observation, Runtime, Startup
from central_de_coisinhas.protection import Veto
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)
from central_de_coisinhas.profiles import Profile, Desired, capture

PACKAGE = Path(__file__).resolve().parents[1] / "central_de_coisinhas"
SIMULATORS = {"plan_action", "plan_group", "plan_profile"}
SIMULATION_MODULES = {"core.py", "groups.py", "profiles.py"}


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        self.obs = Observation(self.resource, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))

    def test_no_direct_simulator_references_outside_simulation_modules(self):
        for path in sorted(PACKAGE.glob("*.py")):
            if path.name in SIMULATION_MODULES:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                with self.subTest(file=path.name, line=getattr(node, "lineno", None)):
                    if isinstance(node, ast.ImportFrom):
                        self.assertFalse(SIMULATORS.intersection(a.name for a in node.names))
                    elif isinstance(node, ast.Name):
                        self.assertNotIn(node.id, SIMULATORS)
                    elif isinstance(node, ast.Attribute):
                        self.assertNotIn(node.attr, SIMULATORS)

    def test_cli_document_plans_use_guarded_functions(self):
        tree = ast.parse((PACKAGE / "cli_management.py").read_text(encoding="utf-8"))
        calls = {n.func.id for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        self.assertTrue({"plan_guarded_profile", "plan_guarded_restoration"} <= calls)

    def test_empty_veto_cannot_grant_operational_permission(self):
        with patch("central_de_coisinhas.guarded_planning.evaluate_observed", return_value=Veto(())):
            plan = plan_guarded_action(self.obs, Action.STOP)
            group = plan_guarded_group((self.resource,), Action.STOP, (self.obs,))
            profile = plan_guarded_profile(Profile("example", (Desired(self.resource, Runtime.INACTIVE),)), (self.obs,))
            from dataclasses import replace
            snapshot = capture("example", (replace(self.obs, runtime=Runtime.INACTIVE),))
            restoration = plan_guarded_restoration(snapshot, (self.obs,))
        for result in (plan, group, profile, restoration):
            self.assertFalse(result.permitted)
            self.assertIn("executor-not-available", result.reason)
        self.assertEqual(group.steps, ())
        self.assertEqual(profile.groups, ())
        self.assertEqual(restoration.groups, ())

    def test_missing_group_observation_retains_barrier(self):
        result = plan_guarded_group((self.resource,), Action.STOP, ())
        self.assertFalse(result.permitted)
        self.assertEqual(result.steps, ())
        self.assertIn("missing-current-observation", result.reason)
        self.assertIn("executor-not-available", result.reason)

    def test_invalid_duplicate_observations_refused(self):
        with self.assertRaises(ValueError):
            plan_guarded_group((self.resource,), Action.STOP, (self.obs, self.obs))

    def test_mixed_profile_cannot_return_partial_steps(self):
        other = Resource("systemd", Scope.USER, "example.service")
        obs = Observation(other, Runtime.INACTIVE, Startup.DISABLED, frozenset(Action))
        profile = Profile("example", (Desired(self.resource, Runtime.INACTIVE),
                                      Desired(other, Runtime.ACTIVE, Startup.ENABLED)))
        result = plan_guarded_profile(profile, (self.obs, obs))
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())
        self.assertIn("fundamental:system-bus", result.reason)
        self.assertIn("executor-not-available", result.reason)
