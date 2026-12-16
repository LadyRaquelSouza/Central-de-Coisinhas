import unittest
from central_de_coisinhas.core import Action, Resource, Scope, Policy
from central_de_coisinhas.contracts import Protection
from central_de_coisinhas.protection import Criticality, Evidence, FUNDAMENTAL, evaluate


class ProtectionTests(unittest.TestCase):
    def setUp(self):
        self.resource = Resource("systemd", Scope.USER, "example.service")
        self.evidence = Evidence(self.resource, Criticality.NONESSENTIAL, True)

    def test_baseline_blocks_all_actions(self):
        for rule in FUNDAMENTAL:
            for action in Action:
                with self.subTest(rule=rule, action=action):
                    evidence = Evidence(rule.resource, Criticality.NONESSENTIAL, True)
                    self.assertTrue(evaluate(rule.resource, action, evidence).blocked)

    def test_broker_canonical_names_without_alias_observation(self):
        for scope, reason in ((Scope.USER, "session-bus"), (Scope.SYSTEM, "system-bus")):
            resource = Resource("systemd", scope, "dbus-broker.service")
            for action in Action:
                with self.subTest(scope=scope, action=action):
                    evidence = Evidence(resource, Criticality.NONESSENTIAL, True)
                    self.assertIn("fundamental:" + reason,
                                  evaluate(resource, action, evidence).reasons)

    def test_absent_evidence(self):
        result = evaluate(self.resource, Action.STOP)
        self.assertTrue(result.blocked)
        self.assertIn("identity-unverified", result.reasons)
        self.assertIn("criticality-unknown", result.reasons)

    def test_mismatched_evidence(self):
        other = Resource("systemd", Scope.SYSTEM, self.resource.identifier)
        self.assertTrue(evaluate(other, Action.STOP, self.evidence).blocked)

    def test_unknown_or_unverified(self):
        for evidence in (Evidence(self.resource, Criticality.UNKNOWN, True),
                         Evidence(self.resource, Criticality.NONESSENTIAL, False)):
            self.assertTrue(evaluate(self.resource, Action.STOP, evidence).blocked)

    def test_essential_category(self):
        evidence = Evidence(self.resource, Criticality.ESSENTIAL, True)
        self.assertIn("essential-resource", evaluate(self.resource, Action.START, evidence).reasons)

    def test_no_veto_is_not_authority(self):
        result = evaluate(self.resource, Action.STOP, self.evidence)
        self.assertFalse(result.blocked)
        self.assertFalse(result.safe_for_mutation)

    def test_additive_contract_reasons(self):
        rules = (Protection(self.resource, "one"), Protection(self.resource, "two"),
                 Protection(self.resource, "one"))
        result = evaluate(self.resource, Action.ENABLE, self.evidence, rules)
        self.assertEqual(result.reasons, ("contract:one", "contract:two"))

    def test_exact_scope_and_adapter(self):
        system = Resource("systemd", Scope.SYSTEM, self.resource.identifier)
        result = evaluate(self.resource, Action.STOP, self.evidence, (Protection(system, "other"),))
        self.assertFalse(result.blocked)
        xdg = Resource("xdg", Scope.USER, "example.desktop")
        result = evaluate(xdg, Action.DISABLE, Evidence(xdg, Criticality.NONESSENTIAL, True),
                          (Protection(xdg, "desktop"),))
        self.assertIn("contract:desktop", result.reasons)

    def test_unsupported_target_and_action(self):
        for resource, action in ((Resource("systemd", Scope.SYSTEM, "example.target"), Action.STOP),
                                 (Resource("xdg", Scope.USER, "example.desktop"), Action.START),
                                 (Resource("unknown", Scope.USER, "example.service"), Action.STOP)):
            result = evaluate(resource, action, Evidence(resource, Criticality.NONESSENTIAL, True))
            self.assertIn("unsupported-resource-action", result.reasons)

    def test_bad_restrictions_rejected(self):
        for rules in ([], (Protection(self.resource, ""),), (Protection(self.resource, "bad\nreason"),)):
            with self.assertRaises(ValueError):
                evaluate(self.resource, Action.STOP, self.evidence, rules)

    def test_local_policy_cannot_replace_veto(self):
        resource = FUNDAMENTAL[0].resource
        policy = Policy(frozenset(Action), False)
        self.assertIn(Action.STOP, policy.allowed)
        self.assertTrue(evaluate(resource, Action.STOP,
                                Evidence(resource, Criticality.NONESSENTIAL, True)).blocked)
