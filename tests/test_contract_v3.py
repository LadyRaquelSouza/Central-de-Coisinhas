import copy
import json
import unittest
from pathlib import Path
from central_de_coisinhas.contracts import decode_contract
from central_de_coisinhas.contract_layers import compose
from central_de_coisinhas.environment import Distribution, Environment
from central_de_coisinhas.core import Resource, Scope

ROOT = Path(__file__).resolve().parents[1] / "contracts"


class ContractV3Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "example-v3.json").read_text())

    def decode(self):
        return decode_contract(json.dumps(self.data).encode())

    def test_xdg_protection(self):
        c = self.decode()
        self.assertEqual(c.schema_version, 3)
        self.assertEqual(c.protections[-1].resource,
                         Resource("xdg", Scope.USER, "example-maintenance.desktop"))
        self.assertEqual(c.revision, 1)

    def test_invalid_xdg(self):
        for patch in ({"scope": "system"}, {"identifier": "../bad.desktop"},
                      {"identifier": "bad.service"}, {"identifier": "bad:entry.desktop"},
                      {"adapter": "shell"}, {"adapter": []}, {"command": "example"}):
            with self.subTest(patch=patch):
                original = self.data["protected_resources"][-1]["resource"]
                self.data["protected_resources"][-1]["resource"] = {**original, **patch}
                with self.assertRaises(ValueError):
                    self.decode()
                self.data["protected_resources"][-1]["resource"] = original

    def test_adapter_required(self):
        del self.data["protected_resources"][0]["resource"]["adapter"]
        with self.assertRaises(ValueError):
            self.decode()

    def test_legacy_rejects_explicit_adapter(self):
        for name in ("example.json", "example-v2.json"):
            self.data = json.loads((ROOT / name).read_text())
            self.data["protected_resources"][0]["resource"]["adapter"] = "systemd"
            with self.assertRaises(ValueError):
                self.decode()

    def test_xdg_dependency_rejected(self):
        self.data["additional_dependencies"][0]["dependent"] = copy.deepcopy(
            self.data["protected_resources"][-1]["resource"])
        with self.assertRaises(ValueError):
            self.decode()

    def test_duplicate_xdg_rejected(self):
        self.data["protected_resources"].append(copy.deepcopy(self.data["protected_resources"][-1]))
        with self.assertRaises(ValueError):
            self.decode()

    def test_mixed_version_composition(self):
        from dataclasses import replace
        base = decode_contract((ROOT / "example-v2.json").read_bytes())
        overlay = replace(self.decode(), contract_id="example-xdg")
        env = Environment(Distribution("example", (), None, None, "rolling"),
                          (), None, True, True, (), ())
        result = compose(base, (overlay,), env)
        self.assertTrue(result.compatible)
        self.assertFalse(result.safe_for_mutation)
        self.assertIn(overlay.protections[-1], result.protections)
