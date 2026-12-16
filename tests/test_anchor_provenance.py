import unittest
from datetime import date, timedelta
from hashlib import sha256
from dataclasses import replace
from central_de_coisinhas.contract_signature import Anchor
from central_de_coisinhas.anchor_provenance import AnchorReference, review

TODAY = date(2026, 12, 15)
A = Anchor("example", b"a"*32, ("garuda",))
R = AnchorReference(A.signer_id, sha256(A.public_key).hexdigest(), A.contract_ids, TODAY)


class AnchorProvenanceTests(unittest.TestCase):
    def test_match_is_not_trust(self):
        result = review((A,), (R,), today=TODAY)
        self.assertTrue(result.matches)
        self.assertFalse(result.safe_for_mutation)
        self.assertIn("anchor-provenance-unverified", result.issues)

    def test_substitution(self):
        result = review((replace(A, public_key=b"b"*32),), (R,), today=TODAY)
        self.assertFalse(result.matches)
        self.assertIn("anchor-fingerprint-mismatch", result.issues)

    def test_scope_expansion(self):
        result = review((replace(A, contract_ids=("garuda", "garuda-kde")),), (R,), today=TODAY)
        self.assertFalse(result.matches)
        self.assertIn("anchor-scope-mismatch", result.issues)

    def test_missing_and_extra_references(self):
        for anchors, refs in (((), ()), ((A,), ()), ((), (R,)),
                              ((A,), (R, replace(R, signer_id="other", key_sha256="b"*64)))):
            self.assertFalse(review(anchors, refs, today=TODAY).matches)

    def test_future_reference(self):
        self.assertIn("anchor-reference-date-future",
                      review((A,), (replace(R, reviewed_on=TODAY+timedelta(days=1)),), today=TODAY).issues)

    def test_duplicate_keys_and_signers(self):
        for anchors, refs in (((A, A), (R,)), ((A,), (R, R)),
                              ((A, replace(A, signer_id="other")), (R,)),
                              ((A,), (R, replace(R, signer_id="other")))):
            with self.assertRaises(ValueError):
                review(anchors, refs, today=TODAY)

    def test_invalid_reference(self):
        for changes in ({"key_sha256": "bad"}, {"contract_ids": ("garuda", "garuda")},
                        {"reviewed_on": True}, {"contract_ids": ()}):
            with self.assertRaises(ValueError):
                replace(R, **changes)
