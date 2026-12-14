import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from central_de_coisinhas.core import Resource, Scope, Action, Policy
from central_de_coisinhas.registry import Registry, Registration, read_registry, write_registry
from central_de_coisinhas.policy_edit import revise, save
from central_de_coisinhas.cli import build_parser
from central_de_coisinhas.cli_management import handle

R = Resource("systemd", Scope.USER, "example.service")
OTHER = Resource("systemd", Scope.SYSTEM, "example.service")
ALLOW = Policy(frozenset((Action.STOP,)), False)


class PolicyEditTests(unittest.TestCase):
    def test_exact_replacement(self):
        original = Registry((Registration(R), Registration(OTHER)))
        updated = revise(original, R, ALLOW)
        self.assertEqual(updated.policy_for(R), ALLOW)
        self.assertEqual(updated.policy_for(OTHER), Policy())
        self.assertEqual(original.policy_for(R), Policy())

    def test_reprotect(self):
        original = Registry((Registration(R, ALLOW),))
        self.assertEqual(revise(original, R, Policy()).policy_for(R), Policy())

    def test_missing_registration(self):
        with self.assertRaises(ValueError):
            revise(Registry(), R, ALLOW)

    def test_fundamental(self):
        resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        with self.assertRaises(ValueError):
            revise(Registry((Registration(resource),)), resource, ALLOW)

    def test_contradiction(self):
        registry = Registry((Registration(R),))
        for policy in (Policy(frozenset((Action.STOP,)), True), Policy(frozenset(), False)):
            with self.assertRaises(ValueError):
                revise(registry, R, policy)

    def test_xdg_action(self):
        resource = Resource("xdg", Scope.USER, "example.desktop")
        with self.assertRaises(ValueError):
            revise(Registry((Registration(resource),)), resource, ALLOW)

    def test_persistence(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "private" / "registry.json"
            write_registry(path, Registry((Registration(R),)))
            save(path, R, ALLOW)
            self.assertEqual(read_registry(path).policy_for(R), ALLOW)
            save(path, R, Policy())
            self.assertEqual(read_registry(path).policy_for(R), Policy())

    def test_cli(self):
        with TemporaryDirectory() as directory:
            home = Path(directory)
            parser = build_parser()
            emitted = []
            for argv in (["register", R.identifier],
                         ["policy-set", R.identifier, "--allow", "stop"]):
                self.assertEqual(handle(parser.parse_args(argv), {}, home, emitted.append), 0)
            self.assertFalse(emitted[-1]["safe_for_mutation"])
            self.assertEqual(emitted[-1]["allowed"], ["stop"])
            self.assertEqual(handle(parser.parse_args(
                ["policy-set", R.identifier, "--protect"]), {}, home, emitted.append), 0)
            self.assertTrue(emitted[-1]["protected"])

    def test_duplicate_cli_actions(self):
        args = build_parser().parse_args(["policy-set", R.identifier,
                                          "--allow", "stop", "--allow", "stop"])
        with TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                handle(args, {}, Path(directory), lambda value: None)
