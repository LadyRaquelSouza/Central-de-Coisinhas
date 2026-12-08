import copy
import json
import unittest
from pathlib import Path
from central_de_coisinhas.contracts import decode_contract, MAX_BYTES
from central_de_coisinhas.core import Scope

EXAMPLE = Path(__file__).resolve().parents[1] / "contracts/example.json"


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(EXAMPLE.read_text())

    def decode(self):
        return decode_contract(json.dumps(self.data).encode())

    def test_example(self):
        c = self.decode()
        self.assertEqual(c.distribution_id, "example")
        self.assertEqual(c.versions, (None,))
        self.assertEqual(c.protections[0].resource.scope, Scope.SYSTEM)
        self.assertEqual(c.native_packages, ("example-core",))

    def test_no_extra_fields(self):
        for name in ("commands", "allow", "hooks", "trusted"):
            self.data[name] = True
            with self.assertRaises(ValueError):
                self.decode()
            del self.data[name]

    def test_schema_version(self):
        for value in (True, 1.0, 2, "1"):
            self.data["schema_version"] = value
            with self.assertRaises(ValueError):
                self.decode()

    def test_duplicate_json_keys(self):
        with self.assertRaises(ValueError):
            decode_contract(b'{"schema_version":1,"schema_version":1}')

    def test_duplicate_protection(self):
        duplicate = copy.deepcopy(self.data["protected_resources"][0])
        duplicate["reason"] = "Different reason"
        self.data["protected_resources"].append(duplicate)
        with self.assertRaises(ValueError):
            self.decode()

    def test_invalid_resource(self):
        for identifier in ("example@.service", "example.target", "../bad.service", "-bad.service"):
            self.data["protected_resources"][0]["resource"]["identifier"] = identifier
            with self.assertRaises(ValueError):
                self.decode()

    def test_unknown_capability(self):
        self.data["capabilities"].append("execute")
        with self.assertRaises(ValueError):
            self.decode()

    def test_self_dependency(self):
        dep = self.data["additional_dependencies"][0]
        dep["required"] = dep["dependent"]
        with self.assertRaises(ValueError):
            self.decode()

    def test_nullable_not_wildcard(self):
        self.data["distribution"]["versions"] = ["*"]
        with self.assertRaises(ValueError):
            self.decode()

    def test_size_limit(self):
        with self.assertRaises(ValueError):
            decode_contract(b" " * (MAX_BYTES + 1))

    def test_reference_not_executable(self):
        self.data["references"] = ["file:///tmp/example"]
        with self.assertRaises(ValueError):
            self.decode()

    def test_control_characters(self):
        self.data["protected_resources"][0]["reason"] = "bad\nreason"
        with self.assertRaises(ValueError):
            self.decode()

    def test_v2_revision(self):
        from datetime import date
        self.data = json.loads(EXAMPLE.with_name("example-v2.json").read_text())
        c = self.decode()
        self.assertEqual(c.schema_version, 2)
        self.assertEqual(c.revision, 1)
        self.assertEqual(c.reviewed_on, date(2026, 1, 1))
        self.assertEqual(c.builds, ("rolling",))

    def test_v1_legacy_metadata(self):
        c = self.decode()
        self.assertEqual(c.schema_version, 1)
        self.assertIsNone(c.revision)
        self.assertIsNone(c.builds)

    def test_v2_invalid_revision(self):
        self.data = json.loads(EXAMPLE.with_name("example-v2.json").read_text())
        for value in (0, -1, True, 1.0, "1", 2147483648):
            self.data["revision"] = value
            with self.assertRaises(ValueError):
                self.decode()

    def test_v2_invalid_date(self):
        self.data = json.loads(EXAMPLE.with_name("example-v2.json").read_text())
        for value in ("2026-02-30", "20260101", None):
            self.data["reviewed_on"] = value
            with self.assertRaises(ValueError):
                self.decode()

    def test_v2_provenance_required(self):
        self.data = json.loads(EXAMPLE.with_name("example-v2.json").read_text())
        self.data["provenance"] = []
        with self.assertRaises(ValueError):
            self.decode()

    def test_v2_build_matching(self):
        from central_de_coisinhas.contract_store import compatibility
        from central_de_coisinhas.environment import Distribution, Environment
        self.data = json.loads(EXAMPLE.with_name("example-v2.json").read_text())
        for build in ("rolling", None, "other"):
            env = Environment(Distribution("example", (), None, None, build),
                              (), None, True, True, (), ())
            result = compatibility(self.decode(), env)
            self.assertEqual(result.compatible, build == "rolling")
            self.assertFalse(result.safe_for_mutation)
