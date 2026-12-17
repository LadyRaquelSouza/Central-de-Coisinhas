import os
import unittest
from pathlib import Path
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    QApplication = None

RAW = (Path(__file__).resolve().parents[1] / "contracts/candidates/garuda.json").read_bytes()


@unittest.skipIf(QApplication is None, "Optional Qt unavailable")
class ReviewPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from central_de_coisinhas.gui_review import ReviewPage
        self.page = ReviewPage()
        self.page.reference_date.setText("2026-12-17")

    def tearDown(self):
        self.page.close()

    def test_render_and_clear(self):
        self.page.inspect_bytes(RAW)
        self.assertIsNotNone(self.page.reviewed)
        self.assertIn(self.page.reviewed.sha256, self.page.output.toPlainText())
        self.assertIn("operational-trust-unestablished", self.page.output.toPlainText())
        self.assertIn('"safe_for_mutation": false', self.page.output.toPlainText())
        self.page.clear_button.click()
        self.assertIsNone(self.page.reviewed)
        self.assertEqual(self.page.output.toPlainText(), "")

    def test_date_change_invalidates(self):
        self.page.inspect_bytes(RAW)
        self.page.reference_date.setText("2026-12-18")
        self.assertIsNone(self.page.reviewed)

    def test_invalid_candidate_clears_previous(self):
        self.page.inspect_bytes(RAW)
        self.page.inspect_bytes(b"{}")
        self.assertIsNone(self.page.reviewed)
        self.assertIn("inválidos", self.page.output.toPlainText())
