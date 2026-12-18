import contextlib
import io
import os
import unittest
from unittest.mock import patch
from pathlib import Path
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
        self.assertEqual(tuple(p[0] for p in gui.PAGES),
                         ("Visão geral", "Recursos", "Perfis", "Snapshots", "Revisão", "Diagnósticos"))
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
                self.assertEqual(window.pages.count(), 6)
                self.assertEqual(window.navigation.count(), 6)
                window.navigation.setCurrentRow(4)
                self.assertIs(window.pages.currentWidget(), window.review_page)
                window.navigation.setCurrentRow(5)
                self.assertIs(window.pages.currentWidget(), window.diagnostics_page)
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

    def test_diagnostic_comparison(self):
        from central_de_coisinhas.metrics import Memory, Sample
        from central_de_coisinhas.gui_diagnostics import describe_comparison
        before = Sample(Memory(4096, 1024, 2048, 1024), (10,20,30,40,50,60,70,80), 10,20,4096,10,"synthetic")
        after = Sample(Memory(4096, 2048, 2048, 1024), (10,20,30,50,50,60,70,80), 10,20,4096,12,"synthetic")
        result = describe_comparison(before, after)
        self.assertIn("100.0%", result)
        self.assertIn("0.00 KiB/s", result)
        self.assertNotIn("synthetic", result)

    def test_diagnostic_reference_workflow(self):
        from PySide6.QtTest import QTest
        from central_de_coisinhas.metrics import Memory, Sample
        window = gui.create_window()
        page = window.diagnostics_page
        page.backend.sample = lambda: Sample(Memory(4096,1024,0,0), (1,2,3,4,5,6,7,8),0,0,4096,10,"synthetic")
        try:
            self.assertFalse(page.compare_button.isEnabled())
            page.reference()
            for _ in range(200):
                if not window.tasks.busy:
                    break
                QTest.qWait(10)
            self.assertFalse(window.tasks.busy)
            self.assertTrue(page.compare_button.isEnabled())
            self.assertIn("RAM disponível", page.output.toPlainText())
            page.clear_reference()
            self.assertIsNone(page.baseline)
            self.assertFalse(page.compare_button.isEnabled())
        finally:
            if window.tasks.busy:
                window.tasks.task.wait()
                self.app.processEvents()
            window.close()

    def test_diagnostic_unit_validation(self):
        window = gui.create_window()
        try:
            page = window.diagnostics_page
            page.identifier.setText("example.target")
            page.logs()
            self.assertFalse(window.tasks.busy)
            self.assertIn("inválido", page.status.text())
            self.assertEqual(page.lines.maximum(), 200)
        finally:
            window.close()

    def test_stop_assessment_workflow(self):
        from PySide6.QtCore import QThread
        from PySide6.QtTest import QTest
        from central_de_coisinhas.core import Resource, Scope
        window = gui.create_window()
        page = window.resource_page
        calls = []
        def assess(resource):
            calls.append((resource, QThread.currentThread() != self.app.thread()))
            return "Encerramento bloqueado: teste"
        page.backend.assess_stop = assess
        try:
            self.assertFalse(page.stop_button.isEnabled())
            page.identifier.setText("example.service")
            self.assertEqual(calls, [])
            page.assess_button.click()
            for _ in range(200):
                if not window.tasks.busy:
                    break
                QTest.qWait(10)
            self.assertFalse(window.tasks.busy)
            self.assertEqual(calls, [(Resource("systemd", Scope.USER, "example.service"), True)])
            self.assertIn("bloqueado", page.output.toPlainText())
            self.assertFalse(page.stop_button.isEnabled())
            page.identifier.setText("other.service")
            self.assertEqual(page.output.toPlainText(), "")
            self.assertFalse(page.stop_button.isEnabled())
            page.adapter.setCurrentIndex(1)
            self.assertFalse(page.assess_button.isEnabled())
            self.assertFalse(page.stop_button.isEnabled())
        finally:
            if window.tasks.busy:
                window.tasks.task.wait()
                self.app.processEvents()
            window.close()

    def test_stop_assessment_backend(self):
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope, Action
        from central_de_coisinhas.relation_graph import Node
        from central_de_coisinhas.source_coverage import Selection
        resource = Resource("systemd", Scope.USER, "example.service")
        target = Node(Scope.USER, "example.service")
        report = {"action": "stop", "identity_consistent": True, "target": {"scope": "user", "name": "example.service"},
                  "coverage": [{"source": "tcp", "status": "not-inspected"}],
                  "units": [], "issues": ["synthetic-gap"], "safe_for_mutation": True}
        with patch.object(ResourceBackend, "registry", return_value=__import__("central_de_coisinhas.registry", fromlist=["Registry"]).Registry()), patch("central_de_coisinhas.gui_resources.inspect_query") as query:
            with patch("central_de_coisinhas.gui_resources.summary", return_value=report):
                result = ResourceBackend().assess_stop(resource)
        query.assert_called_once_with(target, Action.STOP, Selection(units=(target,)))
        self.assertIn("Encerramento bloqueado", result)
        self.assertIn("não investigado", result)
        self.assertIn("não comprova ausência de risco", result)
        self.assertIn("synthetic-gap", result)

    def test_stop_assessment_invalid_selection(self):
        window = gui.create_window()
        try:
            page = window.resource_page
            page.backend.assess_stop = lambda *a: self.fail("Unexpected query")
            page.assess_stop()
            self.assertFalse(window.tasks.busy)
            self.assertFalse(page.stop_button.isEnabled())
            self.assertIn("válida", page.status.text())
        finally:
            window.close()

    def test_assessment_discards_changed_selection(self):
        window = gui.create_window()
        page = window.resource_page
        callbacks = []
        try:
            page.identifier.setText("example.service")
            with patch.object(window.tasks, "submit", side_effect=lambda op, cb: callbacks.append(cb) or True):
                page.assess_stop()
            page.identifier.setText("other.service")
            callbacks[0]("old assessment", "")
            self.assertEqual(page.output.toPlainText(), "")
            self.assertFalse(page.stop_button.isEnabled())
        finally:
            window.close()

    def test_policy_dialog_explicit_actions(self):
        from PySide6.QtWidgets import QDialogButtonBox, QMessageBox
        from central_de_coisinhas.gui_resources import PolicyDialog
        from central_de_coisinhas.core import Resource, Scope, Action, Policy
        resource = Resource("systemd", Scope.USER, "example.service")
        dialog = PolicyDialog(resource, Policy())
        try:
            self.assertTrue(dialog.protect.isChecked())
            self.assertFalse(dialog.actions[Action.STOP].isEnabled())
            dialog.protect.setChecked(False)
            self.assertFalse(dialog.buttons.button(QDialogButtonBox.StandardButton.Save).isEnabled())
            dialog.actions[Action.STOP].setChecked(True)
            self.assertEqual(dialog.policy(), Policy(frozenset((Action.STOP,)), False))
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
                dialog.confirm()
                self.assertEqual(dialog.result(), 0)
            with patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                dialog.confirm()
                self.assertEqual(dialog.result(), 1)
            dialog.protect.setChecked(True)
            self.assertEqual(dialog.policy(), Policy())
        finally:
            dialog.close()

    def test_policy_dialog_restricts_fundamental_and_xdg(self):
        from central_de_coisinhas.gui_resources import PolicyDialog
        from central_de_coisinhas.core import Resource, Scope, Action, Policy
        system = PolicyDialog(Resource("systemd", Scope.SYSTEM, "dbus.service"), Policy())
        xdg = PolicyDialog(Resource("xdg", Scope.USER, "example.desktop"), Policy())
        try:
            self.assertFalse(system.protect.isEnabled())
            self.assertEqual(system.policy(), Policy())
            self.assertEqual(set(xdg.actions), {Action.ENABLE, Action.DISABLE})
        finally:
            system.close()
            xdg.close()

    def test_policy_backend_stale_draft(self):
        import tempfile
        from pathlib import Path
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope, Action, Policy
        with tempfile.TemporaryDirectory() as tmp:
            backend = ResourceBackend({}, Path(tmp))
            resource = Resource("systemd", Scope.USER, "example.service")
            with self.assertRaises(ValueError):
                backend.load_policy(resource)
            backend.register(resource)
            original = backend.load_policy(resource)
            changed = Policy(frozenset((Action.STOP,)), False)
            backend.update_policy(resource, changed, original)
            with self.assertRaises(ValueError):
                backend.update_policy(resource, Policy(), original)
            self.assertEqual(backend.load_policy(resource), changed)

    def test_policy_load_discard_on_selection_change(self):
        from central_de_coisinhas.core import Policy
        window = gui.create_window()
        page = window.resource_page
        callbacks = []
        try:
            page.identifier.setText("example.service")
            with patch.object(window.tasks, "submit", side_effect=lambda op, cb: callbacks.append(cb) or True):
                page.edit_policy()
            page.identifier.setText("other.service")
            callbacks[0](Policy(), "")
            self.assertIsNone(page.pending_policy)
            self.assertFalse(page.stop_button.isEnabled())
        finally:
            window.close()

    def test_assessment_local_policy_label(self):
        from central_de_coisinhas.gui_resources import describe_assessment
        result = {"action": "stop", "identity_consistent": True, "target": {"scope": "user", "name": "example.service"},
                  "coverage": [], "units": [], "issues": [],
                  "local_policy": {"status": "local-intent-only", "locally_allowed": True}}
        text = describe_assessment(result)
        self.assertIn("intenção local favorável; sem autorização", text)
        self.assertIn("Encerramento bloqueado", text)


    def test_start_assessment_backend_and_action_binding(self):
        from central_de_coisinhas.gui_resources import ResourceBackend
        from central_de_coisinhas.core import Resource, Scope, Action
        from central_de_coisinhas.relation_graph import Node
        from central_de_coisinhas.source_coverage import Selection
        from central_de_coisinhas.registry import Registry
        resource = Resource("systemd", Scope.USER, "example.service")
        target = Node(Scope.USER, "example.service")
        report = {"action": "start", "identity_consistent": True,
                  "target": {"scope": "user", "name": "example.service"},
                  "coverage": [], "units": [], "issues": ["fixture-gap"],
                  "safe_for_mutation": True}
        with patch.object(ResourceBackend, "registry", return_value=Registry()), patch(
                "central_de_coisinhas.gui_resources.inspect_query") as query, patch(
                "central_de_coisinhas.gui_resources.summary", return_value=report):
            backend = ResourceBackend()
            result = backend.assess_start(resource)
            query.assert_called_once_with(target, Action.START, Selection(units=(target,)))
            self.assertIn("Inicialização bloqueada", result)
            self.assertIn("fixture-gap", result)
            with self.assertRaises(ValueError):
                backend.assess_stop(resource)
            query.reset_mock()
            with self.assertRaises(ValueError):
                backend.assess(resource, Action.RESTART)
            with self.assertRaises(ValueError):
                backend.assess_start(Resource("xdg", Scope.USER, "example.desktop"))
            query.assert_not_called()


    def test_start_assessment_controls_and_stale_results(self):
        from unittest.mock import Mock
        window = gui.create_window()
        page = window.resource_page
        callbacks = []
        page.backend.assess_start = Mock(return_value="Inicialização bloqueada")
        page.backend.assess_stop = Mock(return_value="Encerramento bloqueado")
        try:
            page.identifier.setText("example.service")
            self.assertFalse(page.start_button.isEnabled())
            with patch.object(window.tasks, "submit",
                              side_effect=lambda op, cb: callbacks.append((op, cb)) or True):
                page.assess_start_button.click()
                page.assess_button.click()
            self.assertEqual(len(callbacks), 2)
            callbacks[1][1](callbacks[1][0](), "")
            callbacks[0][1](callbacks[0][0](), "")
            self.assertEqual(page.output.toPlainText(), "Encerramento bloqueado")
            page.backend.assess_start.assert_called_once()
            page.backend.assess_stop.assert_called_once()
            page.identifier.setText("other.service")
            page.identifier.setText("example.service")
            callbacks[1][1]("stale", "")
            self.assertEqual(page.output.toPlainText(), "")
            page.adapter.setCurrentIndex(1)
            self.assertFalse(page.assess_start_button.isEnabled())
            self.assertFalse(page.assess_button.isEnabled())
            self.assertFalse(page.start_button.isEnabled())
            self.assertFalse(page.stop_button.isEnabled())
        finally:
            window.close()


REVIEW_RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()


class ReviewPageTests(unittest.TestCase):
    setUpClass = classmethod(QtSmokeTests.setUpClass.__func__)

    def setUp(self):
        from central_de_coisinhas.gui_review import ReviewPage
        from central_de_coisinhas.gui_tasks import TaskController
        self.tasks = TaskController()
        self.page = ReviewPage(self.tasks)
        self.page.reference_date.setText("2026-12-17")

    def tearDown(self):
        self.page.close()

    def test_render_and_clear(self):
        self.page.inspect_bytes(REVIEW_RAW)
        self.assertIsNotNone(self.page.reviewed)
        self.assertIn(self.page.reviewed.sha256, self.page.output.toPlainText())
        self.assertIn("operational-trust-unestablished", self.page.output.toPlainText())
        self.assertIn('"safe_for_mutation": false', self.page.output.toPlainText())
        self.page.clear_button.click()
        self.assertIsNone(self.page.reviewed)
        self.assertEqual(self.page.output.toPlainText(), "")

    def test_date_change_invalidates(self):
        self.page.inspect_bytes(REVIEW_RAW)
        self.page.reference_date.setText("2026-12-18")
        self.assertIsNone(self.page.reviewed)

    def test_invalid_candidate_clears_previous(self):
        self.page.inspect_bytes(REVIEW_RAW)
        self.page.inspect_bytes(b"{}")
        self.assertIsNone(self.page.reviewed)
        self.assertIn("inválidos", self.page.output.toPlainText())

    def test_capture_cancel_discards_result(self):
        from PySide6.QtTest import QTest
        from PySide6.QtCore import QThread
        from threading import Event
        gate = Event()
        calls = []
        def read(path, limit):
            calls.append(QThread.currentThread() != self.app.thread())
            gate.wait(2)
            return REVIEW_RAW
        try:
            with patch("central_de_coisinhas.gui_review.QFileDialog.getOpenFileName",
                       return_value=("candidate.json", "")), patch(
                           "central_de_coisinhas.gui_review.capture", side_effect=read):
                self.page.choose.click()
                self.assertTrue(self.tasks.busy)
                self.page.clear_button.click()
                gate.set()
                for _ in range(200):
                    if not self.tasks.busy:
                        break
                    QTest.qWait(10)
                self.assertFalse(self.tasks.busy)
                self.assertEqual(calls, [True])
                self.assertIsNone(self.page.reviewed)
                self.assertEqual(self.page.output.toPlainText(), "")
        finally:
            gate.set()
            if self.tasks.busy:
                self.tasks.task.wait()
                self.app.processEvents()

    def test_composite_baseline_parity(self):
        from datetime import date
        from central_de_coisinhas.contract_review_snapshot import snapshot
        self.page.inputs["baseline_raw"] = REVIEW_RAW
        self.page.inspect_bytes(REVIEW_RAW)
        self.assertEqual(self.page.reviewed, snapshot(
            REVIEW_RAW, today=date(2026, 12, 17), baseline_raw=REVIEW_RAW))
        self.page.clear_button.click()
        self.assertEqual(self.page.inputs, {})
        self.assertIsNone(self.page.reviewed)

    def test_optional_cancel_invalidates(self):
        self.page.inputs["baseline_raw"] = REVIEW_RAW
        self.page.inspect_bytes(REVIEW_RAW)
        with patch("central_de_coisinhas.gui_review.QFileDialog.getOpenFileName",
                   return_value=("", "")):
            self.page.optional_buttons[0].click()
        self.assertNotIn("baseline_raw", self.page.inputs)
        self.assertIsNone(self.page.reviewed)

    def test_signature_without_manifest_rejected(self):
        self.page.inputs["signature"] = b"x" * 64
        self.page.inspect_bytes(REVIEW_RAW)
        self.assertIsNone(self.page.reviewed)

    def test_evidence_capture_and_parity(self):
        from datetime import date
        from central_de_coisinhas.contract_review_snapshot import snapshot
        from PySide6.QtTest import QTest
        entry = ("https://example.org/a", "Claim", b"document")
        with patch("central_de_coisinhas.gui_review.QInputDialog.getText",
                   side_effect=[(entry[0], True), (entry[1], True)]), patch(
                       "central_de_coisinhas.gui_review.QFileDialog.getOpenFileName",
                       return_value=("evidence", "")), patch(
                           "central_de_coisinhas.gui_review.capture", return_value=entry[2]):
            self.page.add_evidence()
            for _ in range(200):
                if not self.tasks.busy:
                    break
                QTest.qWait(10)
        self.assertFalse(self.tasks.busy)
        self.assertEqual(self.page.inputs["evidence"], (entry,))
        self.page.inspect_bytes(REVIEW_RAW)
        self.assertEqual(self.page.reviewed, snapshot(
            REVIEW_RAW, today=date(2026, 12, 17), evidence=(entry,)))
        self.page.clear_button.click()
        self.assertEqual(self.page.inputs, {})

    def test_anchor_capture(self):
        from PySide6.QtTest import QTest
        from central_de_coisinhas.contract_signature import Anchor
        with patch("central_de_coisinhas.gui_review.QInputDialog.getText",
                   side_effect=[("test-signer", True), ("test-contract", True)]), patch(
                       "central_de_coisinhas.gui_review.QFileDialog.getOpenFileName",
                       return_value=("key", "")), patch(
                           "central_de_coisinhas.gui_review.capture", return_value=b"x"*32):
            self.page.add_anchor()
            for _ in range(200):
                if not self.tasks.busy:
                    break
                QTest.qWait(10)
        self.assertFalse(self.tasks.busy)
        self.assertEqual(self.page.inputs["anchors"],
                         (Anchor("test-signer", b"x"*32, ("test-contract",)),))
        self.page.inspect_bytes(REVIEW_RAW)
        self.assertIsNone(self.page.reviewed)

    def test_worker_composite_parity(self):
        from datetime import date
        from PySide6.QtCore import QThread
        from PySide6.QtTest import QTest
        from central_de_coisinhas.gui_review import evaluate
        from central_de_coisinhas.contract_review_snapshot import snapshot
        calls = []
        entry = ("https://example.org/a", "Claim", b"document")
        self.page.inputs.update(baseline_raw=REVIEW_RAW, evidence=(entry,))
        def run(*args):
            calls.append(QThread.currentThread() != self.app.thread())
            return evaluate(*args)
        with patch("central_de_coisinhas.gui_review.QFileDialog.getOpenFileName",
                   return_value=("candidate", "")), patch(
                       "central_de_coisinhas.gui_review.capture", return_value=REVIEW_RAW), patch(
                           "central_de_coisinhas.gui_review.evaluate", side_effect=run):
            self.page.choose.click()
            for _ in range(200):
                if not self.tasks.busy:
                    break
                QTest.qWait(10)
        self.assertFalse(self.tasks.busy)
        self.assertEqual(calls, [True])
        self.assertEqual(self.page.reviewed, snapshot(REVIEW_RAW, today=date(2026, 12, 17),
                                                     baseline_raw=REVIEW_RAW, evidence=(entry,)))
        self.assertEqual(self.page.review_inputs[0], REVIEW_RAW)
        self.page.reference_date.setText("2026-12-18")
        self.assertIsNone(self.page.review_inputs)
        self.assertIsNone(self.page.reviewed)
