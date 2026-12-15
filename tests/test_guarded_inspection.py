import unittest
from uuid import UUID
from central_de_coisinhas.boot_clock import BootSample
from dataclasses import replace
from unittest.mock import patch
from central_de_coisinhas.local_inspection import BUDGET_NS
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
                              identity_observation=IDENTITY, clock=lambda: 1,
                              boot_reader=lambda: BootSample(UUID(int=1), 1))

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

    def test_freshness_is_only_negative_diagnostic(self):
        for now, expected in ((1, None), (0, "inspection-review-future"),
                              (1 + BUDGET_NS, "inspection-review-stale"),
                              (True, "inspection-review-clock-invalid")):
            with self.subTest(now=now), patch("central_de_coisinhas.guarded_planning.monotonic_ns", return_value=now):
                result = self.plan(self.report)
                self.assertFalse(result.permitted)
                self.assertIn("inspection-review-freshness-unverified", result.reason)
                self.assertIn("inspection-review-potential-graph-impact", result.reason)
                if expected:
                    self.assertIn(expected, result.reason)
                else:
                    self.assertNotIn("inspection-review-stale", result.reason)
                    self.assertNotIn("inspection-review-future", result.reason)

    def test_over_budget_report(self):
        finished = 1 + BUDGET_NS
        report = replace(self.report, finished_ns=finished,
                         context=replace(self.report.context, reviewed_ns=finished),
                         impact=replace(self.report.impact, communication=replace(
                             self.report.impact.communication, context_reviewed_ns=finished)))
        with patch("central_de_coisinhas.guarded_planning.monotonic_ns", return_value=finished):
            result = self.plan(report)
        self.assertIn("inspection-review-budget-exhausted", result.reason)
        self.assertIn("inspection-review-stale", result.reason)
        self.assertFalse(result.permitted)

    def test_duplicate_binding_names(self):
        binding = self.report.binding
        report = replace(self.report, binding=replace(binding, names=binding.names + (A,)))
        self.assertIn("inspection-review-identity-inconsistent", self.plan(report).reason)

    def test_boolean_reference_rejected(self):
        for report in (
            replace(self.report, context=replace(self.report.context, reviewed_ns=True)),
            replace(self.report, impact=replace(self.report.impact, communication=replace(
                self.report.impact.communication, context_reviewed_ns=True))),
        ):
            with self.subTest(report=report):
                self.assertIn("inspection-review-reference-inconsistent", self.plan(report).reason)

    def test_group_profile_restore_propagate_stale_diagnostic(self):
        kwargs = dict(identity_observations={RESOURCE: IDENTITY},
                      inspections={(RESOURCE, Action.STOP): self.report})
        profile = Profile("example", (Desired(RESOURCE, Runtime.INACTIVE),))
        snapshot = capture("example", (replace(OBS, runtime=Runtime.INACTIVE),))
        with patch("central_de_coisinhas.guarded_planning.monotonic_ns", return_value=1 + BUDGET_NS):
            results = (plan_guarded_group((RESOURCE,), Action.STOP, (OBS,), **kwargs),
                       plan_guarded_profile(profile, (OBS,), **kwargs),
                       plan_guarded_restoration(snapshot, (OBS,), **kwargs))
        for result in results:
            self.assertFalse(result.permitted)
            self.assertIn("inspection-review-stale", result.reason)

    def test_boot_clock_diagnostics(self):
        for current, reason in ((BootSample(UUID(int=2), 2), "boot-identity-changed"),
                                (BootSample(UUID(int=1), 0), "boot-clock-regressed"),
                                (BootSample(UUID(int=1), 1+BUDGET_NS), "boot-clock-expired"),
                                (None, "boot-clock-unavailable")):
            with self.subTest(reason=reason), patch("central_de_coisinhas.guarded_planning.boot_sample", return_value=current):
                result = self.plan(self.report)
                self.assertIn("inspection-review-"+reason, result.reason)
                self.assertFalse(result.permitted)

    def test_outer_window_expired_despite_recent_dynamic_collection(self):
        start = BootSample(UUID(int=1), 1)
        finish = BootSample(start.boot_id, 1+BUDGET_NS)
        report = replace(self.report, boot_start=finish, boot_finish=finish,
                         query_boot_start=start, query_boot_finish=finish)
        with patch("central_de_coisinhas.guarded_planning.boot_sample", return_value=finish):
            result = self.plan(report)
        self.assertIn("inspection-review-query-boot-clock-expired", result.reason)
        self.assertFalse(result.permitted)

    def test_outer_window_does_not_enclose_dynamic_collection(self):
        later = BootSample(UUID(int=1), 2)
        report = replace(self.report, query_boot_start=later, query_boot_finish=later)
        with patch("central_de_coisinhas.guarded_planning.boot_sample", return_value=later):
            result = self.plan(report)
        self.assertIn("inspection-review-query-boot-clock-regressed", result.reason)
        self.assertFalse(result.permitted)
