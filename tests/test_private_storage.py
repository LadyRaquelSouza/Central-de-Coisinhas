import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from central_de_coisinhas.private_storage import private_dir_fd, read_private, atomic_replace
from central_de_coisinhas.registry import Registry, update_registry, read_registry
from central_de_coisinhas.core import Resource, Scope


class PrivateStorageTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = self.root / "private"

    def test_relative_and_parent_rejected(self):
        for path in (Path("relative"), self.root / ".." / "private"):
            with self.assertRaises(ValueError):
                with private_dir_fd(path, create=True):
                    pass

    def test_symlink_component_rejected(self):
        self.directory.mkdir(mode=0o700)
        link = self.root / "link"
        link.symlink_to(self.directory, target_is_directory=True)
        with self.assertRaises(OSError):
            with private_dir_fd(link / "new", create=True):
                pass
        self.assertFalse((self.directory / "new").exists())

    def test_pinned_directory_not_redirected(self):
        moved = self.root / "moved"
        with private_dir_fd(self.directory, create=True) as fd:
            self.directory.rename(moved)
            self.directory.mkdir(mode=0o700)
            atomic_replace(fd, "sample", b"original")
            self.assertEqual(read_private(fd, "sample", 100), b"original")
        self.assertFalse((self.directory / "sample").exists())
        self.assertEqual((moved / "sample").read_bytes(), b"original")

    def test_registry_transaction_pins_directory(self):
        resource = Resource("systemd", Scope.USER, "example.service")
        path = self.directory / "registry.json"
        moved = self.root / "moved"
        def transform(registry):
            self.directory.rename(moved)
            self.directory.mkdir(mode=0o700)
            return registry.register(resource)
        update_registry(path, transform)
        self.assertEqual(read_registry(path), Registry())
        self.assertEqual(read_registry(moved / path.name), Registry().register(resource))

    def test_file_symlink_rejected(self):
        with private_dir_fd(self.directory, create=True) as fd:
            atomic_replace(fd, "original", b"data")
            os.symlink("original", "link", dir_fd=fd)
            with self.assertRaises(OSError):
                read_private(fd, "link", 100)

    def test_file_hardlink_rejected(self):
        with private_dir_fd(self.directory, create=True) as fd:
            atomic_replace(fd, "original", b"data")
            os.link("original", "second", src_dir_fd=fd, dst_dir_fd=fd)
            with self.assertRaises(PermissionError):
                read_private(fd, "original", 100)

    def test_unsafe_component_rejected(self):
        with private_dir_fd(self.directory, create=True) as fd:
            with self.assertRaises(ValueError):
                atomic_replace(fd, "../outside", b"data")
        self.assertFalse((self.root / "outside").exists())
