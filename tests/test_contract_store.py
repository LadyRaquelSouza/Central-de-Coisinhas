import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from central_de_coisinhas.private_storage import private_dir_fd
from central_de_coisinhas.contract_store import ContractStore, inspect, compatibility
from central_de_coisinhas.environment import Distribution, Environment

RAW = (Path(__file__).resolve().parents[1] / "contracts/example.json").read_bytes()


def environment(identifier="example", version=None, variant=None, user=True, system=True, issues=()):
    return Environment(Distribution(identifier, (), version, variant), (), None, user, system, (), issues)


class ContractStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = ContractStore({}, Path(self.tmp.name))
        self.review = inspect(RAW)

    def import_example(self):
        return self.store.import_confirmed(RAW, self.review, confirmed=True)

    def test_compatible_never_authorizes(self):
        result = compatibility(self.review.contract, environment())
        self.assertTrue(result.compatible)
        self.assertFalse(result.safe_for_mutation)

    def test_exact_matching(self):
        for env in (environment("garuda"), environment(version="1"), environment(variant="kde"),
                    environment(user=False), environment(system=False), environment(issues=("gap",))):
            self.assertFalse(compatibility(self.review.contract, env).compatible)

    def test_review_required(self):
        with self.assertRaises(ValueError):
            self.store.import_confirmed(RAW, self.review)
        self.assertEqual(self.store.names(), ())

    def test_changed_bytes_rejected(self):
        with self.assertRaises(ValueError):
            self.store.import_confirmed(RAW + b" ", self.review, confirmed=True)

    def test_private_roundtrip(self):
        self.import_example()
        self.assertEqual(self.store.names(), ("example-linux",))
        self.assertEqual(self.store.load("example-linux"), self.review)
        self.assertEqual(self.store.directory.stat().st_mode & 0o777, 0o700)
        self.assertEqual(self.store.path("example-linux").stat().st_mode & 0o777, 0o600)

    def test_no_overwrite(self):
        self.import_example()
        with self.assertRaises(FileExistsError):
            self.import_example()
        self.assertEqual(self.store.load("example-linux"), self.review)

    def test_selection_requires_confirmation_and_digest(self):
        self.import_example()
        with self.assertRaises(ValueError):
            self.store.select("example-linux", environment(), reviewed_digest=self.review.digest)
        with self.assertRaises(ValueError):
            self.store.select("example-linux", environment(), reviewed_digest="wrong", confirmed=True)
        self.assertEqual(self.store.select("example-linux", environment(),
            reviewed_digest=self.review.digest, confirmed=True), self.review)

    def test_incompatible_selection(self):
        self.import_example()
        with self.assertRaises(ValueError):
            self.store.select("example-linux", environment("garuda"),
                              reviewed_digest=self.review.digest, confirmed=True)

    def test_unsafe_permissions(self):
        self.import_example()
        self.store.path("example-linux").chmod(0o644)
        with self.assertRaises(PermissionError):
            self.store.load("example-linux")

    def test_symlink_rejected(self):
        self.import_example()
        target = self.store.path("example-linux")
        target.rename(target.with_suffix(".bak"))
        target.symlink_to(target.with_suffix(".bak"))
        with self.assertRaises(OSError):
            self.store.load("example-linux")

    def test_identity_mismatch(self):
        self.import_example()
        target = self.store.path("example-linux")
        target.rename(self.store.path("other"))
        with self.assertRaises(ValueError):
            self.store.load("other")

    def test_path_traversal(self):
        with self.assertRaises(ValueError):
            self.store.load("../example")


    def test_listing_validates_open_directory_without_reopening(self):
        self.import_example()
        observed = []
        original = self.store._load_from
        def check(directory, contract_id):
            observed.append(os.fstat(directory).st_ino)
            return original(directory, contract_id)
        with (patch.object(self.store, "_load_from", side_effect=check),
              patch("central_de_coisinhas.contract_store.private_dir_fd", wraps=private_dir_fd) as open_dir):
            self.assertEqual(self.store.names(), ("example-linux",))
            open_dir.assert_called_once_with(self.store.directory, private_parent=True)
        self.assertEqual(observed, [self.store.directory.stat().st_ino])

    def test_listing_does_not_treat_missing_entry_as_empty_store(self):
        self.import_example()
        with patch.object(self.store, "_load_from", side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                self.store.names()

    def test_store_rejects_parent_without_private_permissions(self):
        self.import_example()
        self.store.directory.parent.chmod(0o755)
        for read in (self.store.names, lambda: self.store.load("example-linux")):
            with self.assertRaises(PermissionError):
                read()
        with self.assertRaises(PermissionError):
            self.import_example()
