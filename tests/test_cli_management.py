import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from central_de_coisinhas.cli import main
from central_de_coisinhas.core import Resource, Scope, Observation, Runtime, Startup
from central_de_coisinhas.registry import read_registry, registry_path


class ManagementTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        home = patch("pathlib.Path.home", return_value=self.home)
        env = patch.dict("os.environ", {}, clear=True)
        home.start()
        env.start()
        self.addCleanup(home.stop)
        self.addCleanup(env.stop)

    def call(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = main(list(args))
        return code, json.loads(out.getvalue()) if out.getvalue() else None

    def register(self):
        return self.call("register", "example.service")

    def test_registration_protected(self):
        self.assertEqual(self.register()[0], 0)
        registry = read_registry(registry_path({}, self.home))
        self.assertTrue(registry.entries[0].policy.protected)
        self.assertFalse(registry.entries[0].policy.allowed)

    def test_duplicate_registration(self):
        self.register()
        self.assertEqual(self.register()[0], 1)

    def test_profile_requires_registration(self):
        self.assertEqual(self.call("profile-create", "example", "example.service", "--runtime", "active")[0], 1)

    def test_profile_create_show_list(self):
        self.register()
        self.assertEqual(self.call("profile-create", "example", "example.service", "--runtime", "active")[0], 0)
        self.assertEqual(self.call("profile-list"), (0, ["example"]))
        self.assertEqual(self.call("profile-show", "example")[1]["entries"][0]["runtime"], "active")

    def test_profile_no_implicit_replace(self):
        self.register()
        args = ("profile-create", "example", "example.service", "--runtime", "active")
        self.assertEqual(self.call(*args)[0], 0)
        self.assertEqual(self.call(*args)[0], 1)
        self.assertEqual(self.call(*args, "--replace")[0], 0)

    def test_profile_plan_fails_closed(self):
        self.register()
        self.call("profile-create", "example", "example.service", "--runtime", "active")
        code, data = self.call("profile-plan", "example")
        self.assertEqual(code, 1)
        self.assertFalse(data["permitted"])
        self.assertEqual(data["groups"], [])

    def test_snapshot_capture(self):
        self.register()
        resource = Resource("systemd", Scope.USER, "example.service")
        with patch("central_de_coisinhas.cli_management.SystemdObserver") as observer:
            observer.return_value.observe.return_value = Observation(resource, Runtime.ACTIVE, Startup.DISABLED, frozenset())
            self.assertEqual(self.call("snapshot-capture", "example")[0], 0)
            self.assertEqual(self.call("snapshot-capture", "example")[0], 1)
        self.assertEqual(self.call("snapshot-list"), (0, ["example"]))
        self.assertEqual(self.call("snapshot-show", "example")[1]["entries"][0]["runtime"], "active")
        self.assertFalse(self.call("snapshot-plan", "example")[1]["permitted"])

    def test_empty_capture_refused(self):
        self.assertEqual(self.call("snapshot-capture", "example")[0], 1)

    def test_xdg_registration_no_capture(self):
        self.assertEqual(self.call("register", "example.desktop", "--adapter", "xdg")[0], 0)
        self.assertEqual(self.call("snapshot-capture", "example")[0], 1)

    def test_permissive_registry_does_not_authorize_saved_documents(self):
        from central_de_coisinhas.core import Action, Policy
        from central_de_coisinhas.registry import Registry, Registration, write_registry
        resource = Resource("systemd", Scope.SYSTEM, "dbus.service")
        write_registry(registry_path({}, self.home),
                       Registry((Registration(resource, Policy(frozenset(Action), False)),)))
        self.assertEqual(self.call("profile-create", "example", "dbus.service",
                                   "--scope", "system", "--runtime", "inactive")[0], 0)
        with patch("central_de_coisinhas.cli_management.SystemdObserver") as observer:
            observer.return_value.observe.return_value = Observation(
                resource, Runtime.ACTIVE, Startup.ENABLED, frozenset(Action))
            self.assertEqual(self.call("snapshot-capture", "example")[0], 0)
        for command in ("profile-plan", "snapshot-plan"):
            code, data = self.call(command, "example")
            self.assertEqual(code, 1)
            self.assertFalse(data["permitted"])
            self.assertEqual(data["groups"], [])
            self.assertIn("executor-not-available", data["reason"])
