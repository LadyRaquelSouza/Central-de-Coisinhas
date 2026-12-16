import unittest
from datetime import date, timedelta
from dataclasses import replace
from hashlib import sha256
from central_de_coisinhas.contract_signature import Anchor
from central_de_coisinhas.key_lifecycle import KeyValidity, review

TODAY = date(2026, 12, 15)
A = Anchor("example", b"a"*32, ("garuda",))
R = KeyValidity(A.signer_id, sha256(A.public_key).hexdigest(), TODAY, TODAY+timedelta(days=2))


class KeyLifecycleTests(unittest.TestCase):
    def test_half_open_interval(self):
        for offset, eligible in ((-1, False), (0, True), (1, True), (2, False)):
            result = review((A,), (R,), today=TODAY+timedelta(days=offset))
            self.assertEqual(result.eligible, eligible)
            self.assertFalse(result.safe_for_mutation)
            self.assertIn("key-lifecycle-provenance-unverified", result.issues)

    def test_revocation_overrides_validity(self):
        result = review((A,), (replace(R, revoked=True),), today=TODAY)
        self.assertFalse(result.eligible)
        self.assertIn("key-revoked", result.issues)

    def test_key_substitution(self):
        result = review((replace(A, public_key=b"b"*32),), (R,), today=TODAY)
        self.assertFalse(result.eligible)
        self.assertIn("key-lifecycle-fingerprint-mismatch", result.issues)

    def test_missing_or_extra_records(self):
        for anchors, records in (((), ()), ((A,), ()), ((), (R,)),
                                 ((A,), (R, replace(R, signer_id="other", key_sha256="b"*64)))):
            self.assertFalse(review(anchors, records, today=TODAY).eligible)

    def test_duplicate_records(self):
        for records in ((R,R), (R,replace(R,signer_id="other"))):
            with self.assertRaises(ValueError):
                review((A,), records, today=TODAY)

    def test_invalid_values(self):
        for changes in ({"revoked": 1}, {"valid_until": TODAY}, {"valid_from": True},
                        {"key_sha256": "bad"}):
            with self.assertRaises(ValueError):
                replace(R, **changes)
