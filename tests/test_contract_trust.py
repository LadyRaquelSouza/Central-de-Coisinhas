import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from central_de_coisinhas.contract_trust import Artifact, ReviewRecord, identify, review

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 14)


class ContractTrustTests(unittest.TestCase):
    def test_exact_match_is_not_trust(self):
        artifact = identify(RAW)
        result = review(RAW, artifact, ReviewRecord(artifact, TODAY), today=TODAY)
        self.assertTrue(result.integrity_matches)
        self.assertTrue(result.review_matches)
        self.assertFalse(result.authenticated)
        self.assertFalse(result.safe_for_mutation)

    def test_byte_change(self):
        artifact = identify(RAW)
        result = review(RAW + b" ", artifact, ReviewRecord(artifact, TODAY), today=TODAY)
        self.assertFalse(result.integrity_matches)
        self.assertFalse(result.review_matches)

    def test_revision_mismatch(self):
        artifact = replace(identify(RAW), revision=3)
        self.assertFalse(review(RAW, artifact, today=TODAY).integrity_matches)

    def test_id_mismatch(self):
        artifact = replace(identify(RAW), contract_id="other")
        self.assertFalse(review(RAW, artifact, today=TODAY).integrity_matches)

    def test_missing_review(self):
        result = review(RAW, identify(RAW), today=TODAY)
        self.assertFalse(result.review_matches)
        self.assertIn("review-binding-unavailable", result.issues)

    def test_future_review(self):
        artifact = identify(RAW)
        result = review(RAW, artifact, ReviewRecord(artifact, date(2026, 12, 15)), today=TODAY)
        self.assertFalse(result.review_matches)
        self.assertIn("review-date-future", result.issues)

    def test_wrong_review_artifact(self):
        artifact = identify(RAW)
        record = ReviewRecord(identify(RAW + b" "), TODAY)
        self.assertFalse(review(RAW, artifact, record, today=TODAY).review_matches)

    def test_invalid_digest(self):
        with self.assertRaises(ValueError):
            Artifact("garuda", 2, 2, "bad")

    def test_legacy_schema(self):
        with self.assertRaises(ValueError):
            Artifact("garuda", 1, 1, "a" * 64)

    def test_invalid_revision(self):
        with self.assertRaises(ValueError):
            Artifact("garuda", True, 2, "a" * 64)
