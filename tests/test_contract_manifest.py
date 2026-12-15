import json
import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from central_de_coisinhas.contract_manifest import (
    Manifest, encode, decode, signing_payload, matches_contract, DOMAIN, MAX_BYTES)
from central_de_coisinhas.contract_trust import identify

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
M = Manifest(identify(RAW), "test-signer", date(2026, 12, 14))


class ManifestTests(unittest.TestCase):
    def test_round_trip(self):
        self.assertEqual(decode(encode(M)), M)
        self.assertEqual(encode(decode(encode(M))), encode(M))

    def test_exact_payload(self):
        self.assertEqual(signing_payload(encode(M)), DOMAIN + encode(M))
        self.assertTrue(DOMAIN.endswith(b"\x00"))

    def test_exact_contract(self):
        self.assertTrue(matches_contract(encode(M), RAW))
        self.assertFalse(matches_contract(encode(M), RAW + b" "))

    def test_changed_revision(self):
        changed = replace(M, artifact=replace(M.artifact, revision=M.artifact.revision + 1))
        self.assertFalse(matches_contract(encode(changed), RAW))

    def test_signer_bound(self):
        self.assertNotEqual(signing_payload(encode(M)), signing_payload(encode(replace(M, signer_id="other"))))

    def test_date_bound(self):
        self.assertNotEqual(signing_payload(encode(M)), signing_payload(encode(replace(M, issued_on=date(2026, 12, 13)))))

    def test_noncanonical(self):
        for raw in (encode(M) + b"\n", json.dumps(json.loads(encode(M))).encode()):
            with self.assertRaises(ValueError):
                decode(raw)

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            decode(b'{"manifest_version":1,' + encode(M)[1:])

    def test_invalid_fields(self):
        for key, value in (("manifest_version", True), ("manifest_version", 2),
                           ("purpose", "other"), ("revision", True), ("sha256", "bad"),
                           ("issued_on", "2026-02-30"), ("extra", 1)):
            data = json.loads(encode(M))
            data[key] = value
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                decode(json.dumps(data, sort_keys=True, separators=(",", ":")).encode())

    def test_missing_field(self):
        data = json.loads(encode(M))
        del data["signer_id"]
        with self.assertRaises(ValueError):
            decode(json.dumps(data).encode())

    def test_size_encoding(self):
        for raw in (b"", b"x" * (MAX_BYTES + 1), b"\xff", "not bytes"):
            with self.assertRaises(ValueError):
                decode(raw)

    def test_invalid_payload_rejected(self):
        with self.assertRaises(ValueError):
            signing_payload(b"{}")
