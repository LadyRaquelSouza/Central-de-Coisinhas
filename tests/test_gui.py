import contextlib
import io
import os
import unittest
from unittest.mock import patch
from central_de_coisinhas import gui


class GuiContractTests(unittest.TestCase):
    def test_help_without_qt(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as exc:
            gui.main(["--help"])
        self.assertEqual(exc.exception.code, 0)

    def test_missing_optional_dependency(self):
        with patch.dict("sys.modules", {"PySide6": None}), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(gui.main([]), 1)

    def test_navigation_contract(self):
        self.assertEqual(len(gui.PAGES), 5)
        self.assertEqual(gui.THEMES, ("light", "dark", "native"))


class QtSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        try:
            from PySide6.QtWidgets import QApplication
        except ImportError:
            if os.environ.get("REQUIRE_QT_TESTS") == "1":
                raise
            raise unittest.SkipTest("Optional Qt dependency not installed")
        cls.app = QApplication.instance() or QApplication([])

    def test_window_navigation_and_theme(self):
        from PySide6.QtGui import QPalette
        original = QPalette(self.app.palette())
        with patch("subprocess.Popen", side_effect=AssertionError("No service queries")):
            window = gui.create_window()
            try:
                self.assertEqual(window.theme_selector.currentData(), "dark")
                self.assertEqual(window.pages.count(), 5)
                window.navigation.setCurrentRow(3)
                self.assertEqual(window.pages.currentIndex(), 3)
                window.theme_selector.setCurrentIndex(1)
                self.assertEqual(self.app.palette().color(QPalette.ColorRole.Window).name(), "#161122")
                window.theme_selector.setCurrentIndex(0)
                self.assertEqual(self.app.palette().color(QPalette.ColorRole.Window).name(), "#f8f3fc")
                window.theme_selector.setCurrentIndex(2)
                self.assertEqual(self.app.palette(), original)
            finally:
                window.close()
                self.app.setPalette(original)
