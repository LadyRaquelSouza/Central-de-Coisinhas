import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from central_de_coisinhas.storage_lock import writer_lock
from central_de_coisinhas.registry import Registry, read_registry, write_registry, update_registry
from central_de_coisinhas.policy_edit import save
from central_de_coisinhas.core import Resource, Scope, Policy, Action
from central_de_coisinhas.contract_selection import SelectionStore

A = Resource("systemd", Scope.USER, "a.service")
B = Resource("systemd", Scope.USER, "b.service")


class StorageLockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / "private"
        self.path = self.directory / "registry.json"

    def test_contended_registry_refuses_write(self):
        with writer_lock(self.directory, ".registry.lock"):
            with self.assertRaises(BlockingIOError):
                update_registry(self.path, lambda r: r.register(A))
            self.assertFalse(self.path.exists())
        update_registry(self.path, lambda r: r.register(A))
        self.assertEqual(read_registry(self.path), Registry().register(A))

    def test_successive_transactions_preserve_entries(self):
        update_registry(self.path, lambda r: r.register(A))
        update_registry(self.path, lambda r: r.register(B))
        self.assertEqual(read_registry(self.path), Registry().register(A).register(B))

    def test_stale_snapshot_rejected(self):
        old = read_registry(self.path)
        update_registry(self.path, lambda r: r.register(A))
        with self.assertRaises(ValueError):
            write_registry(self.path, old.register(B), expected=old)
        self.assertEqual(read_registry(self.path), old.register(A))

    def test_stale_policy_rejected_inside_transaction(self):
        update_registry(self.path, lambda r: r.register(A))
        allowed = Policy(frozenset((Action.STOP,)), False)
        save(self.path, A, allowed, expected=Policy())
        with self.assertRaises(ValueError):
            save(self.path, A, Policy(), expected=Policy())
        self.assertEqual(read_registry(self.path).policy_for(A), allowed)

    def test_lock_released_on_exception(self):
        with self.assertRaises(ValueError):
            with writer_lock(self.directory, ".registry.lock"):
                raise ValueError("synthetic failure")
        with writer_lock(self.directory, ".registry.lock"):
            pass

    def test_unsafe_permissions_rejected(self):
        with writer_lock(self.directory, ".registry.lock"):
            pass
        (self.directory / ".registry.lock").chmod(0o644)
        with self.assertRaises(PermissionError):
            update_registry(self.path, lambda r: r.register(A))

    def test_symlink_rejected(self):
        with writer_lock(self.directory, ".registry.lock"):
            pass
        lock = self.directory / ".registry.lock"
        lock.unlink()
        lock.symlink_to(self.path)
        with self.assertRaises(OSError):
            update_registry(self.path, lambda r: r.register(A))
        self.assertFalse(self.path.exists())

    def test_selection_writer_contention(self):
        store = SelectionStore({}, Path(self.tmp.name))
        with writer_lock(store.path.parent, ".selection.lock"):
            with self.assertRaises(BlockingIOError):
                store.select(None, (), today=None, confirmed=True)
            self.assertFalse(store.path.exists())
