import unittest
from dataclasses import replace
from central_de_coisinhas.core import Action, Resource, Scope, Observation, Runtime, Startup
from central_de_coisinhas.relation_graph import Node, Graph, Edge
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.local_inspection import inspect
from central_de_coisinhas.source_coverage import Selection
from central_de_coisinhas.guarded_planning import (
    plan_guarded_action, plan_guarded_group, plan_guarded_profile, plan_guarded_restoration)
from central_de_coisinhas.profiles import Profile, Desired, capture

A = Node(Scope.SYSTEM, "dbus.service")
B = Node(Scope.SYSTEM, "alias.service")
C = Node(Scope.SYSTEM, "example.service")
G = Graph(tuple(sorted((A, C))), ((A, A), (B, A)), (Edge(C, "Requires", A),),
          tuple(sorted((A, C))), ())
IDENTITY = UnitRelations(Scope.SYSTEM, B.name, A.name, (A.name, B.name), "loaded", (), ())
RESOURCE = Resource("systemd", Scope.SYSTEM, B.name)
OBS = Observation(RESOURCE, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))


class GuardedInspectionTests(unittest.TestCase):
    def setUp(self):
        self.report = inspect(G, B, Action.STOP, Selection(),
                              identity_observation=IDENTITY, clock=lambda: 1)

    def plan(self, report, identity=IDENTITY, action=Action.STOP):
        return plan_guarded_action(OBS, action, identity_observation=identity,
                                   inspection=report)

    def test_alias_bound_but_denied(self):
        result = self.plan(self.report)
        self.assertFalse(result.permitted)
        for reason in ("fundamental:system-bus", "inspection-review-untrusted",
                       "inspection-review-coverage-incomplete",
                       "inspection-review-potential-graph-impact", "executor-not-available"):
            self.assertIn(reason, result.reason)

    def test_missing(self):
        self.assertIn("inspection-review-unavailable", self.plan(None).reason)

    def test_wrong_action(self):
        self.assertIn("inspection-review-target-or-action-mismatch",
                      self.plan(self.report, action=Action.START).reason)

    def test_wrong_requested(self):
        report = replace(self.report, binding=replace(self.report.binding, requested=A))
        self.assertIn("inspection-review-target-or-action-mismatch", self.plan(report).reason)

    def test_missing_binding(self):
        self.assertIn("inspection-review-identity-unavailable",
                      self.plan(replace(self.report, binding=None)).reason)

    def test_missing_identity(self):
        self.assertIn("inspection-review-identity-inconsistent",
                      self.plan(self.report, identity=None).reason)

    def test_alias_drift(self):
        identity = replace(IDENTITY, aliases=(A.name, B.name, "other.service"))
        self.assertIn("inspection-review-identity-inconsistent",
                      self.plan(self.report, identity=identity).reason)

    def test_reference(self):
        self.assertIn("inspection-review-reference-inconsistent",
                      self.plan(replace(self.report, finished_ns=2)).reason)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.plan(object())

    def test_group_profile_restoration(self):
        kwargs = dict(identity_observations={RESOURCE: IDENTITY},
                      inspections={(RESOURCE, Action.STOP): self.report})
        group = plan_guarded_group((RESOURCE,), Action.STOP, (OBS,), **kwargs)
        profile = plan_guarded_profile(Profile("example", (Desired(RESOURCE, Runtime.INACTIVE),)),
                                       (OBS,), **kwargs)
        snapshot = capture("example", (replace(OBS, runtime=Runtime.INACTIVE),))
        restoration = plan_guarded_restoration(snapshot, (OBS,), **kwargs)
        for result in (group, profile, restoration):
            self.assertFalse(result.permitted)
            self.assertIn("inspection-review-potential-graph-impact", result.reason)
        self.assertEqual(group.steps, ())
        self.assertEqual(profile.groups, ())
        self.assertEqual(restoration.groups, ())
