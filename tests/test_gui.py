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

    def test_resource_query_runs_off_gui_thread(self):
        from PySide6.QtCore import QThread
        from PySide6.QtTest import QTest
        from central_de_coisinhas.core import Resource, Scope
        window = gui.create_window()
        page = window.resource_page
        calls = []
        def observe(resource):
            calls.append((resource, QThread.currentThread() != self.app.thread()))
            return "synthetic result"
        page.backend.observe = observe
        try:
            page.identifier.setText("example.service")
            page.query_button.click()
            for _ in range(200):
                if not window.tasks.busy:
                    break
                QTest.qWait(10)
            self.assertFalse(window.tasks.busy)
            self.assertEqual(calls, [(Resource("systemd", Scope.USER, "example.service"), True)])
            self.assertEqual(page.output.toPlainText(), "synthetic result")
            page.adapter.setCurrentIndex(1)
            self.assertFalse(page.scope.isEnabled())
        finally:
            if window.tasks.busy:
                window.tasks.task.wait()
                self.app.processEvents()
            window.close()

    def test_protected_registration_backend(self):
        import tempfile
        from pathlib import Path
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope
        with tempfile.TemporaryDirectory() as tmp:
            backend = ResourceBackend({}, Path(tmp))
            resource = Resource("systemd", Scope.USER, "example.service")
            backend.register(resource)
            self.assertTrue(backend.registry().policy_for(resource).protected)
            self.assertFalse(backend.registry().policy_for(resource).allowed)
            with self.assertRaises(ValueError):
                backend.register(resource)
