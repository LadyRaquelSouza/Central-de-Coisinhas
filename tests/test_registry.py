import json
import tempfile
import unittest
from pathlib import Path
from central_de_coisinhas.core import Action, Policy, Resource, Scope
from central_de_coisinhas.registry import (
    Registration, Registry, decode, encode, read_registry, registry_path, write_registry,
)


class RegistryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.path = registry_path({}, self.home)
        self.resource = Resource("systemd", Scope.USER, "example.service")

    def test_default_deny_and_explicit_registration(self):
        registry = Registry().register(self.resource)
        self.assertTrue(registry.policy_for(self.resource).protected)
        self.assertFalse(registry.policy_for(self.resource).allowed)
        self.assertTrue(registry.policy_for(Resource("systemd", Scope.SYSTEM, "example.service")).protected)
        with self.assertRaises(ValueError):
            registry.register(self.resource)

    def test_round_trip(self):
        registry = Registry((Registration(self.resource, Policy(frozenset({Action.START}), False)),))
        self.assertEqual(decode(encode(registry)), registry)

    def test_invalid_schema(self):
        for raw in (b'{"version":2,"entries":[]}', b'{"version":true,"entries":[]}',
                    b'{"version":1,"version":1,"entries":[]}', b'{"version":1,"entries":[],"extra":0}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                decode(raw)

    def test_duplicate_resources(self):
        item = Registration(self.resource)
        with self.assertRaises(ValueError):
            Registry((item, item))

    def test_invalid_adapter_and_actions(self):
        with self.assertRaises(ValueError):
            Registration(Resource("unknown", Scope.USER, "example"))
        with self.assertRaises(ValueError):
            Registration(Resource("xdg", Scope.USER, "example.desktop"), Policy(frozenset({Action.START}), False))

    def test_missing_does_not_create(self):
        self.assertEqual(read_registry(self.path), Registry())
        self.assertFalse(self.path.parent.exists())

    def test_private_atomic_round_trip(self):
        registry = Registry().register(self.resource)
        write_registry(self.path, registry)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.path.parent.stat().st_mode & 0o777, 0o700)
        self.assertEqual(read_registry(self.path), registry)
        write_registry(self.path, Registry())
        self.assertEqual(read_registry(self.path), Registry())
        self.assertEqual(set(self.path.parent.iterdir()), {self.path, self.path.parent / '.registry.lock'})
        self.assertEqual((self.path.parent / '.registry.lock').stat().st_mode & 0o777, 0o600)

    def test_refuse_insecure_file(self):
        write_registry(self.path, Registry())
        self.path.chmod(0o644)
        with self.assertRaises(PermissionError):
            read_registry(self.path)
        with self.assertRaises(PermissionError):
            write_registry(self.path, Registry())

    def test_refuse_symlink(self):
        write_registry(self.path, Registry())
        target = self.home / "target"
        self.path.rename(target)
        self.path.symlink_to(target)
        with self.assertRaises(OSError):
            read_registry(self.path)
        with self.assertRaises(OSError):
            write_registry(self.path, Registry())

    def test_refuse_corrupt_existing_file(self):
        write_registry(self.path, Registry())
        self.path.write_text("broken")
        with self.assertRaises(ValueError):
            write_registry(self.path, Registry())
        self.assertEqual(self.path.read_text(), "broken")

    def test_relative_xdg_fallback(self):
        self.assertEqual(registry_path({"XDG_CONFIG_HOME": "relative"}, self.home), self.path)

    def test_insecure_directory(self):
        write_registry(self.path, Registry())
        self.path.parent.chmod(0o755)
        with self.assertRaises(PermissionError):
            read_registry(self.path)

    def test_size_limit(self):
        with self.assertRaises(ValueError):
            decode(b" " * (1024 * 1024 + 1))
