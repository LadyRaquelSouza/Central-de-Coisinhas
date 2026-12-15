import unittest
from dataclasses import replace
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from central_de_coisinhas.contract_signature import Anchor
from central_de_coisinhas.contract_manifest import Manifest, encode, signing_payload
from central_de_coisinhas.contract_trust import identify
from central_de_coisinhas.contract_bundle import prepare, confirm
from central_de_coisinhas.bundle_store import BundleStore

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()
TODAY = date(2026, 12, 14)


class BundleTests(unittest.TestCase):
    def setUp(self):
        key = Ed25519PrivateKey.generate()
        anchor = Anchor("test-signer", key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw), ("garuda",))
        manifest = encode(Manifest(identify(RAW), anchor.signer_id, TODAY))
        self.parts = (RAW, manifest, key.sign(signing_payload(manifest)), (anchor,))
        self.record = prepare(*self.parts, today=TODAY)

    def test_confirmation(self):
        self.assertEqual(confirm(*self.parts, self.record, today=TODAY, confirmed=True), self.record)
        self.assertFalse(self.record.safe_for_mutation)

    def test_explicit_confirmation(self):
        with self.assertRaises(ValueError):
            confirm(*self.parts, self.record, today=TODAY)

    def test_changed_record(self):
        with self.assertRaises(ValueError):
            confirm(*self.parts, replace(self.record, key_sha256="a" * 64), today=TODAY, confirmed=True)

    def test_changed_bytes(self):
        with self.assertRaises(ValueError):
            prepare(RAW + b" ", *self.parts[1:], today=TODAY)

    def test_changed_signature(self):
        with self.assertRaises(ValueError):
            prepare(*self.parts[:2], b"\x00" * 64, self.parts[3], today=TODAY)

    def test_unknown_anchor(self):
        with self.assertRaises(ValueError):
            prepare(*self.parts[:3], (), today=TODAY)

    def test_changed_review_date(self):
        with self.assertRaises(ValueError):
            confirm(*self.parts, self.record, today=date(2026, 12, 15), confirmed=True)

    def test_store_roundtrip_and_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            self.assertEqual(store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True), self.record)
            self.assertEqual(store.load_reviewed("garuda", self.record.artifact.revision, self.parts[3], today=TODAY), self.record)
            path = store.path("garuda", self.record.artifact.revision)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True)
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(list(store.directory.iterdir()), [path])


    def test_store_requires_anchor_again(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True)
            with self.assertRaises(ValueError):
                store.load_reviewed("garuda", self.record.artifact.revision, (), today=TODAY)

    def test_store_no_confirmation_no_write(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            with self.assertRaises(ValueError):
                store.import_confirmed(*self.parts, self.record, today=TODAY)
            self.assertFalse(store.directory.exists())

    def test_store_unsafe_permissions(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True)
            store.path("garuda", self.record.artifact.revision).chmod(0o644)
            with self.assertRaises(PermissionError):
                store.load_reviewed("garuda", self.record.artifact.revision, self.parts[3], today=TODAY)

    def test_store_refuses_nonprivate_parent_before_creating_bundle_directory(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            store.directory.parent.mkdir(parents=True, mode=0o755)
            store.directory.parent.chmod(0o755)
            with self.assertRaises(PermissionError):
                store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True)
            self.assertFalse(store.directory.exists())

    def test_store_checks_parent_privacy_again_on_read(self):
        with TemporaryDirectory() as tmp:
            store = BundleStore({}, Path(tmp))
            store.import_confirmed(*self.parts, self.record, today=TODAY, confirmed=True)
            store.directory.parent.chmod(0o755)
            with self.assertRaises(PermissionError):
                store.load_reviewed("garuda", self.record.artifact.revision, self.parts[3], today=TODAY)
