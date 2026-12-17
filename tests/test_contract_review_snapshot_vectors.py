import json
import unittest
from datetime import date
from unittest.mock import patch
from central_de_coisinhas.contract_review_snapshot import snapshot

RAW = b'{"schema_version":2,"contract_id":"test","distribution":{"id":"test","versions":[null],"variants":[null],"builds":[null]},"capabilities":[],"protected_resources":[],"additional_dependencies":[],"native_packages":[],"references":[],"revision":1,"reviewed_on":"2026-12-17","provenance":[{"url":"https://example.org/a","revision":"test"}]}'
TODAY = date(2026, 12, 17)
EXPECTED = b'{"anchors":[],"evaluator":"review-e3.4d2-v1","reference_date":"2026-12-17","report":{"assessment":{"artifact":{"contract_id":"test","revision":1,"schema_version":2,"sha256":"bd5d3651fc66af4441ff3ab34dc1da1ee59ed4705a2a187407636c729b162ba6"},"issues":["baseline-not-reviewed","evidence-not-reviewed","anchor-provenance-unverified","review-and-selection-unverified","reference-time-unverified","operational-trust-unestablished","manifest-unavailable","signature-unavailable"],"manifest_matches":null,"manifest_sha256":null,"signature_valid":null},"comparison":null,"evidence":[],"issues":["baseline-not-reviewed","evidence-not-reviewed","anchor-provenance-unverified","review-and-selection-unverified","reference-time-unverified","operational-trust-unestablished","manifest-unavailable","signature-unavailable","evidence-unavailable"]},"safe_for_mutation":false,"schema":1,"signature_sha256":null}'


class SnapshotVectors(unittest.TestCase):
    def test_fixed_unsigned_vector(self):
        result = snapshot(RAW, today=TODAY)
        self.assertEqual(result.canonical, EXPECTED)
        self.assertEqual(result.sha256, "624dc2e5d7d8fb02d24e3706efc779683b75ac1550d612f9308f9d318ee1f677")

    def test_resource_and_dependency_projection(self):
        data = json.loads(RAW)
        resource = {"scope": "user", "identifier": "a.service"}
        required = {"scope": "system", "identifier": "b.service"}
        data["protected_resources"] = [{"resource": resource, "reason": "proteção"}]
        data["additional_dependencies"] = [{"dependent": resource, "required": required, "reason": "dependency"}]
        candidate = json.dumps(data).encode()
        result = snapshot(candidate, today=TODAY, baseline_raw=RAW)
        changes = json.loads(result.canonical)["report"]["comparison"]["changes"]
        by_field = {c["field"]: c for c in changes}
        self.assertEqual(by_field["protections"]["after"],
                         {"resource": dict(resource, adapter="systemd"), "reason": "proteção"})
        self.assertEqual(by_field["dependencies"]["after"],
                         {"dependent": dict(resource, adapter="systemd"),
                          "required": dict(required, adapter="systemd"), "reason": "dependency"})
        self.assertIn("proteção".encode(), result.canonical)

    def test_output_limit(self):
        with patch("central_de_coisinhas.contract_review_snapshot.MAX_SNAPSHOT_BYTES", len(EXPECTED)):
            self.assertEqual(snapshot(RAW, today=TODAY).canonical, EXPECTED)
        with patch("central_de_coisinhas.contract_review_snapshot.MAX_SNAPSHOT_BYTES", len(EXPECTED)-1):
            with self.assertRaises(ValueError):
                snapshot(RAW, today=TODAY)

    def test_evaluator_version_changes_binding(self):
        with patch("central_de_coisinhas.contract_review_snapshot.EVALUATOR", "test-next"):
            self.assertNotEqual(snapshot(RAW, today=TODAY).sha256,
                                "624dc2e5d7d8fb02d24e3706efc779683b75ac1550d612f9308f9d318ee1f677")
