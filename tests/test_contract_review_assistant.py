import unittest
from datetime import date
from pathlib import Path
from dataclasses import replace
from central_de_coisinhas.contract_review_assistant import assess
from central_de_coisinhas.contract_manifest import Manifest, encode
from central_de_coisinhas.contract_trust import identify
from central_de_coisinhas.contracts import MAX_BYTES

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 17)
M = Manifest(identify(RAW), "test-signer", TODAY)


class CandidateReportTests(unittest.TestCase):
    def test_unsigned_deterministic(self):
        report = assess(RAW, today=TODAY)
        self.assertEqual(report, assess(RAW, today=TODAY))
        self.assertEqual(report.artifact, identify(RAW))
        self.assertIsNone(report.signature_valid)
        self.assertIn("signature-unavailable", report.issues)
        self.assertFalse(report.safe_for_mutation)

    def test_manifest_binding(self):
        report = assess(RAW, today=TODAY, manifest_raw=encode(M))
        self.assertTrue(report.manifest_matches)
        self.assertIsNone(report.signature_valid)
        self.assertFalse(report.safe_for_mutation)

    def test_changed_bytes(self):
        report = assess(RAW + b" ", today=TODAY, manifest_raw=encode(M))
        self.assertFalse(report.manifest_matches)
        self.assertIn("artifact-mismatch", report.issues)

    def test_future_manifest(self):
        report = assess(RAW, today=TODAY,
                        manifest_raw=encode(replace(M, issued_on=date(2027, 1, 1))))
        self.assertIn("issuance-date-future", report.issues)

    def test_unknown_signer(self):
        report = assess(RAW, today=TODAY, manifest_raw=encode(M), signature=b"x"*64)
        self.assertFalse(report.signature_valid)
        self.assertIn("signer-unknown", report.issues)
        self.assertFalse(report.safe_for_mutation)

    def test_reject_bad_inputs(self):
        for raw in (b"", b"{}", b"x"*(MAX_BYTES+1), bytearray(RAW)):
            with self.subTest(kind=type(raw), length=len(raw)), self.assertRaises(ValueError):
                assess(raw, today=TODAY)
        for kwargs in ({"manifest_raw": b"{}"}, {"signature": b"x"*64},
                       {"manifest_raw": encode(M), "signature": b"x"},
                       {"anchors": (object(),)}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                assess(RAW, today=TODAY, **kwargs)
