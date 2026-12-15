import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from central_de_coisinhas.contract_signature import Anchor, verify
from central_de_coisinhas.contract_manifest import Manifest, encode, signing_payload
from central_de_coisinhas.contract_trust import identify

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 14)


class SignatureTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.anchor = Anchor("test-signer", self.key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw), ("garuda",))
        self.manifest = encode(Manifest(identify(RAW), self.anchor.signer_id, TODAY))
        self.signature = self.key.sign(signing_payload(self.manifest))

    def check(self, raw=RAW, manifest=None, signature=None, anchors=None):
        result = verify(raw, self.manifest if manifest is None else manifest,
                        self.signature if signature is None else signature,
                        (self.anchor,) if anchors is None else anchors, today=TODAY)
        self.assertFalse(result.safe_for_mutation)
        return result

    def test_valid_signature_not_authority(self):
        result = self.check()
        self.assertTrue(result.signature_valid)
        self.assertTrue(result.artifact_matches)
        self.assertIn("anchor-provenance-unverified", result.issues)

    def test_changed_contract(self):
        result = self.check(raw=RAW + b" ")
        self.assertTrue(result.signature_valid)
        self.assertFalse(result.artifact_matches)

    def test_changed_manifest(self):
        changed = encode(Manifest(identify(RAW), self.anchor.signer_id, date(2026, 12, 13)))
        self.assertFalse(self.check(manifest=changed).signature_valid)

    def test_changed_signature(self):
        self.assertFalse(self.check(signature=bytes([self.signature[0] ^ 1]) + self.signature[1:]).signature_valid)

    def test_unknown_signer(self):
        self.assertIn("signer-unknown", self.check(anchors=()).issues)

    def test_wrong_scope(self):
        result = self.check(anchors=(replace(self.anchor, contract_ids=("other",)),))
        self.assertFalse(result.signature_valid)
        self.assertIn("signer-outside-scope", result.issues)

    def test_wrong_key(self):
        other = Ed25519PrivateKey.generate().public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)
        self.assertFalse(self.check(anchors=(replace(self.anchor, public_key=other),)).signature_valid)

    def test_future_issuance(self):
        raw = encode(Manifest(identify(RAW), self.anchor.signer_id, date(2026, 12, 15)))
        result = self.check(manifest=raw, signature=self.key.sign(signing_payload(raw)))
        self.assertTrue(result.signature_valid)
        self.assertIn("issuance-date-future", result.issues)

    def test_duplicate_anchors(self):
        with self.assertRaises(ValueError):
            self.check(anchors=(self.anchor, self.anchor))

    def test_invalid_length(self):
        with self.assertRaises(ValueError):
            self.check(signature=b"short")

    def test_backend_missing(self):
        with patch.dict("sys.modules", {"cryptography.hazmat.primitives.asymmetric.ed25519": None}):
            result = self.check()
        self.assertFalse(result.signature_valid)
        self.assertIn("crypto-backend-unavailable", result.issues)

    def test_invalid_anchor(self):
        with self.assertRaises(ValueError):
            Anchor("test", b"short", ("garuda",))
