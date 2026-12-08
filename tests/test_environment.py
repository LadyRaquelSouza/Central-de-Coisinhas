import tempfile
import unittest
from pathlib import Path
from central_de_coisinhas.environment import parse_release, read_release, detect
from central_de_coisinhas.systemd import CommandResult


class EnvironmentTests(unittest.TestCase):
    def test_rolling_release(self):
        d = parse_release('ID=garuda\nID_LIKE="arch"\n')
        self.assertEqual(d.identifier, "garuda")
        self.assertEqual(d.family, ("arch",))
        self.assertIsNone(d.version)

    def test_no_execution_or_private_fields(self):
        d = parse_release('ID=example\nPRETTY_NAME="$(touch /tmp/example)"\nHOME_URL="https://example.invalid"')
        self.assertEqual(d.identifier, "example")
        self.assertFalse(hasattr(d, "pretty_name"))

    def test_invalid_release(self):
        for raw in ('ID=example\nID=other', 'ID="$(whoami)"', 'ID=example\nVERSION_ID="bad value"', 'ID=example\nID_LIKE="arch arch"', 'ID=example\n' + 'x'*65536):
            with self.assertRaises(ValueError):
                parse_release(raw)

    def test_precedence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"etc").mkdir()
            (root/"usr/lib").mkdir(parents=True)
            (root/"usr/lib/os-release").write_text("ID=example")
            self.assertEqual(read_release(root).identifier, "example")
            (root/"etc/os-release").write_text("ID=garuda")
            self.assertEqual(read_release(root).identifier, "garuda")
            (root/"etc/os-release").write_text("invalid")
            with self.assertRaises(ValueError):
                read_release(root)

    def test_independent_capabilities(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"etc").mkdir()
            (root/"etc/os-release").write_text("ID=garuda")
            calls = []
            def runner(argv):
                calls.append(argv)
                return CommandResult(0, "257\n") if "--system" in argv else CommandResult(1, "")
            report = detect(root, {"XDG_CURRENT_DESKTOP": "KDE:private-name", "XDG_SESSION_TYPE": "wayland"}, runner, lambda name: name == "pacman")
            self.assertTrue(report.reference_platform)
            self.assertFalse(report.systemd_user)
            self.assertTrue(report.systemd_system)
            self.assertEqual(report.desktops, ("kde",))
            self.assertEqual(report.package_tools, ("pacman",))
            self.assertFalse(report.safe_for_mutation)
            self.assertEqual(len(calls), 3)
            self.assertTrue(all("show" in argv for argv in calls[:2]))
            self.assertEqual(calls[2], ("pacman", "-Q", "--", "garuda-dr460nized"))

    def test_unknown_platform(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = detect(Path(tmp), {}, lambda argv: CommandResult(0, ""), lambda name: None)
            self.assertIsNone(report.distribution)
            self.assertFalse(report.reference_platform)
            self.assertFalse(report.systemd_system)
            self.assertFalse(report.safe_for_mutation)
            self.assertIn("distribution-unavailable", report.issues)

    def test_family_does_not_imply_garuda(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"etc").mkdir()
            (root/"etc/os-release").write_text('ID=example\nID_LIKE="garuda arch"')
            report = detect(root, {}, lambda argv: CommandResult(0, "257"), lambda name: None)
            self.assertFalse(report.reference_platform)

    def test_build_distinct_from_version(self):
        d = parse_release('ID=garuda\nID_LIKE=arch\nBUILD_ID=rolling\n')
        self.assertEqual(d.build, "rolling")
        self.assertIsNone(d.version)
        self.assertIsNone(d.variant)

    def test_invalid_build(self):
        with self.assertRaises(ValueError):
            parse_release('ID=garuda\nBUILD_ID="invalid value"')

    def test_edition_evidence_is_not_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"etc").mkdir()
            (root/"etc/os-release").write_text("ID=garuda\nBUILD_ID=rolling")
            def runner(argv):
                return CommandResult(0, "garuda-dr460nized 1.0-1\n" if argv[0] == "pacman" else "257")
            report = detect(root, {}, runner, lambda name: name == "pacman")
            self.assertEqual(report.edition_evidence, ("garuda-dr460nized",))
            self.assertIsNone(report.distribution.variant)
            self.assertFalse(report.safe_for_mutation)

    def test_invalid_edition_response(self):
        from central_de_coisinhas.environment import Distribution, garuda_edition_evidence
        d = Distribution("garuda", (), None, None)
        for result in (CommandResult(1, ""), CommandResult(0, "other 1.0"),
                       CommandResult(0, "garuda-dr460nized 1.0\nprivate 2.0")):
            self.assertEqual(garuda_edition_evidence(d, ("pacman",), lambda argv: result), ())
