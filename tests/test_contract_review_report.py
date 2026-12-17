import unittest
from datetime import date
from hashlib import sha256
from pathlib import Path
from central_de_coisinhas.contract_review_report import build_report, MAX_EVIDENCE_BYTES

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 17)
ENTRY = ("https://example.org/source", "Declared test claim", b"test evidence")


class IntegratedReportTests(unittest.TestCase):
    def test_missing_inputs(self):
        report = build_report(RAW, today=TODAY)
        self.assertIsNone(report.comparison)
        self.assertIn("baseline-not-reviewed", report.issues)
        self.assertIn("evidence-unavailable", report.issues)
        self.assertFalse(report.safe_for_mutation)

    def test_comparison_binding(self):
        report = build_report(RAW + b" ", today=TODAY, baseline_raw=RAW)
        self.assertEqual(report.comparison.candidate, report.assessment.artifact)
        self.assertIn("same-revision-bytes-changed", report.issues)
        self.assertIn("baseline-provenance-unverified", report.issues)
        self.assertNotIn("baseline-not-reviewed", report.issues)

    def test_evidence_binding(self):
        report = build_report(RAW, today=TODAY, evidence=(ENTRY,))
        record = report.evidence[0]
        self.assertEqual(record.candidate, report.assessment.artifact)
        self.assertEqual(record.content_sha256, sha256(ENTRY[2]).hexdigest())
        self.assertFalse(record.authenticated)
        self.assertIn("evidence-claims-unverified", report.issues)
        self.assertFalse(report.safe_for_mutation)
        self.assertEqual(report, build_report(RAW, today=TODAY, evidence=(ENTRY,)))

    def test_changed_evidence(self):
        a = build_report(RAW, today=TODAY, evidence=(ENTRY,))
        b = build_report(RAW, today=TODAY, evidence=((ENTRY[0], ENTRY[1], b"other"),))
        self.assertNotEqual(a.evidence, b.evidence)

    def test_reject_invalid_evidence(self):
        for entries in ([ENTRY], (ENTRY, ENTRY), (("file:///tmp/a", "claim", b"x"),),
                        ((ENTRY[0], "", b"x"),), ((ENTRY[0], "claim", b""),),
                        ((ENTRY[0], "claim", b"x"*(MAX_EVIDENCE_BYTES+1)),)):
            with self.subTest(kind=type(entries)), self.assertRaises(ValueError):
                build_report(RAW, today=TODAY, evidence=entries)

    def test_invalid_baseline(self):
        for baseline in (b"{}", bytearray(RAW)):
            with self.assertRaises(ValueError):
                build_report(RAW, today=TODAY, baseline_raw=baseline)

    def test_conflicting_claims_not_resolved(self):
        report = build_report(RAW, today=TODAY, evidence=(
            ENTRY, (ENTRY[0], "Opposite claim", ENTRY[2])))
        self.assertEqual(len(report.evidence), 2)
        self.assertIn("evidence-conflicts-not-assessed", report.issues)
        self.assertFalse(report.safe_for_mutation)
