import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from central_de_coisinhas.audit import collect, save_private, packages, main
from central_de_coisinhas.systemd import CommandResult


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "etc").mkdir()
        (self.root / "etc/os-release").write_text("ID=garuda")
        self.calls = []

    def runner(self, argv):
        self.calls.append(argv)
        if argv == ("pacman", "-Q", "--", "garuda-dr460nized"):
            return CommandResult(0, "garuda-dr460nized 1.0-1\n")
        if argv == ("pacman", "-Qq"):
            return CommandResult(0, "example-core\nexample-extra\n")
        if "list-unit-files" in argv:
            return CommandResult(0, "example.service enabled enabled\n")
        if "list-units" in argv:
            return CommandResult(0, "example.service loaded active running Example\n")
        return CommandResult(0, "257\n")

    def collect(self, **kwargs):
        return collect(root=self.root, home=self.root, environment={"XDG_CONFIG_DIRS": str(self.root / "etc")},
                       runner=self.runner, executable=lambda x: x if x == "pacman" else None, **kwargs)

    def test_minimal_default(self):
        result = self.collect()
        self.assertEqual(result["classification"], "private-local-audit")
        self.assertEqual(len(self.calls), 3)
        self.assertEqual(self.calls[2], ("pacman", "-Q", "--", "garuda-dr460nized"))
        self.assertEqual(result["environment"]["edition_evidence"], ("garuda-dr460nized",))
        self.assertNotIn("1.0-1", json.dumps(result))
        for key in ("installed_packages", "units", "autostart", "relations"):
            self.assertNotIn(key, result)

    def test_explicit_sections(self):
        directory = self.root / "etc/autostart"
        directory.mkdir()
        (directory / "example.desktop").write_text("[Desktop Entry]\nType=Application\nName=Private Name\nExec=/private/path\n")
        result = self.collect(include_packages=True, include_units=True, include_xdg=True)
        self.assertEqual(len(result["units"]), 2)
        self.assertEqual(result["installed_packages"], ["example-core", "example-extra"])
        self.assertEqual(result["autostart"][0]["identifier"], "example.desktop")
        raw = json.dumps(result)
        self.assertNotIn("Private Name", raw)
        self.assertNotIn("/private/path", raw)
        self.assertNotIn(str(self.root), raw)
        self.assertNotIn("native_packages", result)

    def test_invalid_package_rows(self):
        for output in ("bad package\n", "example\nexample\n"):
            with self.assertRaises(ValueError):
                packages(lambda argv: CommandResult(0, output))

    def test_relations_need_units(self):
        with self.assertRaises(ValueError):
            self.collect(selected=(("user", "example.service"),))
        self.assertEqual(self.calls, [])

    def test_private_save_and_no_overwrite(self):
        directory = self.root / "private"
        report = self.collect()
        path = save_private(report, directory)
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        self.assertEqual(json.loads(path.read_text())["classification"], "private-local-audit")
        with self.assertRaises(FileExistsError):
            save_private(report, directory)

    def test_consent_before_collection(self):
        with patch("central_de_coisinhas.audit.collect") as collect_mock:
            with self.assertRaises(SystemExit):
                main(["--private-dir", str(self.root / "private")])
            collect_mock.assert_not_called()
