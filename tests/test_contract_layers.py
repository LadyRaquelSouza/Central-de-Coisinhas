from dataclasses import replace
from pathlib import Path
import unittest
from central_de_coisinhas.contracts import decode_contract, Protection
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.environment import Distribution, Environment
from central_de_coisinhas.core import Resource, Scope

ROOT = Path(__file__).resolve().parents[1] / "contracts"


class LayerTests(unittest.TestCase):
    def setUp(self):
        self.base = decode_contract((ROOT / "example-v2.json").read_bytes())
        self.overlay = replace(self.base, contract_id="example-desktop", revision=3,
                               protections=(Protection(Resource("systemd", Scope.USER,
                                   "example-desktop.service"), "Desktop"),),
                               dependencies=(), native_packages=("example-desktop",))
        self.env = Environment(Distribution("example", (), None, None, "rolling"),
                               ("kde",), None, True, True, (), ())

    def test_additive(self):
        result = compose(self.base, (self.overlay,), self.env)
        self.assertTrue(result.compatible)
        self.assertFalse(result.safe_for_mutation)
        self.assertEqual(result.protections, self.base.protections + self.overlay.protections)
        self.assertEqual(result.dependencies, self.base.dependencies)
        self.assertEqual(result.native_packages, ("example-core", "example-desktop"))
        self.assertEqual(tuple(c.revision for c in result.contracts), (1, 3))

    def test_empty_overlay_never_removes(self):
        overlay = replace(self.overlay, protections=(), dependencies=(), native_packages=())
        result = compose(self.base, (overlay,), self.env)
        self.assertEqual(result.protections, self.base.protections)
        self.assertEqual(result.dependencies, self.base.dependencies)

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            compose(self.base, (self.base,), self.env)

    def test_foreign_distribution_rejected(self):
        with self.assertRaises(ValueError):
            compose(self.base, (replace(self.overlay, distribution_id="other"),), self.env)

    def test_incompatible_not_silently_dropped(self):
        overlay = replace(self.overlay, builds=("other",))
        result = compose(self.base, (overlay,), self.env)
        self.assertFalse(result.compatible)
        self.assertIn("example-desktop:build-mismatch", result.issues)
        self.assertIn(overlay.protections[0], result.protections)

    def test_legacy_not_compatible_layer(self):
        old = decode_contract((ROOT / "example.json").read_bytes())
        self.assertFalse(compose(old, (), self.env).compatible)

    def test_deduplicate_exact_rules_preserve_reasons(self):
        other = replace(self.overlay, protections=(self.base.protections[0],
                        replace(self.base.protections[0], reason="Another reason")))
        result = compose(self.base, (other,), self.env)
        self.assertEqual(len(result.protections), 2)

    def test_bound(self):
        with self.assertRaises(ValueError):
            compose(self.base, tuple(replace(self.overlay, contract_id=f"layer-{i}")
                                     for i in range(16)), self.env)
