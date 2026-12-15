import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from central_de_coisinhas.core import Resource, Scope, Runtime
from central_de_coisinhas.profiles import Desired, Profile, capture
from central_de_coisinhas.document_store import DocumentStore, document_directory


class DocumentStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.profiles = DocumentStore({}, self.home, "profile")
        self.snapshots = DocumentStore({}, self.home, "snapshot")
        self.profile = Profile("example", ())
        self.snapshot = capture("example", ())

    def test_paths(self):
        self.assertEqual(self.profiles.directory, self.home / ".config/central-de-coisinhas/profiles")
        self.assertEqual(self.snapshots.directory, self.home / ".local/state/central-de-coisinhas/snapshots")
        self.assertEqual(document_directory({"XDG_CONFIG_HOME": "relative"}, self.home, "profile"), self.profiles.directory)
        self.assertEqual(document_directory({"XDG_STATE_HOME": "/example"}, self.home, "snapshot"), Path("/example/central-de-coisinhas/snapshots"))

    def test_missing_read_does_not_create(self):
        self.assertEqual(self.profiles.names(), ())
        with self.assertRaises(FileNotFoundError):
            self.profiles.load("example")
        self.assertFalse(self.profiles.directory.exists())

    def test_round_trip_and_modes(self):
        for store, document in ((self.profiles, self.profile), (self.snapshots, self.snapshot)):
            store.save(document)
            self.assertEqual(store.load("example"), document)
            self.assertEqual(store.names(), ("example",))
            self.assertEqual(store.directory.stat().st_mode & 0o777, 0o700)
            self.assertEqual(store.directory.parent.stat().st_mode & 0o777, 0o700)
            self.assertEqual((store.directory / "example.json").stat().st_mode & 0o777, 0o600)

    def test_create_only(self):
        for store, document in ((self.profiles, self.profile), (self.snapshots, self.snapshot)):
            store.save(document)
            with self.assertRaises(FileExistsError):
                store.save(document)
            self.assertEqual(store.load("example"), document)
            self.assertEqual({p.name for p in store.directory.iterdir()},
                             {"example.json", ".documents.lock"} if store.kind == "profile" else {"example.json"})

    def test_explicit_profile_replacement(self):
        self.profiles.save(self.profile)
        updated = Profile("example", (Desired(Resource("systemd", Scope.USER, "example.service"), Runtime.ACTIVE),))
        self.profiles.save(updated, replace=True)
        self.assertEqual(self.profiles.load("example"), updated)

    def test_snapshot_replacement_forbidden(self):
        self.snapshots.save(self.snapshot)
        with self.assertRaises(ValueError):
            self.snapshots.save(self.snapshot, replace=True)

    def test_replace_missing_refused(self):
        with self.assertRaises(FileNotFoundError):
            self.profiles.save(self.profile, replace=True)

    def test_invalid_kind_and_name(self):
        with self.assertRaises(ValueError):
            self.profiles.save(self.snapshot)
        with self.assertRaises(ValueError):
            self.profiles.load("../example")

    def test_corrupt_file_preserved(self):
        self.profiles.save(self.profile)
        path = self.profiles.directory / "example.json"
        path.write_text("broken")
        with self.assertRaises(ValueError):
            self.profiles.save(self.profile, replace=True)
        self.assertEqual(path.read_text(), "broken")

    def test_mismatched_name(self):
        self.profiles.save(self.profile)
        (self.profiles.directory / "example.json").rename(self.profiles.directory / "other.json")
        with self.assertRaises(ValueError):
            self.profiles.load("other")

    def test_insecure_permissions(self):
        self.profiles.save(self.profile)
        path = self.profiles.directory / "example.json"
        path.chmod(0o644)
        with self.assertRaises(PermissionError):
            self.profiles.load("example")

    def test_symlink_refused(self):
        self.profiles.save(self.profile)
        path = self.profiles.directory / "example.json"
        target = self.home / "target"
        path.rename(target)
        path.symlink_to(target)
        with self.assertRaises(OSError):
            self.profiles.load("example")
        with self.assertRaises(OSError):
            self.profiles.save(self.profile, replace=True)

    def test_parent_permissions(self):
        self.profiles.save(self.profile)
        self.profiles.directory.parent.chmod(0o755)
        with self.assertRaises(PermissionError):
            self.profiles.load("example")

    def test_profile_contention(self):
        from central_de_coisinhas.storage_lock import writer_lock
        self.profiles.save(self.profile)
        with writer_lock(self.profiles.directory, ".documents.lock"):
            with self.assertRaises(BlockingIOError):
                self.profiles.save(self.profile, replace=True)

    def test_stale_profile(self):
        self.profiles.save(self.profile)
        updated = Profile("example", (Desired(Resource("systemd", Scope.USER, "example.service"), Runtime.ACTIVE),))
        self.profiles.save(updated, replace=True, expected=self.profile)
        with self.assertRaises(ValueError):
            self.profiles.save(self.profile, replace=True, expected=self.profile)
        self.assertEqual(self.profiles.load("example"), updated)

    def test_symlink_ancestor_rejected_before_creation(self):
        target = self.home / "target"
        target.mkdir()
        (self.home / ".config").symlink_to(target, target_is_directory=True)
        with self.assertRaises(OSError):
            self.profiles.save(self.profile)
        self.assertEqual(list(target.iterdir()), [])

    def test_shared_writable_ancestor_rejected(self):
        config = self.home / ".config"
        config.mkdir()
        config.chmod(0o777)
        with self.assertRaises(PermissionError):
            self.profiles.save(self.profile)
        self.assertEqual(list(config.iterdir()), [])

    def test_listing_validates_entries_without_reopening_by_path(self):
        self.profiles.save(self.profile)
        with patch.object(self.profiles, "load", side_effect=AssertionError("reopened")):
            self.assertEqual(self.profiles.names(), ("example",))
        (self.profiles.directory / "example.json").write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.profiles.names()

    def test_profile_comparison_uses_same_descriptor_as_publication(self):
        from central_de_coisinhas import document_store
        self.profiles.save(self.profile)
        updated = Profile("example", (Desired(Resource("systemd", Scope.USER, "example.service"), Runtime.ACTIVE),))
        with (patch.object(self.profiles, "_load_at", wraps=self.profiles._load_at) as read,
              patch.object(document_store, "atomic_replace", wraps=document_store.atomic_replace) as write):
            self.profiles.save(updated, replace=True, expected=self.profile)
            self.assertEqual(read.call_args.args[0], write.call_args.args[0])
            self.assertEqual(read.call_args.args[1], "example")
        self.assertEqual(self.profiles.load("example"), updated)

    def test_snapshot_create_refuses_nonprivate_parent(self):
        self.snapshots.directory.parent.mkdir(parents=True, mode=0o755)
        self.snapshots.directory.parent.chmod(0o755)
        with self.assertRaises(PermissionError):
            self.snapshots.save(self.snapshot)
        self.assertFalse(self.snapshots.directory.exists())
