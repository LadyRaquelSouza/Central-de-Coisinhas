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

    def test_multiresource_profile_backend(self):
        import tempfile
        from pathlib import Path
        from central_de_coisinhas.gui_documents import DocumentBackend
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope, Runtime, Startup
        from central_de_coisinhas.profiles import Desired
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            resources = ResourceBackend({}, home)
            backend = DocumentBackend({}, home)
            a = Resource("systemd", Scope.USER, "example-a.service")
            b = Resource("systemd", Scope.SYSTEM, "example-b.socket")
            resources.register(a)
            entries = (Desired(a, Runtime.INACTIVE), Desired(b, startup=Startup.DISABLED))
            with self.assertRaises(ValueError):
                backend.save_profile("example", entries)
            resources.register(b)
            backend.save_profile("example", entries)
            self.assertEqual(backend.store("profile").load("example").entries, entries)
            with self.assertRaises(FileExistsError):
                backend.save_profile("example", entries)
            backend.save_profile("example", entries[:1], True)
            self.assertEqual(backend.store("profile").load("example").entries, entries[:1])

    def test_snapshot_backend(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import Mock
        from central_de_coisinhas.gui_documents import DocumentBackend
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope, Runtime, Startup, Observation
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            resource = Resource("systemd", Scope.USER, "example.service")
            resources = ResourceBackend({}, home)
            observer = Mock()
            observer.observe.return_value = Observation(resource, Runtime.UNAVAILABLE, Startup.UNAVAILABLE, frozenset())
            backend = DocumentBackend({}, home, observer)
            with self.assertRaises(ValueError):
                backend.snapshot("empty")
            resources.register(resource)
            backend.snapshot("example")
            self.assertEqual(backend.store("snapshot").load("example").observations, (observer.observe.return_value,))
            with self.assertRaises(FileExistsError):
                backend.snapshot("example")

    def test_profile_draft_controls(self):
        window = gui.create_window()
        try:
            page = window.profile_page
            page.identifier.setText("example.service")
            page.runtime.setCurrentIndex(2)
            page.add_entry()
            page.add_entry()
            self.assertEqual(len(page.entries), 1)
            self.assertEqual(page.draft.count(), 1)
            page.draft.setCurrentRow(0)
            page.remove_entry()
            self.assertEqual(page.entries, [])
            self.assertEqual(window.snapshot_page.kind, "snapshot")
        finally:
            window.close()
