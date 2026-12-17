import json
import unittest
from datetime import date
from hashlib import sha256
from pathlib import Path
from central_de_coisinhas.contract_review_snapshot import snapshot, DOMAIN, project
from central_de_coisinhas.contract_manifest import Manifest, encode
from central_de_coisinhas.contract_trust import identify
from central_de_coisinhas.contract_signature import Anchor

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 17)
ENTRY = ("https://example.org/a", "Claim", b"evidence")
MANIFEST = encode(Manifest(identify(RAW), "test-signer", TODAY))


class SnapshotTests(unittest.TestCase):
    def test_deterministic(self):
        a = snapshot(RAW, today=TODAY)
        self.assertEqual(a, snapshot(RAW, today=TODAY))
        self.assertEqual(a.sha256, sha256(DOMAIN + a.canonical).hexdigest())
        self.assertFalse(a.safe_for_mutation)
        self.assertFalse(json.loads(a.canonical)["safe_for_mutation"])

    def test_inputs_change_digest(self):
        base = snapshot(RAW, today=TODAY)
        for raw, kwargs in ((RAW+b" ", {}), (RAW, {"baseline_raw": RAW}),
                            (RAW, {"manifest_raw": MANIFEST}),
                            (RAW, {"evidence": (ENTRY,)})):
            self.assertNotEqual(base.sha256, snapshot(raw, today=TODAY, **kwargs).sha256)
        self.assertNotEqual(base.sha256, snapshot(RAW, today=date(2026, 12, 18)).sha256)

    def test_signature_and_anchor_scope(self):
        def make(sig, scope):
            return snapshot(RAW, today=TODAY, manifest_raw=MANIFEST,
                            signature=sig, anchors=(Anchor("test-signer", b"x"*32, scope),))
        scope = (identify(RAW).contract_id,)
        a = make(b"a"*64, scope)
        self.assertNotEqual(a.sha256, make(b"b"*64, scope).sha256)
        self.assertNotEqual(a.sha256, make(b"a"*64, ("other-contract",)).sha256)

    def test_evidence_order_and_bytes(self):
        other = ("https://example.org/b", "Other", b"other")
        def make(entries):
            return snapshot(RAW, today=TODAY, evidence=entries).sha256
        self.assertNotEqual(make((ENTRY, other)), make((other, ENTRY)))
        self.assertNotEqual(make((ENTRY,)), make(((ENTRY[0], ENTRY[1], b"changed"),)))

    def test_projection_rejects_unknown(self):
        for value in (object(), 1.5, {}, []):
            with self.assertRaises(ValueError):
                project(value)

    def test_empty_not_absent(self):
        for kwargs in ({"baseline_raw": b""}, {"manifest_raw": b""},
                       {"signature": b""}):
            with self.assertRaises(ValueError):
                snapshot(RAW, today=TODAY, **kwargs)
