import unittest
from pathlib import Path
from dataclasses import replace
from central_de_coisinhas.core import Resource, Scope, Action
from central_de_coisinhas.contracts import decode_contract
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.environment import Distribution, Environment
from central_de_coisinhas.relations import UnitRelations
from central_de_coisinhas.observed_protection import evaluate_observed
from central_de_coisinhas.protection import FUNDAMENTAL
from central_de_coisinhas.xdg import Inventory, Entry, Eligibility

ROOT = Path(__file__).resolve().parents[1] / "contracts/candidates"


class ObservedProtectionTests(unittest.TestCase):
    def setUp(self):
        self.env = Environment(Distribution("garuda", (), None, None, "rolling"),
                               ("kde",), "wayland", True, True, ("pacman",), (),
                               ("garuda-dr460nized",))
        layers = [decode_contract((ROOT / (name + ".json")).read_bytes())
                  for name in ("garuda", "garuda-kde", "garuda-dr460nized")]
        self.composition = compose(layers[0], layers[1:], self.env)
        self.resource = Resource("systemd", Scope.SYSTEM, "example.service")
        self.obs = UnitRelations(Scope.SYSTEM, "example.service", "garuda-pacman-lock.service",
                                 ("example.service", "garuda-pacman-lock.service"), "loaded", (), ())

    def test_contract_canonical_and_alias(self):
        for obs in (self.obs, replace(self.obs, canonical="example.service")):
            for action in Action:
                veto = evaluate_observed(self.resource, action, obs, self.composition)
                self.assertTrue(veto.blocked)
                self.assertTrue(any(x.startswith("contract:") for x in veto.reasons))
                self.assertFalse(veto.safe_for_mutation)

    def test_inconsistent_alias_not_matched(self):
        veto = evaluate_observed(self.resource, Action.STOP,
                                 replace(self.obs, scope=Scope.USER), self.composition)
        self.assertIn("identity-unverified", veto.reasons)
        self.assertFalse(any(x.startswith("contract:") for x in veto.reasons))

    def test_exact_contract_without_observation(self):
        resource = Resource("systemd", Scope.SYSTEM, "garuda-pacman-lock.service")
        veto = evaluate_observed(resource, Action.STOP, composition=self.composition)
        self.assertTrue(any(x.startswith("contract:") for x in veto.reasons))
        self.assertIn("identity-unverified", veto.reasons)

    def test_xdg_contract(self):
        resource = Resource("xdg", Scope.USER, "org.kde.plasmashell.desktop")
        entry = Entry(resource.identifier, Path("/example.desktop"), True, Eligibility.HIDDEN)
        veto = evaluate_observed(resource, Action.DISABLE, Inventory((entry,), True),
                                 self.composition)
        self.assertTrue(any(x.startswith("contract:") for x in veto.reasons))

    def test_missing_context(self):
        veto = evaluate_observed(self.resource, Action.STOP, self.obs)
        self.assertIn("contract-context-unavailable", veto.reasons)

    def test_incompatible_context_retains_restriction(self):
        composition = replace(self.composition, issues=("synthetic-mismatch",))
        veto = evaluate_observed(self.resource, Action.STOP, self.obs, composition)
        self.assertIn("contract-context:synthetic-mismatch", veto.reasons)
        self.assertTrue(any(x.startswith("contract:") for x in veto.reasons))

    def test_baseline_expansion(self):
        for name in ("display-manager.service", "systemd-remount-fs.service",
                     "systemd-fsck-root.service", "systemd-udevd-control.socket",
                     "systemd-udevd-kernel.socket"):
            resource = Resource("systemd", Scope.SYSTEM, name)
            self.assertIn(resource, {rule.resource for rule in FUNDAMENTAL})
            self.assertTrue(evaluate_observed(resource, Action.START).blocked)

    def test_no_positive_authority(self):
        obs = replace(self.obs, canonical="example.service", aliases=("example.service",))
        veto = evaluate_observed(self.resource, Action.START, obs, self.composition)
        self.assertIn("operational-trust-unestablished", veto.reasons)
        self.assertTrue(veto.blocked)
