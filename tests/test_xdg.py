import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from central_de_coisinhas.xdg import Eligibility, config_roots, discover, valid_id


class XdgTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.user = self.home / "user"
        self.system = self.home / "system"
        self.roots = (self.user, self.system)

    def write(self, root, text, name="example.desktop"):
        directory = root / "autostart"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / name).write_text(text, encoding="utf-8")

    def standard(self, extra=""):
        return "[Desktop Entry]\nType=Application\nName=Example\nExec=example\n" + extra

    def entry(self, desktops=("KDE",), executable=Mock(return_value="/fake/example")):
        return discover(self.roots, desktops, executable).entries[0]

    def test_defaults_and_relative_values(self):
        self.assertEqual(config_roots({}, self.home), (self.home / ".config", Path("/etc/xdg")))
        self.assertEqual(config_roots({"XDG_CONFIG_HOME": "relative", "XDG_CONFIG_DIRS": "relative:/etc/xdg:/etc/xdg"}, self.home),
                         (self.home / ".config", Path("/etc/xdg")))

    def test_hidden_override_wins(self):
        self.write(self.system, self.standard())
        self.write(self.user, "[Desktop Entry]\nHidden=true\n")
        result = self.entry()
        self.assertTrue(result.user_override)
        self.assertIs(result.eligibility, Eligibility.HIDDEN)

    def test_system_entry_and_desktop_filter(self):
        self.write(self.system, self.standard("OnlyShowIn=KDE;\n"))
        self.assertFalse(self.entry().user_override)
        self.assertIs(self.entry().eligibility, Eligibility.ELIGIBLE)
        self.assertIs(self.entry(("GNOME",)).eligibility, Eligibility.DESKTOP_EXCLUDED)
        self.assertIs(self.entry(()).eligibility, Eligibility.UNKNOWN)

    def test_not_show_in(self):
        self.write(self.system, self.standard("NotShowIn=KDE;\n"))
        self.assertIs(self.entry().eligibility, Eligibility.DESKTOP_EXCLUDED)

    def test_try_exec(self):
        self.write(self.system, self.standard("TryExec=example\n"))
        checker = Mock(return_value=None)
        self.assertIs(self.entry(executable=checker).eligibility, Eligibility.EXECUTABLE_MISSING)
        checker.assert_called_once_with("example")

    def test_unsupported_conditions(self):
        self.write(self.system, self.standard("AutostartCondition=example\n"))
        self.assertIs(self.entry().eligibility, Eligibility.UNKNOWN)

    def test_invalid_override_does_not_fall_back(self):
        self.write(self.system, self.standard())
        self.write(self.user, "broken")
        self.assertIs(self.entry().eligibility, Eligibility.UNKNOWN)

    def test_missing_exec(self):
        self.write(self.system, "[Desktop Entry]\nType=Application\n")
        self.assertIs(self.entry().eligibility, Eligibility.UNKNOWN)

    def test_duplicates_and_conflicting_filters(self):
        for extra in ("Exec=other\n", "OnlyShowIn=KDE;\nNotShowIn=KDE;\n"):
            self.write(self.system, self.standard(extra))
            self.assertIs(self.entry().eligibility, Eligibility.UNKNOWN)

    def test_missing_directories(self):
        result = discover(self.roots)
        self.assertTrue(result.complete)
        self.assertEqual(result.entries, ())

    def test_unreadable_directory(self):
        with patch("pathlib.Path.iterdir", side_effect=PermissionError):
            self.assertFalse(discover(self.roots).complete)

    def test_id_validation(self):
        self.assertTrue(valid_id("org.example.App.desktop"))
        for value in ("../example.desktop", "-example.desktop", "x.desktop/other"):
            self.assertFalse(valid_id(value))

    def test_no_execution_or_writes(self):
        self.write(self.system, self.standard())
        path = self.system / "autostart" / "example.desktop"
        before = path.read_bytes()
        with patch("subprocess.Popen", side_effect=AssertionError("No execution")):
            self.assertIs(self.entry().eligibility, Eligibility.ELIGIBLE)
        self.assertEqual(path.read_bytes(), before)

    def test_fifo_does_not_block_or_fall_back(self):
        import os
        self.write(self.system, self.standard())
        directory = self.user / "autostart"
        directory.mkdir(parents=True)
        os.mkfifo(directory / "example.desktop")
        result = discover(self.roots)
        self.assertFalse(result.complete)
        self.assertEqual(len(result.entries), 1)
        self.assertTrue(result.entries[0].user_override)
        self.assertIs(result.entries[0].eligibility, Eligibility.UNKNOWN)

    def test_symlink_is_unknown(self):
        self.write(self.system, self.standard())
        directory = self.user / "autostart"
        directory.mkdir(parents=True)
        (directory / "example.desktop").symlink_to(self.system / "autostart/example.desktop")
        result = discover(self.roots)
        self.assertFalse(result.complete)
        self.assertIs(result.entries[0].eligibility, Eligibility.UNKNOWN)

    def test_oversize_is_unknown(self):
        from central_de_coisinhas.xdg import MAX_ENTRY_BYTES
        self.write(self.user, self.standard() + "#" * MAX_ENTRY_BYTES)
        result = discover(self.roots)
        self.assertFalse(result.complete)
        self.assertIs(result.entries[0].eligibility, Eligibility.UNKNOWN)

    def test_directory_limit_stops_lower_priority(self):
        self.write(self.user, self.standard(), "one.desktop")
        self.write(self.user, self.standard(), "two.desktop")
        self.write(self.system, self.standard())
        with patch("central_de_coisinhas.xdg.MAX_DIRECTORY_ENTRIES", 1):
            result = discover(self.roots)
        self.assertFalse(result.complete)
        self.assertEqual(result.entries, ())

    def test_root_limit(self):
        self.write(self.system, self.standard())
        with patch("central_de_coisinhas.xdg.MAX_ROOTS", 1):
            result = discover(self.roots)
        self.assertFalse(result.complete)
        self.assertEqual(result.entries, ())

    def test_malformed_marks_incomplete(self):
        self.write(self.user, "broken")
        self.assertFalse(discover(self.roots).complete)
