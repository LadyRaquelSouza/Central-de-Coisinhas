import json
import unittest
from pathlib import Path
from central_de_coisinhas.contract_review_diff import compare

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()


def modified(edit):
    data = json.loads(RAW)
    edit(data)
    return json.dumps(data).encode()


class ComparisonTests(unittest.TestCase):
    def test_format_only(self):
        result = compare(RAW, RAW + b" ")
        self.assertEqual(result.changes, ())
        self.assertIn("same-revision-bytes-changed", result.issues)
        self.assertFalse(result.safe_for_mutation)

    def test_identical(self):
        result = compare(RAW, RAW)
        self.assertEqual(result.changes, ())
        self.assertIn("baseline-provenance-unverified", result.issues)
        self.assertEqual(result, compare(RAW, RAW))

    def test_scope_expansion(self):
        result = compare(RAW, modified(lambda d: d["distribution"]["versions"].append("test-version")))
        self.assertIn("scope-expanded:versions", result.issues)

    def test_protection_removed(self):
        def edit(d):
            d["protected_resources"] = []
        baseline = modified(lambda d: d.update(protected_resources=[
            {"resource": {"scope": "user", "identifier": "test.service",
                          **({"adapter": "systemd"} if d["schema_version"] == 3 else {})},
             "reason": "test protection"}]))
        result = compare(baseline, modified(edit))
        self.assertIn("protections-removed", result.issues)
        self.assertTrue(any(c.field == "protections" and c.kind == "removed"
                            for c in result.changes))

    def test_identity_mismatch(self):
        with self.assertRaises(ValueError):
            compare(RAW, modified(lambda d: d.update(contract_id="different-test")))

    def test_revision_regression(self):
        baseline = modified(lambda d: d.update(revision=2))
        candidate = modified(lambda d: d.update(revision=1))
        self.assertIn("revision-regression", compare(baseline, candidate).issues)

    def test_malformed(self):
        with self.assertRaises(ValueError):
            compare(b"{}", RAW)
