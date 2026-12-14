import unittest
from dataclasses import replace
from unittest.mock import patch
from central_de_coisinhas.core import Action, Observation, Resource, Scope, Runtime, Startup
from central_de_coisinhas.relation_graph import Graph, Node, Edge
from central_de_coisinhas.communication_impact import review
from central_de_coisinhas.profiles import Profile, Desired, capture
from central_de_coisinhas.protection import Veto
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)


class DynamicBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        self.obs = Observation(self.resource, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
        self.target = Node(Scope.SYSTEM, "dbus.service")
        self.other = Node(Scope.SYSTEM, "example.service")
        self.graph = Graph(tuple(sorted((self.target, self.other))), (),
                           (Edge(self.other, "Requires", self.target),),
                           tuple(sorted((self.target, self.other))), ())
        self.report = review(self.graph, self.target, Action.STOP, 1)
        self.reports = {(self.resource, Action.STOP): self.report}

    def test_missing(self):
        result = plan_guarded_action(self.obs, Action.STOP)
        self.assertFalse(result.permitted)
        self.assertIn("dynamic-review-unavailable", result.reason)

    def test_positive_impact(self):
        result = plan_guarded_action(self.obs, Action.STOP, dynamic_review=self.report)
        self.assertFalse(result.permitted)
        for reason in ("dynamic-review-potential-graph-impact",
                       "dynamic-review-untrusted", "dynamic-review-coverage-incomplete",
                       "fundamental:system-bus", "executor-not-available"):
            self.assertIn(reason, result.reason)

    def test_wrong_action(self):
        result = plan_guarded_action(self.obs, Action.RESTART, dynamic_review=self.report)
        self.assertIn("dynamic-review-target-or-action-mismatch", result.reason)
        self.assertFalse(result.permitted)

    def test_wrong_scope(self):
        obs = replace(self.obs, resource=replace(self.resource, scope=Scope.USER))
        result = plan_guarded_action(obs, Action.STOP, dynamic_review=self.report)
        self.assertIn("dynamic-review-target-or-action-mismatch", result.reason)
        self.assertFalse(result.permitted)

    def test_group(self):
        result = plan_guarded_group((self.resource,), Action.STOP, (self.obs,),
                                    dynamic_reviews=self.reports)
        self.assertFalse(result.permitted)
        self.assertEqual(result.steps, ())
        self.assertIn("dynamic-review-potential-graph-impact", result.reason)

    def test_profile(self):
        profile = Profile("example", (Desired(self.resource, Runtime.INACTIVE),))
        result = plan_guarded_profile(profile, (self.obs,), dynamic_reviews=self.reports)
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())
        self.assertIn("dynamic-review-untrusted", result.reason)

    def test_restoration(self):
        snapshot = capture("example", (replace(self.obs, runtime=Runtime.INACTIVE),))
        result = plan_guarded_restoration(snapshot, (self.obs,), dynamic_reviews=self.reports)
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())
        self.assertIn("dynamic-review-untrusted", result.reason)

    def test_empty_impact_and_veto(self):
        graph = replace(self.graph, edges=())
        report = review(graph, self.target, Action.STOP, 1)
        with patch("central_de_coisinhas.guarded_planning.evaluate_observed", return_value=Veto(())):
            result = plan_guarded_action(self.obs, Action.STOP, dynamic_review=report)
        self.assertFalse(result.permitted)
        self.assertIn("executor-not-available", result.reason)
        self.assertIn("dynamic-review-untrusted", result.reason)

    def test_invalid_report(self):
        with self.assertRaises(ValueError):
            plan_guarded_action(self.obs, Action.STOP, dynamic_review=object())

    def test_no_change(self):
        profile = Profile("example", (Desired(self.resource, Runtime.ACTIVE),))
        result = plan_guarded_profile(profile, (self.obs,), dynamic_reviews=self.reports)
        self.assertFalse(result.permitted)
        self.assertEqual(result.groups, ())
        self.assertIn("executor-not-available", result.reason)
