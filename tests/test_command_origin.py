import os
import stat
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from central_de_coisinhas.command_origin import command_path, prepare


def trusted(path):
    return SimpleNamespace(st_uid=0, st_mode=(
        stat.S_IFREG | 0o755 if path.endswith("/busctl") else stat.S_IFDIR | 0o755))


class CommandOriginTests(unittest.TestCase):
    def test_fixed_path(self):
        with patch("central_de_coisinhas.command_origin.os.lstat", side_effect=trusted):
            self.assertEqual(command_path("busctl"), "/usr/bin/busctl")

    def test_reject_untrusted_components(self):
        for path, uid, mode in (("/usr", 1000, stat.S_IFDIR | 0o755),
                                ("/usr/bin", 0, stat.S_IFDIR | 0o775),
                                ("/usr/bin/busctl", 0, stat.S_IFLNK | 0o777),
                                ("/usr/bin/busctl", 0, stat.S_IFREG | 0o4755),
                                ("/usr/bin/busctl", 0, stat.S_IFREG | 0o644)):
            def inspect(component):
                return SimpleNamespace(st_uid=uid, st_mode=mode) if component == path else trusted(component)
            with self.subTest(path=path, mode=mode), patch("central_de_coisinhas.command_origin.os.lstat", side_effect=inspect):
                with self.assertRaises(PermissionError):
                    command_path("busctl")

    def test_environment_is_allowlisted(self):
        with (patch.dict(os.environ, {"PATH": "/tmp", "LD_PRELOAD": "bad", "DBUS_SESSION_BUS_ADDRESS": "bad", "XDG_RUNTIME_DIR": "/tmp"}, clear=True),
              patch("central_de_coisinhas.command_origin.os.lstat", side_effect=trusted)):
            argv, env = prepare(("busctl", "--user"))
        self.assertEqual(argv, ("/usr/bin/busctl", "--user"))
        self.assertEqual(env["PATH"], "/usr/bin")
        self.assertEqual(env["XDG_RUNTIME_DIR"], "/run/user/"+str(os.getuid()))
        self.assertNotIn("LD_PRELOAD", env)
        self.assertNotIn("DBUS_SESSION_BUS_ADDRESS", env)

    def test_invalid_commands(self):
        for argv in ((), ["busctl"], ("sh",), ("/usr/bin/busctl",), ("busctl", "bad\x00")):
            with self.assertRaises(ValueError):
                prepare(argv)
